import os
from typing import Any

import requests


def resolve_service_url(regua_id: str, regua_config: dict[str, Any]) -> str:
    env_key = "REGUA_SERVICE_URL_" + regua_id.upper().replace("-", "_")
    configured = os.getenv(env_key, "").strip()
    if configured:
        return configured.rstrip("/")
    flow = regua_config.get("flow") or {}
    return str(flow.get("service_url") or "").rstrip("/")


def _request(
    method: str,
    service_url: str,
    path: str,
    timeout: int = 15,
    **kwargs: Any,
) -> dict[str, Any]:
    if not service_url:
        return {"success": False, "error": "URL do servico da regua nao configurada."}
    try:
        response = requests.request(
            method,
            service_url.rstrip("/") + path,
            timeout=timeout,
            **kwargs,
        )
    except requests.RequestException as exc:
        return {"success": False, "error": str(exc)}

    try:
        data = response.json()
    except ValueError:
        data = {"raw": response.text}

    if response.ok:
        if isinstance(data, dict):
            data.setdefault("success", True)
        return data
    return {
        "success": False,
        "error": data.get("detail", data) if isinstance(data, dict) else response.text,
        "status_code": response.status_code,
    }


def fetch_health(service_url: str) -> dict[str, Any]:
    return _request("GET", service_url, "/health", timeout=5)


def fetch_summary(service_url: str) -> dict[str, Any]:
    return _request("GET", service_url, "/summary", timeout=10)


def fetch_scripts(service_url: str) -> dict[str, Any]:
    return _request("GET", service_url, "/scripts", timeout=10)


def run_script(
    service_url: str,
    script: str,
    args: list[str] | None = None,
    timeout_seconds: int = 900,
) -> dict[str, Any]:
    return _request(
        "POST",
        service_url,
        "/scripts/run",
        timeout=timeout_seconds + 10,
        json={"script": script, "args": args or [], "timeout_seconds": timeout_seconds},
    )


def start_script_job(
    service_url: str,
    script: str,
    args: list[str] | None = None,
    timeout_seconds: int = 900,
) -> dict[str, Any]:
    return _request(
        "POST",
        service_url,
        "/scripts/jobs",
        timeout=15,
        json={"script": script, "args": args or [], "timeout_seconds": timeout_seconds},
    )


def fetch_script_job(service_url: str, job_id: str) -> dict[str, Any]:
    return _request("GET", service_url, f"/scripts/jobs/{job_id}", timeout=15)


def fetch_html_artifacts(service_url: str, limit: int = 500) -> dict[str, Any]:
    return _request("GET", service_url, "/artifacts/html", timeout=15, params={"limit": limit})


def fetch_html_content(service_url: str, path: str) -> dict[str, Any]:
    return _request("GET", service_url, "/artifacts/html/content", timeout=15, params={"path": path})
