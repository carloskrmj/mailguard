from __future__ import annotations

import html
from pathlib import Path
from uuid import uuid4

from docx import Document
from docx.shared import Pt

from .schemas import RelatorioAuditoria


class ReportExporter:
    def __init__(self, root_dir: Path):
        self.root_dir = root_dir
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def save_all(self, report: RelatorioAuditoria) -> dict[str, str]:
        report_id = uuid4().hex
        json_path = self.root_dir / f"{report_id}.json"
        html_path = self.root_dir / f"{report_id}.html"
        docx_path = self.root_dir / f"{report_id}.docx"

        json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        html_path.write_text(self._build_html_report(report), encoding="utf-8")
        self._build_docx_report(report, docx_path)

        return {
            "report_id": report_id,
            "json_filename": json_path.name,
            "html_filename": html_path.name,
            "docx_filename": docx_path.name,
        }

    def _build_docx_report(self, report: RelatorioAuditoria, output_path: Path) -> None:
        doc = Document()
        base_style = doc.styles["Normal"]
        base_style.font.name = "Calibri"
        base_style.font.size = Pt(11)
        source_lookup = self._build_source_lookup(report)

        doc.add_heading("Relatorio de Auditoria de Conteudo", level=0)
        doc.add_paragraph(report.resumo_executivo.visao_geral)

        doc.add_heading("Resumo Executivo", level=1)
        summary = report.resumo_executivo
        doc.add_paragraph(
            f"Fontes: {summary.total_fontes} | Divergencias: {summary.total_divergencias} | "
            f"Inconsistencias internas: {summary.total_inconsistencias_internas} | "
            f"Lacunas: {summary.total_lacunas}"
        )
        for risk in summary.principais_riscos:
            doc.add_paragraph(risk, style="List Bullet")

        doc.add_heading("Divergencias Encontradas", level=1)
        if not report.divergencias_encontradas:
            doc.add_paragraph("Nenhuma divergencia encontrada.")
        for idx, item in enumerate(report.divergencias_encontradas, start=1):
            doc.add_heading(f"{idx}. {item.assunto}", level=2)
            doc.add_paragraph(
                f"Escopo: {self._comparison_label(item.fonte_a.source_id, item.fonte_b.source_id, source_lookup)}"
            )
            doc.add_paragraph(f"Tipo: {item.tipo.value} | Categoria: {item.categoria.value}")
            doc.add_paragraph(f"Impacto: {item.impacto.value} | Confianca: {item.confianca:.2f}")
            doc.add_paragraph(f"Fonte A: {self._source_label(item.fonte_a.source_id, source_lookup)}")
            doc.add_paragraph(f"\"{item.fonte_a.trecho}\"")
            doc.add_paragraph(f"Fonte B: {self._source_label(item.fonte_b.source_id, source_lookup)}")
            doc.add_paragraph(f"\"{item.fonte_b.trecho}\"")
            doc.add_paragraph(f"Explicacao: {item.explicacao}")

        doc.add_heading("Inconsistencias Internas", level=1)
        if not report.inconsistencias_internas:
            doc.add_paragraph("Nenhuma inconsistência interna encontrada.")
        for idx, item in enumerate(report.inconsistencias_internas, start=1):
            doc.add_heading(f"{idx}. {item.assunto}", level=2)
            doc.add_paragraph(
                f"Escopo: divergencia no mesmo documento ({self._source_label(item.source_id, source_lookup)})"
            )
            doc.add_paragraph(f"Fonte: {self._source_label(item.source_id, source_lookup)} | Tipo: {item.tipo}")
            doc.add_paragraph(f"Impacto: {item.impacto.value} | Confianca: {item.confianca:.2f}")
            trecho_1 = item.trecho_1 or item.trecho
            trecho_2 = item.trecho_2 or item.trecho
            doc.add_paragraph(f"Trecho 1: \"{trecho_1}\"")
            doc.add_paragraph(f"Trecho 2: \"{trecho_2}\"")
            doc.add_paragraph(f"Explicacao: {item.explicacao}")

        doc.add_heading("Lacunas Identificadas", level=1)
        if not report.lacunas_identificadas:
            doc.add_paragraph("Nenhuma lacuna identificada.")
        for item in report.lacunas_identificadas:
            doc.add_paragraph(
                f"{item.assunto} | Impacto: {item.impacto.value} | "
                f"Afetadas: {', '.join(item.fontes_afetadas) or '-'} | "
                f"Referencia: {', '.join(item.fontes_referencia) or '-'}",
                style="List Bullet",
            )
            doc.add_paragraph(item.explicacao)

        doc.add_heading("Recomendacoes", level=1)
        for item in report.recomendacoes:
            doc.add_paragraph(f"[{item.prioridade.value}] {item.titulo}", style="List Bullet")
            doc.add_paragraph(item.acao)

        doc.add_heading("Metricas de Qualidade", level=1)
        metrics = report.metricas_qualidade
        doc.add_paragraph(f"Score: {metrics.score_0_100}/100")
        doc.add_paragraph(f"Conteudo duplicado ratio: {metrics.conteudo_duplicado_ratio:.4f}")
        doc.add_paragraph(
            f"Consistencia linguagem score: {metrics.consistencia_linguagem_score:.4f}"
        )
        doc.add_paragraph(f"Alinhamento publico-alvo: {metrics.alinhamento_publico_alvo}")

        doc.save(output_path)

    def _build_html_report(self, report: RelatorioAuditoria) -> str:
        summary = report.resumo_executivo
        source_lookup = self._build_source_lookup(report)
        lacunas = "".join(self._render_lacuna(item) for item in report.lacunas_identificadas)
        if not lacunas:
            lacunas = "<p class='muted'>Nenhuma lacuna identificada.</p>"

        recomendacoes = "".join(
            f"<li><strong>[{html.escape(item.prioridade.value)}]</strong> "
            f"{html.escape(item.titulo)}<br><span>{html.escape(item.acao)}</span></li>"
            for item in report.recomendacoes
        )

        divergencias = "".join(
            self._render_divergencia(item, idx, source_lookup)
            for idx, item in enumerate(report.divergencias_encontradas, 1)
        ) or "<p class='muted'>Nenhuma divergencia encontrada.</p>"

        inconsistencias = "".join(
            self._render_inconsistencia(item, idx, source_lookup)
            for idx, item in enumerate(report.inconsistencias_internas, 1)
        ) or "<p class='muted'>Nenhuma inconsistência interna encontrada.</p>"

        return f"""<!doctype html>
<html lang="pt-br">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Relatorio de Auditoria</title>
  <style>
    body {{ font-family: Segoe UI, Tahoma, sans-serif; background: #f3f5f8; color: #12243a; margin: 0; padding: 24px; }}
    .container {{ max-width: 1080px; margin: 0 auto; }}
    h1 {{ margin: 0 0 8px; }}
    h2 {{ margin: 24px 0 10px; }}
    .muted {{ color: #55708c; }}
    .cards {{ display: grid; grid-template-columns: repeat(4,1fr); gap: 12px; }}
    .card {{ background: #fff; border: 1px solid #d8e0ea; border-radius: 10px; padding: 10px 12px; }}
    .card .n {{ font-size: 24px; font-weight: 700; }}
    .block {{ background: #fff; border: 1px solid #d8e0ea; border-radius: 10px; padding: 12px; margin-bottom: 12px; }}
    .stack {{ display: grid; grid-template-columns: 1fr; gap: 10px; }}
    .evidence {{ background: #f9fbff; border: 1px solid #dbe6f4; border-radius: 8px; padding: 10px; white-space: pre-wrap; }}
    .tag {{ display: inline-block; margin-right: 8px; background: #edf3ff; border: 1px solid #cddbf3; border-radius: 8px; padding: 2px 8px; font-size: 12px; }}
    ul {{ padding-left: 20px; }}
    @media (max-width: 900px) {{
      .cards {{ grid-template-columns: 1fr 1fr; }}
      .stack {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Relatorio de Auditoria de Conteudo</h1>
    <p class="muted">{html.escape(summary.visao_geral)}</p>
    <div class="cards">
      <div class="card"><div class="muted">Fontes</div><div class="n">{summary.total_fontes}</div></div>
      <div class="card"><div class="muted">Divergencias</div><div class="n">{summary.total_divergencias}</div></div>
      <div class="card"><div class="muted">Inconsistencias</div><div class="n">{summary.total_inconsistencias_internas}</div></div>
      <div class="card"><div class="muted">Lacunas</div><div class="n">{summary.total_lacunas}</div></div>
    </div>

    <h2>Divergencias Encontradas</h2>
    {divergencias}

    <h2>Inconsistencias Internas</h2>
    {inconsistencias}

    <h2>Lacunas Identificadas</h2>
    {lacunas}

    <h2>Recomendacoes</h2>
    <div class="block"><ul>{recomendacoes}</ul></div>
  </div>
</body>
</html>"""

    def _render_divergencia(self, item, idx: int, source_lookup: dict[str, dict[str, str]]) -> str:
        return f"""
<div class="block">
  <h3>{idx}. {html.escape(item.assunto)}</h3>
  <p><strong>Escopo:</strong> {html.escape(self._comparison_label(item.fonte_a.source_id, item.fonte_b.source_id, source_lookup))}</p>
  <div>
    <span class="tag">{html.escape(item.tipo.value)}</span>
    <span class="tag">{html.escape(item.categoria.value)}</span>
    <span class="tag">Impacto: {html.escape(item.impacto.value)}</span>
    <span class="tag">Confianca: {item.confianca:.2f}</span>
  </div>
  <div class="stack">
    <div>
      <strong>Fonte A ({html.escape(self._source_label(item.fonte_a.source_id, source_lookup))})</strong>
      <div class="evidence">"{html.escape(item.fonte_a.trecho)}"</div>
    </div>
    <div>
      <strong>Fonte B ({html.escape(self._source_label(item.fonte_b.source_id, source_lookup))})</strong>
      <div class="evidence">"{html.escape(item.fonte_b.trecho)}"</div>
    </div>
  </div>
  <p><strong>Explicacao:</strong> {html.escape(item.explicacao)}</p>
</div>
"""

    def _render_inconsistencia(self, item, idx: int, source_lookup: dict[str, dict[str, str]]) -> str:
        trecho_1 = item.trecho_1 or item.trecho
        trecho_2 = item.trecho_2 or item.trecho
        source_label = self._source_label(item.source_id, source_lookup)
        return f"""
<div class="block">
  <h3>{idx}. {html.escape(item.assunto)}</h3>
  <p><strong>Escopo:</strong> divergencia no mesmo documento ({html.escape(source_label)})</p>
  <div>
    <span class="tag">Fonte: {html.escape(source_label)}</span>
    <span class="tag">{html.escape(item.tipo)}</span>
    <span class="tag">{html.escape(item.categoria.value)}</span>
    <span class="tag">Impacto: {html.escape(item.impacto.value)}</span>
    <span class="tag">Confianca: {item.confianca:.2f}</span>
  </div>
  <p><strong>Trecho 1:</strong></p>
  <div class="evidence">"{html.escape(trecho_1)}"</div>
  <p><strong>Trecho 2:</strong></p>
  <div class="evidence">"{html.escape(trecho_2)}"</div>
  <p><strong>Explicacao:</strong> {html.escape(item.explicacao)}</p>
</div>
"""

    def _render_lacuna(self, item) -> str:
        return f"""
<div class="block">
  <h3>{html.escape(item.assunto)}</h3>
  <div>
    <span class="tag">Impacto: {html.escape(item.impacto.value)}</span>
    <span class="tag">Afetadas: {html.escape(', '.join(item.fontes_afetadas) or '-')}</span>
    <span class="tag">Referencia: {html.escape(', '.join(item.fontes_referencia) or '-')}</span>
  </div>
  <p>{html.escape(item.explicacao)}</p>
</div>
"""

    @staticmethod
    def _build_source_lookup(report: RelatorioAuditoria) -> dict[str, dict[str, str]]:
        lookup: dict[str, dict[str, str]] = {}
        for source in report.mapa_conteudo:
            lookup[source.source_id] = {
                "type": source.tipo_fonte.value,
                "name": source.fonte,
            }
        return lookup

    def _source_label(self, source_id: str, source_lookup: dict[str, dict[str, str]]) -> str:
        item = source_lookup.get(source_id)
        if not item:
            return source_id
        source_type = item.get("type", "")
        source_name = item.get("name", source_id)
        if source_type == "url":
            return f"Scraping do link: {source_name}"
        return f"Documento: {source_name}"

    def _comparison_label(
        self,
        source_a_id: str,
        source_b_id: str,
        source_lookup: dict[str, dict[str, str]],
    ) -> str:
        source_a = source_lookup.get(source_a_id, {})
        source_b = source_lookup.get(source_b_id, {})
        type_a = source_a.get("type", "")
        type_b = source_b.get("type", "")
        name_a = source_a.get("name", "")
        name_b = source_b.get("name", "")
        a_edital = "edital" in name_a.lower()
        b_edital = "edital" in name_b.lower()
        if source_a_id == source_b_id:
            return f"divergencia no mesmo documento ({self._source_label(source_a_id, source_lookup)})"
        if (type_a == "url" and b_edital) or (type_b == "url" and a_edital):
            return "scraping vs edital"
        if type_a == "url" or type_b == "url":
            return "comparacao entre scraping e documento"
        return "comparacao entre documentos"
