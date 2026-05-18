import asyncio
import json
import logging
import re
from abc import ABC, abstractmethod

from .exceptions import LLMError
from .schemas import (
    AnalysisCategory,
    DivergenceType,
    DivergenciaEncontrada,
    EvidenciaFonte,
    ImpactLevel,
    InconsistenciaInterna,
)
from .utils.text import short_excerpt


class LLMClient(ABC):
    model_name: str

    @abstractmethod
    async def detect_inconsistencies(
        self,
        source_id: str,
        source_name: str,
        text_chunk: str,
    ) -> list[InconsistenciaInterna]:
        raise NotImplementedError

    @abstractmethod
    async def compare_chunks(
        self,
        source_a_id: str,
        source_b_id: str,
        chunk_a: str,
        chunk_b: str,
        similarity: float,
    ) -> DivergenciaEncontrada | None:
        raise NotImplementedError


class OpenAILLMClient(LLMClient):
    def __init__(self, api_key: str, model_name: str):
        try:
            from openai import OpenAI
        except Exception as exc:  # pragma: no cover
            raise LLMError("openai package is required for OpenAI LLM usage.") from exc
        self.client = OpenAI(api_key=api_key)
        self.model_name = model_name
        self.logger = logging.getLogger(self.__class__.__name__)

    async def detect_inconsistencies(
        self, source_id: str, source_name: str, text_chunk: str
    ) -> list[InconsistenciaInterna]:
        system_prompt = (
            "Você é um auditor técnico de conteúdo. "
            "Retorne APENAS JSON válido com o formato: "
            '{"inconsistencias":[{"assunto":"...",'
            '"trecho":"...",'
            '"trecho_1":"...",'
            '"trecho_2":"...",'
            '"tipo":"Contradição interna|Ambiguidade|Informação potencialmente desatualizada|Inconsistência numérica",'
            '"categoria":"Técnica|Comercial|Institucional|Acadêmica|Jurídica",'
            '"explicacao":"...",'
            '"impacto":"Baixo|Médio|Alto",'
            '"confianca":0.0}]}. '
            "Não invente fatos fora do texto. "
            "Ignore divergências relacionadas apenas a leis, artigos, incisos, decretos e portarias. "
            "Sempre preencha trecho_1 e trecho_2; quando houver conflito interno real, use frases diferentes."
        )
        user_prompt = (
            f"Fonte: {source_name} ({source_id})\n"
            f"Trecho para auditoria:\n{text_chunk}\n\n"
            "Identifique somente inconsistências com evidência textual explícita."
        )
        payload = await self._json_completion(system_prompt, user_prompt, max_tokens=1200)
        findings = payload.get("inconsistencias", [])
        output: list[InconsistenciaInterna] = []
        for item in findings:
            try:
                output.append(
                    InconsistenciaInterna(
                        source_id=source_id,
                        assunto=str(item.get("assunto", "Inconsistência identificada")).strip(),
                        trecho=short_excerpt(str(item.get("trecho", text_chunk)), max_chars=500),
                        trecho_1=short_excerpt(
                            str(item.get("trecho_1", item.get("trecho", text_chunk))),
                            max_chars=500,
                        ),
                        trecho_2=short_excerpt(
                            str(item.get("trecho_2", item.get("trecho", text_chunk))),
                            max_chars=500,
                        ),
                        fonte_1=source_id,
                        fonte_2=source_id,
                        escopo="mesmo_documento",
                        tipo=str(item.get("tipo", "Inconsistência textual")).strip(),
                        categoria=_to_category(str(item.get("categoria", "Técnica"))),
                        explicacao=str(item.get("explicacao", "")).strip() or "Sem explicação detalhada.",
                        impacto=_to_impact(str(item.get("impacto", "Médio"))),
                        confianca=_to_confidence(item.get("confianca", 0.7)),
                    )
                )
            except Exception:
                continue
        return output

    async def compare_chunks(
        self,
        source_a_id: str,
        source_b_id: str,
        chunk_a: str,
        chunk_b: str,
        similarity: float,
    ) -> DivergenciaEncontrada | None:
        system_prompt = (
            "Você compara dois trechos e decide se há divergência relevante. "
            "Retorne APENAS JSON válido no formato: "
            '{"divergencia":true|false,'
            '"assunto":"...",'
            '"tipo":"Contradição direta|Inconsistência numérica|Diferença semântica|Informação incompleta",'
            '"categoria":"Técnica|Comercial|Institucional|Acadêmica|Jurídica",'
            '"explicacao":"...",'
            '"impacto":"Baixo|Médio|Alto",'
            '"confianca":0.0}. '
            "Se não houver conflito real, use divergencia=false. "
            "Ignore diferenças puramente jurídicas (lei/artigo/inciso/decreto/portaria), "
            "focando somente conteúdo de curso e processo seletivo."
        )
        user_prompt = (
            f"Similaridade semântica pré-calculada: {similarity:.4f}\n\n"
            f"Fonte A ({source_a_id}):\n{chunk_a}\n\n"
            f"Fonte B ({source_b_id}):\n{chunk_b}\n\n"
            "Considere contexto e evite falso positivo por mudança de escopo."
        )
        payload = await self._json_completion(system_prompt, user_prompt, max_tokens=900)
        if not bool(payload.get("divergencia")):
            return None
        return DivergenciaEncontrada(
            assunto=str(payload.get("assunto", "Divergência detectada")).strip(),
            fonte_a=EvidenciaFonte(source_id=source_a_id, trecho=short_excerpt(chunk_a, 500)),
            fonte_b=EvidenciaFonte(source_id=source_b_id, trecho=short_excerpt(chunk_b, 500)),
            tipo=_to_divergence_type(str(payload.get("tipo", "Diferença semântica"))),
            categoria=_to_category(str(payload.get("categoria", "Técnica"))),
            explicacao=str(payload.get("explicacao", "")).strip() or "Divergência semântica detectada.",
            impacto=_to_impact(str(payload.get("impacto", "Médio"))),
            confianca=_to_confidence(payload.get("confianca", 0.75)),
        )

    async def _json_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 1000,
    ) -> dict:
        try:
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                response_format={"type": "json_object"},
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content
            if not content:
                raise LLMError("LLM response content is empty.")
            return json.loads(content)
        except Exception as exc:
            raise LLMError(f"LLM JSON completion failed: {exc}") from exc


