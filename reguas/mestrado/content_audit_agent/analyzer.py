import asyncio
import logging
import re
from datetime import datetime

from .llm import LLMClient
from .schemas import (
    AnalysisCategory,
    AuditOptions,
    ImpactLevel,
    InconsistenciaInterna,
    SourceDocument,
)
from .utils.chunking import chunk_text
from .utils.text import short_excerpt


class SourceAnalyzer:
    def __init__(self, llm_client: LLMClient, options: AuditOptions):
        self.llm_client = llm_client
        self.options = options
        self.logger = logging.getLogger(self.__class__.__name__)

    async def analyze_document(self, source: SourceDocument) -> list[InconsistenciaInterna]:
        findings: list[InconsistenciaInterna] = []
        findings.extend(self._detect_numeric_conflicts(source))
        findings.extend(self._detect_temporal_risks(source))
        findings.extend(await self._detect_llm_findings(source))
        return self._dedupe(findings)

    def _detect_numeric_conflicts(self, source: SourceDocument) -> list[InconsistenciaInterna]:
        text = source.cleaned_text or source.raw_text
        sentences = re.split(r"(?<=[.!?])\s+", text)
        number_pattern = re.compile(r"\b\d+(?:[.,]\d+)?%?\b")
        templates: dict[str, list[tuple[list[str], str]]] = {}

        for sentence in sentences:
            sentence = sentence.strip()
            numbers = number_pattern.findall(sentence)
            if not numbers:
                continue
            template = number_pattern.sub("<NUM>", sentence.lower())
            template = re.sub(r"\s+", " ", template).strip()
            if len(template) < 18 or len(template) > 220:
                continue
            templates.setdefault(template, []).append((numbers, sentence))

        findings: list[InconsistenciaInterna] = []
        for template, items in templates.items():
            distinct_numbers = {tuple(values) for values, _ in items}
            if len(distinct_numbers) <= 1:
                continue
            sample_sentences = [entry[1] for entry in items[:2]]
            findings.append(
                InconsistenciaInterna(
                    source_id=source.source_id,
                    assunto="Variação numérica para o mesmo enunciado",
                    trecho=" | ".join(short_excerpt(s, 220) for s in sample_sentences),
                    trecho_1=short_excerpt(sample_sentences[0], 280) if sample_sentences else None,
                    trecho_2=short_excerpt(sample_sentences[1], 280)
                    if len(sample_sentences) > 1
                    else short_excerpt(sample_sentences[0], 280) if sample_sentences else None,
                    fonte_1=source.source_id,
                    fonte_2=source.source_id,
                    escopo="mesmo_documento",
                    tipo="Inconsistência numérica",
                    categoria=AnalysisCategory.TECNICA,
                    explicacao=(
                        "Trechos semanticamente equivalentes apresentam valores numéricos diferentes."
                    ),
                    impacto=ImpactLevel.MEDIO,
                    confianca=0.72,
                )
            )
        return findings

    def _detect_temporal_risks(self, source: SourceDocument) -> list[InconsistenciaInterna]:
        text = source.cleaned_text or source.raw_text
        if not text:
            return []
        year_pattern = re.compile(r"\b(20\d{2})\b")
        context_terms = {"atual", "vigente", "este ano", "agora", "recentemente"}
        current_year = datetime.now().year
        findings: list[InconsistenciaInterna] = []
        for match in year_pattern.finditer(text):
            year = int(match.group(1))
            if year >= current_year - 1:
                continue
            start = max(0, match.start() - 120)
            end = min(len(text), match.end() + 120)
            snippet = text[start:end].lower()
            if any(term in snippet for term in context_terms):
                findings.append(
                    InconsistenciaInterna(
                        source_id=source.source_id,
                        assunto="Possível informação desatualizada",
                        trecho=short_excerpt(text[start:end], 280),
                        trecho_1=short_excerpt(text[start:end], 280),
                        trecho_2=short_excerpt(text[start:end], 280),
                        fonte_1=source.source_id,
                        fonte_2=source.source_id,
                        escopo="mesmo_documento",
                        tipo="Informação potencialmente desatualizada",
                        categoria=AnalysisCategory.INSTITUCIONAL,
                        explicacao=(
                            f"O trecho cita {year} com linguagem de atualidade, sugerindo desatualização."
                        ),
                        impacto=ImpactLevel.MEDIO,
                        confianca=0.66,
                    )
                )
        return findings

    async def _detect_llm_findings(self, source: SourceDocument) -> list[InconsistenciaInterna]:
        text = source.cleaned_text or source.raw_text
        chunks = chunk_text(
            source_id=source.source_id,
            text=text,
            chunk_size_chars=min(2500, self.options.chunk_size_chars + 700),
            chunk_overlap_chars=min(200, self.options.chunk_overlap_chars),
            max_chunks=self.options.llm_max_chunks_per_source,
        )
        if not chunks:
            return []

        semaphore = asyncio.Semaphore(3)

        async def run_chunk(chunk_text_value: str) -> list[InconsistenciaInterna]:
            async with semaphore:
                try:
                    return await self.llm_client.detect_inconsistencies(
                        source_id=source.source_id,
                        source_name=source.source_name,
                        text_chunk=chunk_text_value,
                    )
                except Exception as exc:
                    self.logger.warning(
                        "LLM inconsistency analysis failed for source %s: %s",
                        source.source_id,
                        exc,
                    )
                    return []

        tasks = [run_chunk(chunk.text) for chunk in chunks]
        responses = await asyncio.gather(*tasks)
        merged: list[InconsistenciaInterna] = []
        for response in responses:
            merged.extend(response)
        return merged

    @staticmethod
    def _dedupe(items: list[InconsistenciaInterna]) -> list[InconsistenciaInterna]:
        seen = set()
        deduped: list[InconsistenciaInterna] = []
        for item in items:
            key = (
                item.source_id,
                item.assunto.lower(),
                item.tipo.lower(),
                item.trecho.lower(),
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)
        return deduped
