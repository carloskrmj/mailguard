from __future__ import annotations

from datetime import datetime, timezone
from itertools import combinations

from .schemas import (
    AuditOptions,
    DivergenciaEncontrada,
    InconsistenciaInterna,
    LacunaIdentificada,
    MapaConteudoFonte,
    MapaTitulo,
    MetadadosRelatorio,
    MetricasQualidade,
    Recomendacao,
    RelatorioAuditoria,
    ResumoExecutivo,
    SourceDocument,
    ImpactLevel,
)
from .utils.text import short_excerpt


class ReportGenerator:
    def generate(
        self,
        sources: list[SourceDocument],
        divergencias: list[DivergenciaEncontrada],
        inconsistencias: list[InconsistenciaInterna],
        lacunas: list[LacunaIdentificada],
        options: AuditOptions,
        pipeline_version: str,
        llm_model: str,
        embedding_model: str,
        debug_info: dict | None = None,
    ) -> RelatorioAuditoria:
        mapa = self._build_content_map(sources)
        recomendacoes = self._build_recommendations(divergencias, inconsistencias, lacunas)
        resumo = self._build_summary(sources, divergencias, inconsistencias, lacunas)
        metricas = self._build_quality_metrics(sources, divergencias, inconsistencias, lacunas)

        return RelatorioAuditoria(
            resumo_executivo=resumo,
            mapa_conteudo=mapa,
            divergencias_encontradas=divergencias,
            inconsistencias_internas=inconsistencias,
            lacunas_identificadas=lacunas,
            recomendacoes=recomendacoes,
            metricas_qualidade=metricas,
            metadados=MetadadosRelatorio(
                gerado_em=datetime.now(timezone.utc),
                versao_pipeline=pipeline_version,
                modelo_llm=llm_model,
                modelo_embedding=embedding_model,
                debug=options.debug,
                debug_info=debug_info if options.debug else None,
            ),
        )

    def _build_content_map(self, sources: list[SourceDocument]) -> list[MapaConteudoFonte]:
        output: list[MapaConteudoFonte] = []
        for source in sources:
            titulos = [
                MapaTitulo(
                    titulo=section.heading,
                    nivel=section.level,
                    resumo=short_excerpt(section.content, 220),
                )
                for section in source.sections[:50]
            ]
            output.append(
                MapaConteudoFonte(
                    source_id=source.source_id,
                    fonte=source.source_name,
                    tipo_fonte=source.source_type,
                    titulos=titulos,
                )
            )
        return output

    def _build_summary(
        self,
        sources: list[SourceDocument],
        divergencias: list[DivergenciaEncontrada],
        inconsistencias: list[InconsistenciaInterna],
        lacunas: list[LacunaIdentificada],
    ) -> ResumoExecutivo:
        principais_riscos: list[str] = []
        for finding in sorted(divergencias, key=lambda x: x.confianca, reverse=True)[:4]:
            principais_riscos.append(
                f"{finding.assunto} ({finding.tipo.value}, impacto {finding.impacto.value})"
            )
        for finding in inconsistencias[:2]:
            principais_riscos.append(
                f"{finding.source_id}: {finding.assunto} ({finding.tipo})"
            )

        visao_geral = (
            f"Foram analisadas {len(sources)} fontes, com {len(divergencias)} divergências "
            f"comparativas, {len(inconsistencias)} inconsistências internas e {len(lacunas)} "
            "lacunas de conteúdo."
        )
        return ResumoExecutivo(
            visao_geral=visao_geral,
            total_fontes=len(sources),
            total_divergencias=len(divergencias),
            total_inconsistencias_internas=len(inconsistencias),
            total_lacunas=len(lacunas),
            principais_riscos=principais_riscos,
        )

    def _build_quality_metrics(
        self,
        sources: list[SourceDocument],
        divergencias: list[DivergenciaEncontrada],
        inconsistencias: list[InconsistenciaInterna],
        lacunas: list[LacunaIdentificada],
    ) -> MetricasQualidade:
        duplicated_ratio = self._duplicate_ratio(sources)
        ambiguity_count = sum(1 for item in inconsistencias if "ambig" in item.tipo.lower())
        consistency_score = max(0.0, min(1.0, 1.0 - (ambiguity_count / max(1, len(inconsistencias) + 2))))

        penalty = (
            len(divergencias) * 6
            + len(inconsistencias) * 4
            + len(lacunas) * 3
            + int(duplicated_ratio * 20)
        )
        score = max(0, min(100, 100 - penalty))
        alignment = (
            "Necessita ajuste de linguagem para público-alvo."
            if score < 70
            else "Linguagem majoritariamente consistente com objetivo informacional."
        )
        return MetricasQualidade(
            score_0_100=score,
            conteudo_duplicado_ratio=round(duplicated_ratio, 4),
            consistencia_linguagem_score=round(consistency_score, 4),
            alinhamento_publico_alvo=alignment,
        )

    def _build_recommendations(
        self,
        divergencias: list[DivergenciaEncontrada],
        inconsistencias: list[InconsistenciaInterna],
        lacunas: list[LacunaIdentificada],
    ) -> list[Recomendacao]:
        recommendations: list[Recomendacao] = []
        if divergencias:
            recommendations.append(
                Recomendacao(
                    prioridade=ImpactLevel.ALTO,
                    titulo="Padronizar mensagens entre fontes",
                    acao=(
                        "Consolidar uma versão mestra para tópicos conflitantes e atualizar "
                        "fontes derivadas a partir dela."
                    ),
                )
            )
        if any("numérica" in item.tipo.lower() or "numérica" in item.assunto.lower() for item in inconsistencias):
            recommendations.append(
                Recomendacao(
                    prioridade=ImpactLevel.ALTO,
                    titulo="Revisar dados numéricos",
                    acao=(
                        "Validar valores com a área responsável e definir fonte única de verdade "
                        "para números, datas e métricas."
                    ),
                )
            )
        elif any("numerica" in item.tipo.lower() or "numerica" in item.assunto.lower() for item in inconsistencias):
            recommendations.append(
                Recomendacao(
                    prioridade=ImpactLevel.ALTO,
                    titulo="Revisar dados numéricos",
                    acao=(
                        "Validar valores com a área responsável e definir fonte única de verdade "
                        "para números, datas e métricas."
                    ),
                )
            )
        if lacunas:
            recommendations.append(
                Recomendacao(
                    prioridade=ImpactLevel.MEDIO,
                    titulo="Cobrir lacunas de conteúdo",
                    acao=(
                        "Adicionar seções ausentes nas fontes afetadas para eliminar gaps "
                        "de contexto e reduzir riscos de interpretação."
                    ),
                )
            )
        if not recommendations:
            recommendations.append(
                Recomendacao(
                    prioridade=ImpactLevel.BAIXO,
                    titulo="Manter monitoramento contínuo",
                    acao="Reexecutar auditoria em novas versões para detectar regressões.",
                )
            )
        return recommendations

    @staticmethod
    def _duplicate_ratio(sources: list[SourceDocument]) -> float:
        if len(sources) < 2:
            return 0.0
        duplicate_pairs = 0
        total_pairs = 0
        for source_a, source_b in combinations(sources, 2):
            total_pairs += 1
            text_a = (source_a.cleaned_text or source_a.raw_text).strip().lower()
            text_b = (source_b.cleaned_text or source_b.raw_text).strip().lower()
            if text_a and text_a == text_b:
                duplicate_pairs += 1
        if total_pairs == 0:
            return 0.0
        return duplicate_pairs / total_pairs