class HeuristicLLMClient(LLMClient):
    """Fallback when LLM credentials are not available."""

    def __init__(self):
        self.model_name = "heuristic-local"

    async def detect_inconsistencies(
        self, source_id: str, source_name: str, text_chunk: str
    ) -> list[InconsistenciaInterna]:
        findings: list[InconsistenciaInterna] = []
        ambiguity_terms = [
            "aproximadamente",
            "pode variar",
            "eventualmente",
            "em alguns casos",
            "sujeito a",
            "talvez",
        ]
        lowered = text_chunk.lower()
        for term in ambiguity_terms:
            if term in lowered:
                findings.append(
                    InconsistenciaInterna(
                        source_id=source_id,
                        assunto="Ambiguidade textual",
                        trecho=short_excerpt(text_chunk, 350),
                        trecho_1=short_excerpt(text_chunk, 350),
                        trecho_2=short_excerpt(text_chunk, 350),
                        fonte_1=source_id,
                        fonte_2=source_id,
                        escopo="mesmo_documento",
                        tipo="Ambiguidade",
                        categoria=AnalysisCategory.TECNICA,
                        explicacao=(
                            f"O trecho contém expressão ambígua ('{term}') sem critério objetivo."
                        ),
                        impacto=ImpactLevel.BAIXO,
                        confianca=0.6,
                    )
                )
                break
        return findings

    async def compare_chunks(
        self,
        source_a_id: str,
        source_b_id: str,
        chunk_a: str,
        chunk_b: str,
        similarity: float,
    ) -> DivergenciaEncontrada | None:
        numbers_a = _extract_numbers(chunk_a)
        numbers_b = _extract_numbers(chunk_b)
        if numbers_a and numbers_b and numbers_a != numbers_b and similarity >= 0.55:
            return DivergenciaEncontrada(
                assunto="Diferença de valores numéricos",
                fonte_a=EvidenciaFonte(source_id=source_a_id, trecho=short_excerpt(chunk_a, 350)),
                fonte_b=EvidenciaFonte(source_id=source_b_id, trecho=short_excerpt(chunk_b, 350)),
                tipo=DivergenceType.INCONSISTENCIA_NUMERICA,
                categoria=AnalysisCategory.TECNICA,
                explicacao=(
                    "Os trechos tratam do mesmo tópico, mas apresentam valores numéricos diferentes."
                ),
                impacto=ImpactLevel.MEDIO,
                confianca=0.68,
            )

        if _has_direct_negation_conflict(chunk_a, chunk_b) and similarity >= 0.45:
            return DivergenciaEncontrada(
                assunto="Possível contradição direta",
                fonte_a=EvidenciaFonte(source_id=source_a_id, trecho=short_excerpt(chunk_a, 350)),
                fonte_b=EvidenciaFonte(source_id=source_b_id, trecho=short_excerpt(chunk_b, 350)),
                tipo=DivergenceType.CONTRADICAO_DIRETA,
                categoria=AnalysisCategory.INSTITUCIONAL,
                explicacao="Um trecho afirma e o outro nega o mesmo enunciado-base.",
                impacto=ImpactLevel.ALTO,
                confianca=0.62,
            )
        return None


