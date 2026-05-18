import asyncio
import logging
import time
from typing import Iterable

from .analyzer import SourceAnalyzer
from .cache import FileCache
from .comparator import SemanticComparator
from .config import AppConfig
from .document_parser import DocumentParser
from .embeddings import EmbeddingProvider, build_embedding_provider
from .exceptions import AuditAgentError, PipelineExecutionError
from .input_handler import InputHandler
from .llm import LLMClient, build_llm_client
from .normalizer import Normalizer
from .report_generator import ReportGenerator
from .schemas import AuditRequest, RelatorioAuditoria, SourceDescriptor, SourceDocument, SourceType
from .scraper import WebScraper


class ContentAuditPipeline:
    LEGAL_TERMS = (
        " lei ",
        " leis ",
        " decreto ",
        " decretos ",
        " artigo ",
        " artigos ",
        " art. ",
        " inciso ",
        " incisos ",
        " parágrafo ",
        " paragrafo ",
        " portaria ",
        " resolução ",
        " resolucao ",
        " normativa ",
        " jurisprud",
        " constituição ",
        " constituicao ",
        " código ",
        " codigo ",
    )

    def __init__(self, app_config: AppConfig):
        self.app_config = app_config
        self.cache = FileCache(app_config.cache_dir)
        self.input_handler = InputHandler()
        self.document_parser = DocumentParser()
        self.normalizer = Normalizer()
        self.report_generator = ReportGenerator()
        self.logger = logging.getLogger(self.__class__.__name__)
        self._llm_cache: dict[str, LLMClient] = {}
        self._embedding_cache: dict[str, EmbeddingProvider] = {}

    async def run(self, request: AuditRequest) -> RelatorioAuditoria:
        started = time.perf_counter()
        options = request.options
        llm_model = options.llm_model or self.app_config.default_llm_model
        if options.embedding_model:
            embedding_model = options.embedding_model
        elif self.app_config.openai_api_key:
            embedding_model = self.app_config.default_embedding_model
        else:
            # Offline-stable default when OpenAI key is unavailable.
            embedding_model = "hashing-384"

        llm_client = self._get_llm_client(llm_model)
        embedding_provider = self._get_embedding_provider(embedding_model)

        scraper = WebScraper(options=options, cache=self.cache)
        analyzer = SourceAnalyzer(llm_client=llm_client, options=options)
        comparator = SemanticComparator(
            options=options,
            embedding_provider=embedding_provider,
            llm_client=llm_client,
        )

        timings: dict[str, float] = {}
        try:
            t0 = time.perf_counter()
            descriptors = self.input_handler.build_source_descriptors(request)
            sources = await self._ingest_sources(descriptors, scraper)
            timings["ingest_seconds"] = time.perf_counter() - t0

            t1 = time.perf_counter()
            normalized_sources = self.normalizer.normalize_documents(sources)
            timings["normalize_seconds"] = time.perf_counter() - t1

            t2 = time.perf_counter()
            inconsistencias = await self._analyze_sources(normalized_sources, analyzer)
            inconsistencias = self._filter_internal_legal_items(inconsistencias)
            timings["internal_analysis_seconds"] = time.perf_counter() - t2

            t3 = time.perf_counter()
            divergencias, lacunas, comparison_stats = await comparator.compare(normalized_sources)
            divergencias = self._filter_legal_divergences(divergencias)
            lacunas = self._filter_legal_gaps(lacunas)
            timings["comparative_analysis_seconds"] = time.perf_counter() - t3

            timings["total_seconds"] = time.perf_counter() - started

            debug_info = {
                "timings": {k: round(v, 3) for k, v in timings.items()},
                "source_count": len(normalized_sources),
                "comparison_stats": {
                    "total_chunks": comparison_stats.total_chunks,
                    "total_pairs_scanned": comparison_stats.total_pairs_scanned,
                    "llm_comparisons": comparison_stats.llm_comparisons,
                },
            }

            return self.report_generator.generate(
                sources=normalized_sources,
                divergencias=divergencias,
                inconsistencias=inconsistencias,
                lacunas=lacunas,
                options=options,
                pipeline_version=self.app_config.app_version,
                llm_model=llm_client.model_name,
                embedding_model=embedding_provider.model_name,
                debug_info=debug_info,
            )
        except AuditAgentError:
            raise
        except Exception as exc:
            raise PipelineExecutionError(f"Pipeline execution failed: {exc}") from exc

    def _get_llm_client(self, llm_model: str) -> LLMClient:
        key = f"llm::{llm_model}::{bool(self.app_config.openai_api_key)}"
        client = self._llm_cache.get(key)
        if client is None:
            client = build_llm_client(
                openai_api_key=self.app_config.openai_api_key,
                requested_model=llm_model,
            )
            self._llm_cache[key] = client
        return client

    def _get_embedding_provider(self, embedding_model: str) -> EmbeddingProvider:
        key = f"embedding::{embedding_model}::{bool(self.app_config.openai_api_key)}"
        provider = self._embedding_cache.get(key)
        if provider is None:
            provider = build_embedding_provider(
                openai_api_key=self.app_config.openai_api_key,
                requested_model=embedding_model,
                cache=self.cache,
            )
            self._embedding_cache[key] = provider
        return provider

    async def _ingest_sources(
        self, descriptors: Iterable[SourceDescriptor], scraper: WebScraper
    ) -> list[SourceDocument]:
        output: list[SourceDocument] = []
        for descriptor in descriptors:
            if descriptor.source_type == SourceType.URL:
                output.append(await scraper.scrape(descriptor))
                continue
            if descriptor.source_type == SourceType.INLINE:
                output.append(
                    SourceDocument(
                        source_id=descriptor.source_id,
                        source_name=descriptor.source_name,
                        source_type=descriptor.source_type,
                        raw_text=descriptor.location,
                        sections=[],
                        metadata={"inline": True},
                    )
                )
                continue
            output.append(self.document_parser.parse(descriptor))
        return output

    async def _analyze_sources(
        self, sources: list[SourceDocument], analyzer: SourceAnalyzer
    ) -> list:
        semaphore = asyncio.Semaphore(4)

        async def run(source: SourceDocument):
            async with semaphore:
                return await analyzer.analyze_document(source)

        tasks = [run(source) for source in sources]
        responses = await asyncio.gather(*tasks)
        merged = []
        for response in responses:
            merged.extend(response)
        return merged

    def _filter_legal_divergences(self, divergencias: list) -> list:
        output = []
        for item in divergencias:
            combined = " ".join(
                [
                    item.assunto or "",
                    item.explicacao or "",
                    item.fonte_a.trecho or "",
                    item.fonte_b.trecho or "",
                ]
            )
            if self._is_legal_only_content(combined):
                continue
            output.append(item)
        return output

    def _filter_internal_legal_items(self, inconsistencias: list) -> list:
        output = []
        for item in inconsistencias:
            combined = " ".join(
                [
                    item.assunto or "",
                    item.tipo or "",
                    item.explicacao or "",
                    item.trecho or "",
                    item.trecho_1 or "",
                    item.trecho_2 or "",
                ]
            )
            if self._is_legal_only_content(combined):
                continue
            output.append(item)
        return output

    def _filter_legal_gaps(self, lacunas: list) -> list:
        output = []
        for item in lacunas:
            combined = " ".join([item.assunto or "", item.explicacao or ""])
            if self._is_legal_only_content(combined):
                continue
            output.append(item)
        return output

    def _is_legal_only_content(self, text: str) -> bool:
        normalized = f" {text.lower()} "
        if "curso" in normalized or "processo seletivo" in normalized or "inscrição" in normalized or "inscricao" in normalized:
            return False
        return any(term in normalized for term in self.LEGAL_TERMS)
