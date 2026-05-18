import json
import logging
import os
import re
import time
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv


logger = logging.getLogger(__name__)


class SfmcConfigError(RuntimeError):
    pass


def _resolve_env_candidates(env_path: str | None = None) -> list[Path]:
    candidates: list[Path] = []
    if env_path:
        candidates.append(Path(env_path).expanduser())

    env_from_var = os.getenv("SFMC_ENV_PATH", "").strip()
    if env_from_var:
        candidates.append(Path(env_from_var).expanduser())

    current_file = Path(__file__).resolve()
    candidates.extend(
        [
            current_file.parents[2] / ".env",
            current_file.parents[1] / ".env",
            Path.cwd() / ".env",
        ]
    )

    deduped: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        key = str(resolved).lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(resolved)
    return deduped


def _load_sfmc_env(env_path: str | None = None) -> None:
    for candidate in _resolve_env_candidates(env_path):
        if candidate.is_file():
            # override=True permite aplicar alteracoes recentes no .env sem reiniciar a UI.
            load_dotenv(dotenv_path=candidate, override=True)


def _get_env_value(name: str) -> str | None:
    value = os.getenv(name)
    if value is None:
        return None
    cleaned = value.strip().strip('"').strip("'")
    return cleaned or None


class SalesforceMarketingCloudService:
    ASSET_TYPE_HTML_EMAIL = 208
    ASSET_TYPE_NAME = "htmlemail"
    TOKEN_EXPIRY_MARGIN_SECONDS = 60

    def __init__(self, env_path: str | None = None):
        _load_sfmc_env(env_path)

        self.auth_url = _get_env_value("SFMC_AUTH_URL")
        self.client_id = _get_env_value("SFMC_CLIENT_ID")
        self.client_secret = _get_env_value("SFMC_CLIENT_SECRET")
        self.account_id = _get_env_value("SFMC_ACCOUNT_ID")
        self._validate_config()

        self._access_token: str | None = None
        self._token_expiry: float | None = None
        self._rest_instance_url: str | None = None
        self._folder_cache: dict[str, int] = {}
        self._last_auth_error: str | None = None

    def _validate_config(self) -> None:
        missing = [
            name
            for name, value in {
                "SFMC_AUTH_URL": self.auth_url,
                "SFMC_CLIENT_ID": self.client_id,
                "SFMC_CLIENT_SECRET": self.client_secret,
                "SFMC_ACCOUNT_ID": self.account_id,
            }.items()
            if not value
        ]
        if missing:
            raise SfmcConfigError(
                "Variaveis SFMC ausentes no .env: " + ", ".join(missing)
            )

    def _is_token_valid(self) -> bool:
        if not self._access_token or not self._token_expiry:
            return False
        return time.time() < (self._token_expiry - self.TOKEN_EXPIRY_MARGIN_SECONDS)

    def _build_auth_token_endpoint(self) -> str:
        assert self.auth_url
        if self.auth_url.lower().endswith("/v2/token"):
            return self.auth_url
        return f"{self.auth_url.rstrip('/')}/v2/token"

    def _request(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        try:
            return requests.request(method=method, url=url, **kwargs)
        except requests.exceptions.ProxyError as proxy_exc:
            logger.warning(
                "Falha de proxy no SFMC (%s). Tentando conexao direta sem proxy.",
                proxy_exc,
            )
            with requests.Session() as session:
                session.trust_env = False
                return session.request(method=method, url=url, **kwargs)

    def _authenticate(self, force_refresh: bool = False) -> bool:
        if not force_refresh and self._is_token_valid():
            return True

        self._last_auth_error = None
        endpoint = self._build_auth_token_endpoint()
        payload = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "account_id": self.account_id,
        }

        try:
            response = self._request(
                "POST",
                endpoint,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30,
            )
        except requests.RequestException as exc:
            self._last_auth_error = f"Falha de rede na autenticacao SFMC: {exc}"
            logger.error("%s", self._last_auth_error)
            return False

        if response.status_code != 200:
            detail: Any = response.text
            try:
                error_json = response.json()
                detail = (
                    error_json.get("message")
                    or error_json.get("error_description")
                    or error_json.get("error")
                    or error_json
                )
            except json.JSONDecodeError:
                pass
            self._last_auth_error = (
                f"Falha na autenticacao SFMC (HTTP {response.status_code}): {detail}"
            )
            logger.error("%s", self._last_auth_error)
            return False

        try:
            data = response.json()
        except json.JSONDecodeError:
            self._last_auth_error = "Resposta invalida na autenticacao SFMC (JSON malformado)."
            logger.error("%s", self._last_auth_error)
            return False

        self._access_token = data.get("access_token")
        self._token_expiry = time.time() + int(data.get("expires_in", 1200))
        self._rest_instance_url = data.get("rest_instance_url")
        if self._access_token and self._rest_instance_url:
            return True

        self._last_auth_error = (
            "Autenticacao SFMC retornou payload incompleto "
            "(faltou access_token ou rest_instance_url)."
        )
        logger.error("%s", self._last_auth_error)
        return False

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
        }

    def test_connection(self) -> dict[str, Any]:
        if self._authenticate(force_refresh=True):
            return {
                "success": True,
                "message": "Conexao com SFMC estabelecida com sucesso",
                "rest_instance_url": self._rest_instance_url,
            }
        return {
            "success": False,
            "message": self._last_auth_error
            or "Falha ao conectar com SFMC. Verifique as credenciais.",
        }

    def _prepare_html_content(self, html_content: str) -> str:
        if not html_content or not html_content.strip():
            raise ValueError("Conteudo HTML nao pode ser vazio")
        return html_content

    def _generate_text_version(self, html_content: str) -> str:
        text = re.sub(r"<br\s*/?>", "\n", html_content, flags=re.IGNORECASE)
        text = re.sub(
            r"</(?:p|div|tr|td|li|h[1-6])>",
            "\n",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r"<a[^>]*href=[\"']([^\"']*)[\"'][^>]*>(.*?)</a>",
            r"\2 (\1)",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        text = re.sub(r"<[^>]+>", "", text)
        text = unescape(text).replace("\xa0", " ")
        lines = [line.strip() for line in text.split("\n")]
        lines = [
            line
            for line in lines
            if not re.match(r"^\(https?://[^\)]+\)\s*$", line)
        ]
        text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
        return (
            text
            + "\n\n---\n"
            + "This email was sent by: %%Member_Busname%%\n"
            + "%%Member_Addr%% %%Member_City%%, %%Member_State%%, "
            + "%%Member_PostalCode%%, %%Member_Country%%"
        )

    def _create_asset_payload(
        self,
        nome: str,
        html_content: str,
        folder_id: int | None = None,
        description: str | None = None,
        attributes: dict[str, str] | None = None,
        subject_line: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": nome,
            "channels": {"email": True, "web": False},
            "views": {
                "html": {"content": self._prepare_html_content(html_content)},
                "text": {"content": self._generate_text_version(html_content)},
                "subjectline": {"content": subject_line or nome},
            },
            "assetType": {
                "name": self.ASSET_TYPE_NAME,
                "id": self.ASSET_TYPE_HTML_EMAIL,
            },
        }
        if folder_id:
            payload["category"] = {"id": folder_id}
        if description:
            payload["description"] = description
        if attributes:
            mapping = {
                "Parametro 1": "__AdditionalEmailAttribute1",
                "Parametro 2": "__AdditionalEmailAttribute2",
                "Parametro 3": "__AdditionalEmailAttribute3",
                "Parametro 4": "__AdditionalEmailAttribute4",
                "Parametro 5": "__AdditionalEmailAttribute5",
                "Par\u00e2metro 1": "__AdditionalEmailAttribute1",
                "Par\u00e2metro 2": "__AdditionalEmailAttribute2",
                "Par\u00e2metro 3": "__AdditionalEmailAttribute3",
                "Par\u00e2metro 4": "__AdditionalEmailAttribute4",
                "Par\u00e2metro 5": "__AdditionalEmailAttribute5",
            }
            attributes_list = [
                {
                    "name": mapping.get(key, key),
                    "value": str(value),
                    "attributeType": "text",
                    "channel": "email",
                }
                for key, value in attributes.items()
                if str(value).strip()
            ]
            if attributes_list:
                payload["data"] = {"email": {"attributes": attributes_list}}
        return payload

    def upload_html(
        self,
        nome: str,
        html_content: str,
        folder_id: int | None = None,
        description: str | None = None,
        attributes: dict[str, str] | None = None,
        subject_line: str | None = None,
        _retry_count: int = 0,
    ) -> dict[str, Any]:
        if not html_content or not html_content.strip():
            return {"success": False, "error": "Conteudo HTML nao pode ser vazio"}
        if not self._authenticate():
            return {
                "success": False,
                "error": self._last_auth_error or "Falha na autenticacao com SFMC",
            }

        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/assets"
        payload = self._create_asset_payload(
            nome=nome,
            html_content=html_content,
            folder_id=folder_id,
            description=description,
            attributes=attributes,
            subject_line=subject_line,
        )

        try:
            response = self._request(
                "POST",
                endpoint,
                json=payload,
                headers=self._headers(),
                timeout=60,
            )
        except requests.RequestException as exc:
            return {"success": False, "error": str(exc)}

        if response.status_code in (200, 201):
            data = response.json()
            return {
                "success": True,
                "asset_id": data.get("id"),
                "asset_name": data.get("name"),
                "customer_key": data.get("customerKey"),
                "response": data,
            }

        if response.status_code == 401 and _retry_count < 1:
            if self._authenticate(force_refresh=True):
                return self.upload_html(
                    nome=nome,
                    html_content=html_content,
                    folder_id=folder_id,
                    description=description,
                    attributes=attributes,
                    subject_line=subject_line,
                    _retry_count=_retry_count + 1,
                )

        detail: Any = response.text
        try:
            error_json = response.json()
            detail = error_json.get("message", error_json)
            validation = error_json.get("validationErrors")
            if validation:
                detail = f"{detail} -> {validation}"
        except json.JSONDecodeError:
            pass

        return {
            "success": False,
            "error": f"Erro HTTP {response.status_code}: {detail}",
            "response": response.text,
        }

    def get_root_folder_id(self) -> int | None:
        if "_root_folder_id" in self._folder_cache:
            return self._folder_cache["_root_folder_id"]
        if not self._authenticate():
            return None

        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"
        candidates: list[dict[str, Any]] = []

        try:
            response = self._request(
                "GET",
                endpoint,
                params={"$filter": "name eq 'Content Builder'", "$pageSize": 50},
                headers=self._headers(),
                timeout=30,
            )
            if response.status_code == 200:
                candidates.extend(response.json().get("items", []))

            page = 1
            while page <= 10:
                response = self._request(
                    "GET",
                    endpoint,
                    params={"$pageSize": 200, "$page": page},
                    headers=self._headers(),
                    timeout=30,
                )
                if response.status_code != 200:
                    break
                data = response.json()
                items = data.get("items", [])
                candidates.extend(items)
                total = data.get("count", len(items))
                if len(items) < 200 or page * 200 >= total:
                    break
                page += 1
        except requests.RequestException:
            return None

        for item in candidates:
            if item.get("name") == "Content Builder":
                root_id = item.get("id")
                self._folder_cache["_root_folder_id"] = root_id
                return root_id
        for item in candidates:
            if item.get("parentId", -1) == 0:
                root_id = item.get("id")
                self._folder_cache["_root_folder_id"] = root_id
                return root_id
        return None

    def find_folder_in_parent(self, folder_name: str, parent_id: int) -> int | None:
        cache_key = f"parent:{parent_id}/{folder_name}"
        if cache_key in self._folder_cache:
            return self._folder_cache[cache_key]
        if not self._authenticate():
            return None

        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"
        strategies = [f"parentId eq {parent_id}", f"name eq '{folder_name}'", None]

        for strategy in strategies:
            page = 1
            while page <= 10:
                params: dict[str, Any] = {"$pageSize": 200, "$page": page}
                if strategy:
                    params["$filter"] = strategy
                try:
                    response = self._request(
                        "GET",
                        endpoint,
                        params=params,
                        headers=self._headers(),
                        timeout=30,
                    )
                except requests.RequestException:
                    break
                if response.status_code != 200:
                    break
                data = response.json()
                items = data.get("items", [])
                for item in items:
                    if item.get("name") == folder_name and item.get("parentId") == parent_id:
                        folder_id = item.get("id")
                        self._folder_cache[cache_key] = folder_id
                        return folder_id
                total = data.get("count", len(items))
                if len(items) < 200 or page * 200 >= total:
                    break
                page += 1
        return None

    def create_folder(self, folder_name: str, parent_id: int | None = None) -> dict[str, Any]:
        if not self._authenticate():
            return {"success": False, "error": "Falha na autenticacao", "folder_id": None}
        if parent_id is None:
            parent_id = self.get_root_folder_id()
        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"
        payload = {"name": folder_name, "parentId": parent_id}

        try:
            response = self._request(
                "POST",
                endpoint,
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
        except requests.RequestException as exc:
            return {"success": False, "error": str(exc), "folder_id": None}

        if response.status_code in (200, 201):
            data = response.json()
            return {
                "success": True,
                "folder_id": data.get("id"),
                "folder_name": folder_name,
                "response": data,
            }
        return {
            "success": False,
            "error": f"Erro HTTP {response.status_code}: {response.text}",
            "folder_id": None,
        }

    def get_or_create_folder_path(self, path: list[str]) -> int | None:
        clean_path = [str(part).strip() for part in path if str(part).strip()]
        if clean_path and clean_path[0].lower() == "content builder":
            clean_path = clean_path[1:]
        if not clean_path:
            return self.get_root_folder_id()

        cache_key = "path:" + "|".join(clean_path)
        if cache_key in self._folder_cache:
            return self._folder_cache[cache_key]

        current_parent_id = self.get_root_folder_id()
        if current_parent_id is None:
            return None

        current_id: int | None = None
        for folder_name in clean_path:
            folder_id = self.find_folder_in_parent(folder_name, current_parent_id)
            if folder_id is None:
                result = self.create_folder(folder_name, current_parent_id)
                if not result.get("success"):
                    return None
                folder_id = result.get("folder_id")
            current_id = folder_id
            current_parent_id = folder_id

        if current_id:
            self._folder_cache[cache_key] = current_id
        return current_id


def extract_subject_from_html(html: str) -> str | None:
    match = re.search(
        r"<meta\s+name=[\"']subject[\"']\s+content=[\"']([^\"']+)[\"']",
        html,
        flags=re.IGNORECASE,
    )
    if match:
        return match.group(1).replace("&quot;", '"')
    match = re.search(r"<title>([^<]+)</title>", html, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def build_sfmc_service() -> SalesforceMarketingCloudService:
    env_path = os.getenv("SFMC_ENV_PATH", "").strip()
    if env_path:
        return SalesforceMarketingCloudService(env_path=env_path)
    return SalesforceMarketingCloudService()


def resolve_folder_id(
    sfmc: SalesforceMarketingCloudService,
    folder_id: int | str | None,
    folder_path: list[str] | None,
) -> int:
    if folder_id not in (None, ""):
        return int(folder_id)
    resolved = sfmc.get_or_create_folder_path(folder_path or [])
    if not resolved:
        raise SfmcConfigError("Nao foi possivel resolver/criar a pasta no SFMC.")
    return int(resolved)


def upload_html_asset(
    html_content: str,
    asset_name: str,
    folder_id: int | str | None,
    folder_path: list[str] | None,
    subject_line: str | None = None,
    description: str | None = None,
    attributes: dict[str, str] | None = None,
) -> dict[str, Any]:
    sfmc = build_sfmc_service()
    resolved_folder_id = resolve_folder_id(sfmc, folder_id, folder_path)
    return sfmc.upload_html(
        nome=asset_name,
        html_content=html_content,
        folder_id=resolved_folder_id,
        description=description
        or f"Importado pelo Mail Guard em {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        attributes=attributes
        or {
            "Parametro 1": "",
            "Parametro 2": "",
            "Parametro 3": "",
            "Parametro 4": "",
            "Parametro 5": "",
        },
        subject_line=subject_line or extract_subject_from_html(html_content) or asset_name,
    )


def test_sfmc_connection() -> dict[str, Any]:
    return build_sfmc_service().test_connection()
