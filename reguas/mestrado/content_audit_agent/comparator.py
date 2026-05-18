import asyncio
import logging
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import combinations

import numpy as np

from .embeddings import EmbeddingProvider, cosine_similarity_matrix
from .llm import LLMClient
from .schemas import (
    AuditOptions,
    ImpactLevel,
    LacunaIdentificada,
    SourceDocument,
)
from .utils.chunking import TextChunk, chunk_text
from .utils.text import short_excerpt


@dataclass(frozen=True)
class ComparisonStats:
    total_chunks: int
    total_pairs_scanned: int
    llm_comparisons: int


class SemanticComparator:
    def __init__(
        self,
        options: AuditOptions,
        embedding_provider: EmbeddingProvider,
        llm_client: LLMClient,
    ):
        self.options = options
        self.embedding_provider = embedding_provider
        self.llm_client = llm_client
        self.logger = logging.getLogger(self.__class__.__name__)

    async def compare(
        self, sources: list[SourceDocument]
    ) -> tuple[list, list[LacunaIdentificada], ComparisonStats]:
        chunks_by_source: dict[str, list[TextChunk]] = {}
        vectors_by_source: dict[str, np.ndarray] = {}
        total_chunks = 0

        for source in sources:
            source_chunks = chunk_text(
                source_id=source.source_id,
                text=source.cleaned_text or source.raw_text,
                chunk_size_chars=self.options.chunk_size_chars,
                chunk_overlap_chars=self.options.chunk_overlap_chars,
                max_chunks=self.options.max_chunks_per_source,
            )
            chunks_by_source[source.source_id] = source_chunks
            total_chunks += len(source_chunks)
            if source_chunks:
                vectors_by_source[source.source_id] = await self.embedding_provider.embed_texts(
                    [chunk.text for chunk in source_chunks],
                    cache_ttl_seconds=self.options.cache_ttl_seconds,
                )
            else:
                vectors_by_source[source.source_id] = np.empty((0, 1))

        divergencias = []
        lacunas: list[LacunaIdentificada] = []
        llm_comparisons = 0
        total_pairs_scanned = 0

        for source_a, source_b in combinations(sources, 2):
            chunks_a = chunks_by_source.get(source_a.source_id, [])
            chunks_b = chunks_by_source.get(source_b.source_id, [])
            vec_a = vectors_by_source.get(source_a.source_id)
            vec_b = vectors_by_source.get(source_b.source_id)
            if not chunks_a or not chunks_b or vec_a is None or vec_b is None:
                continue

            similarity_matrix = cosine_similarity_matrix(vec_a, vec_b)
            total_pairs_scanned += int(similarity_matrix.size)
            candidate_pairs = self._build_candidate_pairs(similarity_matrix)
            llm_comparisons += len(candidate_pairs)

            for score, idx_a, idx_b in candidate_pairs:
                chunk_a = chunks_a[idx_a].text
                chunk_b = chunks_b[idx_b].text
                try:
                    finding = await self.llm_client.compare_chunks(
                        source_a_id=source_a.source_id,
                        source_b_id=source_b.source_id,
                        chunk_a=chunk_a,
                        chunk_b=chunk_b,
                        similarity=score,
                    )
                except Exception as exc:
                    self.logger.warning(
                        "LLM chunk comparison failed for %s x %s: %s",
                        source_a.source_id,
                        source_b.source_id,
                        exc,
                    )
                    continue
                if not finding:
                    continue
                if finding.confianca < self.options.divergence_confidence_threshold:
                    continue
                divergencias.append(finding)

            lacunas.extend(self._detect_gaps_by_headings(source_a, source_b))
            lacunas.extend(self._detect_gaps_by_similarity(source_a, source_b, similarity_matrix, chunks_a, chunks_b))

        return (
            self._dedupe_divergences(divergencias),
            self._dedupe_gaps(lacunas),
            ComparisonStats(
                total_chunks=total_chunks,
                total_pairs_scanned=total_pairs_scanned,
                llm_comparisons=llm_comparisons,
            ),
        )

    def _build_candidate_pairs(self, similarity_matrix: np.ndarray) -> list[tuple[float, int, int]]:
        if similarity_matrix.size == 0:
            return []
        candidates: list[tuple[float, int, int]] = []
        for idx_a in range(similarity_matrix.shape[0]):
            row = similarity_matrix[idx_a]
            idx_b = int(np.argmax(row))
            score = float(row[idx_b])
            if score < self.options.divergence_similarity_floor:
                continue
            candidates.append((score, idx_a, idx_b))

        candidates.sort(key=lambda item: item[0], reverse=True)
        return candidates[: self.options.max_comparisons_per_source_pair]

    def _detect_gaps_by_headings(
        self,
        source_a: SourceDocument,
        source_b: SourceDocument,
    ) -> list[LacunaIdentificada]:
        headings_a = [section.heading for section in source_a.sections if section.heading]
        headings_b = [section.heading for section in source_b.sections if section.heading]
        if not headings_a or not headings_b:
            return []

        gaps: list[LacunaIdentificada] = []

        def missing_headings(base: list[str], target: list[str]) -> list[str]:
            missing = []
            lowered_target = [heading.lower() for heading in target]
            for heading in base:
                if self._has_similar_heading(heading.lower(), lowered_target):
                    continue
                missing.append(heading)
            return missing

        missing_in_b = missing_headings(headings_a, headings_b)[:5]
        missing_in_a = missing_headings(headings_b, headings_a)[:5]

        for heading in missing_in_b:
            gaps.append(
                LacunaIdentificada(
                    assunto=heading,
                    fontes_afetadas=[source_b.source_id],
                    fontes_referencia=[source_a.source_id],
                    explicacao=(
                        f"O tópico '{heading}' aparece em {source_a.source_id}, "
                        f"mas não foi identificado em {source_b.source_id}."
                    ),
                    impacto=ImpactLevel.MEDIO,
                )
            )
        for heading in missing_in_a:
            gaps.append(
                LacunaIdentificada(
                    assunto=heading,
                    fontes_afetadas=[source_a.source_id],
                    fontes_referencia=[source_b.source_id],
                    explicacao=(
                        f"O tópico '{heading}' aparece em {source_b.source_id}, "
                        f"mas não foi identificado em {source_a.source_id}."
                    ),
                    impacto=ImpactLevel.MEDIO,
                )
            )
        return gaps

    def _detect_gaps_by_similarity(
        self,
        source_a: SourceDocument,
        source_b: SourceDocument,
        similarity_matrix: np.ndarray,
        chunks_a: list[TextChunk],
        chunks_b: list[TextChunk],
    ) -> list[LacunaIdentificada]:
        if similarity_matrix.size == 0:
            return []
        gaps: list[LacunaIdentificada] = []
        best_a = similarity_matrix.max(axis=1) if similarity_matrix.shape[1] > 0 else np.zeros(0)
        best_b = similarity_matrix.max(axis=0) if similarity_matrix.shape[0] > 0 else np.zeros(0)

        missing_a = [idx for idx, score in enumerate(best_a) if score < self.options.divergence_similarity_floor]
        missing_b = [idx for idx, score in enumerate(best_b) if score < self.options.divergence_similarity_floor]

        for idx in missing_a[:3]:
            gaps.append(
                LacunaIdentificada(
                    assunto="Informação potencialmente ausente",
                    fontes_afetadas=[source_b.source_id],
                    fontes_referencia=[source_a.source_id],
                    explicacao=(
                        "Trecho sem correspondência semântica equivalente na outra fonte: "
                        f"{short_excerpt(chunks_a[idx].text, 180)}"
                    ),
                    impacto=ImpactLevel.BAIXO,
                )
            )
        for idx in missing_b[:3]:
            gaps.append(
                LacunaIdentificada(
                    assunto="Informação potencialmente ausente",
                    fontes_afetadas=[source_a.source_id],
                    fontes_referencia=[source_b.source_id],
                    explicacao=(
                        "Trecho sem correspondência semântica equivalente na outra fonte: "
                        f"{short_excerpt(chunks_b[idx].text, 180)}"
                    ),
                    impacto=ImpactLevel.BAIXO,
                )
            )
        return gaps

    @staticmethod
    def _has_similar_heading(heading: str, candidates: list[str], threshold: float = 0.82) -> bool:
        for candidate in candidates:
            if heading == candidate:
                return True
            similarity = SequenceMatcher(None, heading, candidate).ratio()
            if similarity >= threshold:
                return True
        return False

    @staticmethod
    def _dedupe_divergences(divergencias: list) -> list:
        seen = set()
        deduped = []
        for item in divergencias:
            key = (
                item.assunto.lower(),
                item.fonte_a.source_id,
                item.fonte_b.source_id,
                item.tipo.value,
                item.fonte_a.trecho.lower(),
                item.fonte_b.trecho.lower(),
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)
        return deduped

    @staticmethod
    def _dedupe_gaps(gaps: list[LacunaIdentificada]) -> list[LacunaIdentificada]:
        seen = set()
        deduped: list[LacunaIdentificada] = []
        for gap in gaps:
            key = (
                gap.assunto.lower(),
                tuple(sorted(gap.fontes_afetadas)),
                tuple(sorted(gap.fontes_referencia)),
                gap.explicacao.lower(),
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(gap)
        return deduped
