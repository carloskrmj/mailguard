import asyncio
import logging
import ssl
import time
from typing import Any
from urllib.parse import urlparse

import requests
import urllib3
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .cache import FileCache
from .exceptions import ScrapingError
from .schemas import AuditOptions, DocumentSection, SourceDescriptor, SourceDocument
from .utils.text import normalize_text


urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class LegacyTLSAdapter(HTTPAdapter):
    """Adapter similar to fluxo_momento2_cursos.py for strict legacy TLS servers."""

    def init_poolmanager(self, *args, **kwargs):
        context = ssl.create_default_context()
        try:
            context.set_ciphers("DEFAULT")
        except Exception:
            pass
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        if hasattr(ssl, "OP_LEGACY_SERVER_CONNECT"):
            context.options |= ssl.OP_LEGACY_SERVER_CONNECT
        else:
            # Fallback numeric flag used by legacy scripts.
            context.options |= 0x4
        kwargs["ssl_context"] = context
        super().init_poolmanager(*args, **kwargs)


class AsyncRateLimiter:
    def __init__(self, rate_limit_per_second: float):
        self.interval = 1.0 / rate_limit_per_second
        self.last_call = 0.0
        self.lock = asyncio.Lock()

    async def wait(self) -> None:
        async with self.lock:
            now = time.monotonic()
            delta = now - self.last_call
            wait_for = self.interval - delta
            if wait_for > 0:
                await asyncio.sleep(wait_for)
            self.last_call = time.monotonic()