def build_llm_client(openai_api_key: str | None, requested_model: str) -> LLMClient:
    logger = logging.getLogger("LLMFactory")
    if openai_api_key:
        logger.info("Using OpenAI LLM model: %s", requested_model)
        return OpenAILLMClient(api_key=openai_api_key, model_name=requested_model)
    logger.warning("OPENAI_API_KEY not found. Using heuristic fallback for LLM analysis.")
    return HeuristicLLMClient()


def _to_category(value: str) -> AnalysisCategory:
    normalized = value.strip().lower()
    mapping = {
        "técnica": AnalysisCategory.TECNICA,
        "tecnica": AnalysisCategory.TECNICA,
        "comercial": AnalysisCategory.COMERCIAL,
        "institucional": AnalysisCategory.INSTITUCIONAL,
        "acadêmica": AnalysisCategory.ACADEMICA,
        "academica": AnalysisCategory.ACADEMICA,
        "jurídica": AnalysisCategory.JURIDICA,
        "juridica": AnalysisCategory.JURIDICA,
    }
    return mapping.get(normalized, AnalysisCategory.TECNICA)


def _to_impact(value: str) -> ImpactLevel:
    normalized = value.strip().lower()
    mapping = {
        "baixo": ImpactLevel.BAIXO,
        "médio": ImpactLevel.MEDIO,
        "medio": ImpactLevel.MEDIO,
        "alto": ImpactLevel.ALTO,
    }
    return mapping.get(normalized, ImpactLevel.MEDIO)


def _to_divergence_type(value: str) -> DivergenceType:
    normalized = value.strip().lower()
    mapping = {
        "contradição direta": DivergenceType.CONTRADICAO_DIRETA,
        "contradicao direta": DivergenceType.CONTRADICAO_DIRETA,
        "inconsistência numérica": DivergenceType.INCONSISTENCIA_NUMERICA,
        "inconsistencia numérica": DivergenceType.INCONSISTENCIA_NUMERICA,
        "inconsistencia numerica": DivergenceType.INCONSISTENCIA_NUMERICA,
        "diferença semântica": DivergenceType.DIFERENCA_SEMANTICA,
        "diferenca semântica": DivergenceType.DIFERENCA_SEMANTICA,
        "diferenca semantica": DivergenceType.DIFERENCA_SEMANTICA,
        "informação incompleta": DivergenceType.INFORMACAO_INCOMPLETA,
        "informacao incompleta": DivergenceType.INFORMACAO_INCOMPLETA,
    }
    return mapping.get(normalized, DivergenceType.DIFERENCA_SEMANTICA)


def _to_confidence(value: object) -> float:
    try:
        confidence = float(value)  # type: ignore[arg-type]
    except Exception:
        confidence = 0.5
    return max(0.0, min(1.0, confidence))


def _extract_numbers(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:[.,]\d+)?%?\b", text))


def _has_direct_negation_conflict(a: str, b: str) -> bool:
    normalized_a = re.sub(r"\s+", " ", a.lower())
    normalized_b = re.sub(r"\s+", " ", b.lower())
    neg_terms = [" não ", " nunca ", " sem "]
    a_has_neg = any(term in f" {normalized_a} " for term in neg_terms)
    b_has_neg = any(term in f" {normalized_b} " for term in neg_terms)
    return a_has_neg != b_has_neg