class WebScraper:
    def __init__(self, options: AuditOptions, cache: FileCache):
        self.options = options
        self.cache = cache
        self.logger = logging.getLogger(self.__class__.__name__)
        self.rate_limiter = AsyncRateLimiter(options.rate_limit_per_second)
        self.session = self._build_session(options.max_retries)

    @staticmethod
    def _build_session(max_retries: int) -> requests.Session:
        retry_kwargs: dict[str, Any] = {
            "total": max_retries,
            "connect": max_retries,
            "read": max_retries,
            "backoff_factor": 0.6,
            "status_forcelist": [429, 500, 502, 503, 504],
            "raise_on_status": False,
        }
        try:
            retry = Retry(allowed_methods=frozenset(["GET", "HEAD"]), **retry_kwargs)
        except TypeError:
            retry = Retry(method_whitelist=frozenset(["GET", "HEAD"]), **retry_kwargs)
        adapter = LegacyTLSAdapter(max_retries=retry)
        session = requests.Session()
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        session.verify = False
        session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
            }
        )
        return session

    async def scrape(self, descriptor: SourceDescriptor) -> SourceDocument:
        cache_key = FileCache.make_key(
            "scrape",
            {
                "url": descriptor.location,
                "dynamic_scraping": self.options.dynamic_scraping,
                "playwright": self.options.use_playwright_fallback,
            },
        )
        cached = self.cache.get_json(cache_key, ttl_seconds=self.options.cache_ttl_seconds)
        if cached:
            self.logger.debug("Scraper cache hit for %s", descriptor.location)
            return self._to_source_document(descriptor, cached)

        parsed: dict[str, Any] | None = None
        used_dynamic = False
        static_error: Exception | None = None
        dynamic_error: Exception | None = None

        hostname = urlparse(descriptor.location).hostname or ""
        force_dynamic_first = hostname.endswith("fgv.br")

        if force_dynamic_first and self.options.dynamic_scraping and self.options.use_playwright_fallback:
            try:
                dynamic_html = await self._fetch_dynamic_html(descriptor.location)
                parsed = self._extract_structured_content(dynamic_html)
                used_dynamic = True
            except Exception as exc:
                dynamic_error = exc

        if parsed is None:
            try:
                html = await self._fetch_static_html(descriptor.location)
                parsed = self._extract_structured_content(html)
            except Exception as exc:
                static_error = exc
                self.logger.warning(
                    "Static scraping failed for %s. Trying dynamic scraping fallback.",
                    descriptor.location,
                )

        # If static request fails (common with strict TLS/CDN), try Playwright directly.
        if (
            parsed is None
            and self.options.dynamic_scraping
            and self.options.use_playwright_fallback
        ):
            try:
                dynamic_html = await self._fetch_dynamic_html(descriptor.location)
                parsed = self._extract_structured_content(dynamic_html)
                used_dynamic = True
            except Exception as exc:
                dynamic_error = exc

        if (
            parsed is not None
            and
            self.options.dynamic_scraping
            and self.options.use_playwright_fallback
            and self._should_try_dynamic(parsed["text"])
        ):
            try:
                dynamic_html = await self._fetch_dynamic_html(descriptor.location)
                dynamic_parsed = self._extract_structured_content(dynamic_html)
                if len(dynamic_parsed["text"]) > len(parsed["text"]):
                    parsed = dynamic_parsed
                    used_dynamic = True
            except Exception as exc:
                self.logger.warning("Playwright fallback failed for %s: %s", descriptor.location, exc)

        if parsed is None:
            if static_error and dynamic_error:
                raise ScrapingError(
                    "Scraping failed for "
                    f"{descriptor.location}. Static error: {static_error}. "
                    f"Dynamic error: {dynamic_error}."
                )
            if static_error:
                raise ScrapingError(f"Scraping failed for {descriptor.location}: {static_error}")
            raise ScrapingError(f"Scraping failed for {descriptor.location} with unknown error.")

        payload = {
            "title": parsed["title"],
            "text": parsed["text"],
            "sections": [section.model_dump() for section in parsed["sections"]],
            "metadata": {
                "url": descriptor.location,
                "used_dynamic_scraping": used_dynamic,
            },
        }
        self.cache.set_json(cache_key, payload)
        return self._to_source_document(descriptor, payload)

    def _to_source_document(self, descriptor: SourceDescriptor, payload: dict[str, Any]) -> SourceDocument:
        return SourceDocument(
            source_id=descriptor.source_id,
            source_name=descriptor.source_name,
            source_type=descriptor.source_type,
            raw_text=payload["text"],
            sections=[DocumentSection.model_validate(item) for item in payload.get("sections", [])],
            metadata=payload.get("metadata", {}),
        )

    async def _fetch_static_html(self, url: str) -> str:
        attempts = self.options.max_retries
        last_error: Exception | None = None
        for attempt in range(1, attempts + 1):
            await self.rate_limiter.wait()
            try:
                response = await asyncio.to_thread(
                    self.session.get,
                    url,
                    timeout=self.options.request_timeout_seconds,
                    verify=False,
                )
                response.raise_for_status()
                return response.text
            except Exception as exc:
                last_error = exc
                backoff = min(2**attempt, 8)
                self.logger.warning(
                    "Static scrape attempt %s/%s failed for %s (%s). Retrying in %ss.",
                    attempt,
                    attempts,
                    url,
                    exc,
                    backoff,
                )
                await asyncio.sleep(backoff)
        raise ScrapingError(f"Static scraping failed for {url}: {last_error}")

    async def _fetch_dynamic_html(self, url: str) -> str:
        try:
            from playwright.async_api import async_playwright
        except Exception as exc:  # pragma: no cover
            raise ScrapingError(
                "Playwright is not installed. Run: playwright install chromium"
            ) from exc

        attempts = self.options.max_retries
        last_error: Exception | None = None
        for attempt in range(1, attempts + 1):
            await self.rate_limiter.wait()
            try:
                async with async_playwright() as playwright:
                    browser = await playwright.chromium.launch(headless=True)
                    try:
                        page = await browser.new_page()
                        await page.goto(
                            url,
                            wait_until="networkidle",
                            timeout=self.options.request_timeout_seconds * 1000,
                        )
                        html = await page.content()
                        return html
                    finally:
                        await browser.close()
            except Exception as exc:
                last_error = exc
                backoff = min(2**attempt, 8)
                self.logger.warning(
                    "Dynamic scrape attempt %s/%s failed for %s (%s). Retrying in %ss.",
                    attempt,
                    attempts,
                    url,
                    exc,
                    backoff,
                )
                await asyncio.sleep(backoff)

        raise ScrapingError(f"Dynamic scraping failed for {url}: {last_error}")

    @staticmethod
    def _should_try_dynamic(text: str) -> bool:
        minimal_text_size = 450
        return len(text) < minimal_text_size

    def _extract_structured_content(self, html: str) -> dict[str, Any]:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup.select("script,style,noscript,nav,footer,header,aside,form,iframe"):
            tag.decompose()

        main = soup.find("main") or soup.find("article") or soup.body or soup
        title = normalize_text(soup.title.get_text(" ", strip=True)) if soup.title else "Sem título"

        sections: list[DocumentSection] = []
        current_heading = "Conteúdo principal"
        current_level = 1
        current_lines: list[str] = []
        position = 0

        for element in main.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
            text = normalize_text(element.get_text(" ", strip=True))
            if not text:
                continue
            if element.name in {"h1", "h2", "h3", "h4"}:
                if current_lines:
                    sections.append(
                        DocumentSection(
                            heading=current_heading,
                            level=current_level,
                            content="\n".join(current_lines).strip(),
                            position=position,
                        )
                    )
                    position += 1
                current_heading = text
                current_level = int(element.name[1])
                current_lines = []
            else:
                current_lines.append(text)

        if current_lines:
            sections.append(
                DocumentSection(
                    heading=current_heading,
                    level=current_level,
                    content="\n".join(current_lines).strip(),
                    position=position,
                )
            )

        if not sections:
            full_text = normalize_text(main.get_text("\n", strip=True))
            sections = [
                DocumentSection(
                    heading="Conteúdo principal",
                    level=1,
                    content=full_text,
                    position=0,
                )
            ]

        text = "\n\n".join(
            normalize_text(f"{section.heading}\n{section.content}") for section in sections if section.content
        )
        return {"title": title, "sections": sections, "text": text}
