from html import escape


def render_basic_ui(default_url: str = "", default_file_path: str = "") -> str:
    safe_url = escape(default_url, quote=True)
    safe_file_path = escape(default_file_path, quote=True)
    return f"""<!doctype html>
<html lang="pt-br">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Auditoria de Conteudo</title>
  <style>
    :root {{
      --bg: #edf3fb;
      --panel: #ffffff;
      --text: #10243d;
      --muted: #5a738f;
      --line: #d4deea;
      --primary: #0b5db8;
      --primary-2: #084a93;
      --ok: #0a7a43;
      --error: #b02828;
      --chip: #eaf2ff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", Tahoma, sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at 12% 10%, #d5e9ff 0, transparent 35%),
        radial-gradient(circle at 86% 16%, #ffe8d9 0, transparent 30%),
        var(--bg);
      min-height: 100vh;
      padding: 24px;
    }}
    .wrap {{ max-width: 1180px; margin: 0 auto; }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 20px;
      box-shadow: 0 8px 20px rgba(10, 30, 60, 0.08);
      margin-bottom: 14px;
    }}
    h1 {{ margin: 0 0 8px 0; font-size: 38px; line-height: 1.1; letter-spacing: -0.5px; }}
    p {{ margin: 0 0 10px 0; color: var(--muted); }}
    label {{
      display: block;
      font-weight: 600;
      margin-top: 10px;
      margin-bottom: 6px;
    }}
    input[type="text"], input[type="url"], input[type="file"] {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 14px;
      background: #fff;
    }}
    .row {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
      margin-top: 10px;
    }}
    .checks {{
      display: flex;
      gap: 18px;
      margin-top: 12px;
    }}
    .checks label {{
      margin: 0;
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .actions {{
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin-top: 14px;
    }}
    button, .btn {{
      border: 0;
      border-radius: 10px;
      background: var(--primary);
      color: #fff;
      padding: 10px 16px;
      font-weight: 700;
      cursor: pointer;
      text-decoration: none;
      display: inline-block;
    }}
    button:hover, .btn:hover {{ background: var(--primary-2); }}
    #status {{
      margin-top: 12px;
      font-weight: 600;
    }}
    #status.ok {{ color: var(--ok); }}
    #status.error {{ color: var(--error); }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 12px;
      margin-top: 10px;
    }}
    .card {{
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 12px;
      background: #f9fcff;
    }}
    .card .t {{ color: var(--muted); font-size: 12px; }}
    .card .n {{ font-size: 28px; font-weight: 800; }}
    .section-title {{ margin: 16px 0 8px 0; font-size: 20px; }}
    .item {{
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 12px;
      background: #fff;
      margin-bottom: 10px;
    }}
    .chips {{ margin-bottom: 8px; display: flex; gap: 8px; flex-wrap: wrap; }}
    .chip {{
      background: var(--chip);
      border: 1px solid #c8daf4;
      border-radius: 999px;
      padding: 3px 10px;
      font-size: 12px;
    }}
    .compare {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 10px;
      margin-top: 8px;
    }}
    .evidence {{
      border: 1px solid #d7e5f9;
      border-radius: 8px;
      background: #f7fbff;
      padding: 10px;
      white-space: pre-wrap;
      font-size: 13px;
      line-height: 1.45;
    }}
    .label {{
      font-weight: 700;
      margin-bottom: 6px;
      color: #0b3f79;
    }}
    details {{
      margin-top: 8px;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 8px;
      background: #f9fbff;
    }}
    pre {{
      margin: 8px 0 0 0;
      max-height: 340px;
      overflow: auto;
      font-size: 12px;
      line-height: 1.4;
      white-space: pre-wrap;
    }}
    .muted {{ color: var(--muted); }}
    @media (max-width: 960px) {{
      .row {{ grid-template-columns: 1fr; }}
      .cards {{ grid-template-columns: 1fr 1fr; }}
      .compare {{ grid-template-columns: 1fr; }}
      h1 {{ font-size: 30px; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="panel">
      <h1>Auditoria de Conteudo</h1>
      <p>Compare URL + documento e veja divergencias com evidencias. Tambem gera arquivos para download (DOCX, HTML e JSON).</p>

      <form id="auditForm">
        <label for="url">URL</label>
        <input id="url" name="url" type="url" required value="{safe_url}" placeholder="https://..." />

        <div class="row">
          <div>
            <label for="file_path">Caminho do arquivo local (opcional)</label>
            <input id="file_path" name="file_path" type="text" value="{safe_file_path}" placeholder="N2_MOMENTO2/EMAIL/CDEB/edital_cdeb-2026.2.pdf" />
          </div>
          <div>
            <label for="file">Ou upload de arquivo (opcional)</label>
            <input id="file" name="file" type="file" />
          </div>
        </div>

        <div class="checks">
          <label><input id="debug" name="debug" type="checkbox" /> Debug</label>
          <label><input id="dynamic_scraping" name="dynamic_scraping" type="checkbox" checked /> Scraping dinamico</label>
        </div>

        <div class="actions">
          <button type="submit">Rodar Auditoria</button>
          <a id="btnDocx" class="btn" style="display:none;" target="_blank">Baixar DOCX</a>
          <a id="btnHtml" class="btn" style="display:none;" target="_blank">Baixar HTML</a>
          <a id="btnJson" class="btn" style="display:none;" target="_blank">Baixar JSON</a>
        </div>
      </form>

      <div id="status"></div>
    </div>

    <div id="resultPanel" class="panel" style="display:none;">
      <h2 style="margin-top:0;">Resultado</h2>
      <div id="summaryText" class="muted"></div>
      <div class="cards">
        <div class="card"><div class="t">Fontes</div><div id="mFontes" class="n">0</div></div>
        <div class="card"><div class="t">Divergencias</div><div id="mDivergencias" class="n">0</div></div>
        <div class="card"><div class="t">Inconsistencias</div><div id="mInconsistencias" class="n">0</div></div>
        <div class="card"><div class="t">Lacunas</div><div id="mLacunas" class="n">0</div></div>
      </div>

      <h3 class="section-title">Divergencias Encontradas</h3>
      <div id="divergencias"></div>

      <h3 class="section-title">Inconsistencias Internas</h3>
      <div id="inconsistencias"></div>

      <h3 class="section-title">Lacunas Identificadas</h3>
      <div id="lacunas"></div>

      <details>
        <summary>JSON completo</summary>
        <pre id="output"></pre>
      </details>
    </div>
  </div>

  <script>
    const form = document.getElementById("auditForm");
    const statusEl = document.getElementById("status");
    const outputEl = document.getElementById("output");
    const resultPanel = document.getElementById("resultPanel");
    const btnDocx = document.getElementById("btnDocx");
    const btnHtml = document.getElementById("btnHtml");
    const btnJson = document.getElementById("btnJson");

    function setStatus(text, ok = true) {{
      statusEl.textContent = text;
      statusEl.className = ok ? "ok" : "error";
    }}

    function esc(text) {{
      return String(text || "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
    }}

    function quoted(text) {{
      return `"${{esc(text || "")}}"`;
    }}

    function sourceLabel(sourceMap, sourceId) {{
      const src = sourceMap[sourceId];
      if (!src) return sourceId || "-";
      if (src.tipo_fonte === "url") return `Scraping do link: ${{src.fonte}}`;
      return `Documento: ${{src.fonte}}`;
    }}

    function comparisonScope(sourceMap, sourceA, sourceB) {{
      if (sourceA === sourceB) {{
        return `divergencia no mesmo documento (${{sourceLabel(sourceMap, sourceA)}})`;
      }}
      const a = sourceMap[sourceA] || {{}};
      const b = sourceMap[sourceB] || {{}};
      const aIsUrl = a.tipo_fonte === "url";
      const bIsUrl = b.tipo_fonte === "url";
      const aIsEdital = /edital/i.test(a.fonte || "");
      const bIsEdital = /edital/i.test(b.fonte || "");
      if ((aIsUrl && bIsEdital) || (bIsUrl && aIsEdital)) return "scraping vs edital";
      if (aIsUrl || bIsUrl) return "comparacao entre scraping e documento";
      return "comparacao entre documentos";
    }}

    function renderDivergencias(items, sourceMap) {{
      if (!items || items.length === 0) {{
        return '<p class="muted">Nenhuma divergencia encontrada.</p>';
      }}
      return items.map((item, idx) => `
        <div class="item">
          <h4>${{idx + 1}}. ${{esc(item.assunto)}}</h4>
          <p><strong>Escopo:</strong> ${{esc(comparisonScope(sourceMap, item.fonte_a?.source_id, item.fonte_b?.source_id))}}</p>
          <div class="chips">
            <span class="chip">${{esc(item.tipo)}}</span>
            <span class="chip">${{esc(item.categoria)}}</span>
            <span class="chip">Impacto: ${{esc(item.impacto)}}</span>
            <span class="chip">Confianca: ${{Number(item.confianca || 0).toFixed(2)}}</span>
          </div>
          <div class="compare">
            <div>
              <div class="label">Fonte A (${{esc(sourceLabel(sourceMap, item.fonte_a?.source_id))}})</div>
              <div class="evidence">${{quoted(item.fonte_a?.trecho)}}</div>
            </div>
            <div>
              <div class="label">Fonte B (${{esc(sourceLabel(sourceMap, item.fonte_b?.source_id))}})</div>
              <div class="evidence">${{quoted(item.fonte_b?.trecho)}}</div>
            </div>
          </div>
          <p><strong>Explicacao:</strong> ${{esc(item.explicacao)}}</p>
        </div>
      `).join("");
    }}

    function renderInconsistencias(items, sourceMap) {{
      if (!items || items.length === 0) {{
        return '<p class="muted">Nenhuma inconsistencia interna encontrada.</p>';
      }}
      return items.map((item, idx) => `
        <div class="item">
          <h4>${{idx + 1}}. ${{esc(item.assunto)}}</h4>
          <p><strong>Escopo:</strong> divergencia no mesmo documento (${{esc(sourceLabel(sourceMap, item.source_id))}})</p>
          <div class="chips">
            <span class="chip">Fonte: ${{esc(sourceLabel(sourceMap, item.source_id))}}</span>
            <span class="chip">${{esc(item.tipo)}}</span>
            <span class="chip">${{esc(item.categoria)}}</span>
            <span class="chip">Impacto: ${{esc(item.impacto)}}</span>
            <span class="chip">Confianca: ${{Number(item.confianca || 0).toFixed(2)}}</span>
          </div>
          <p><strong>Trecho 1:</strong></p>
          <div class="evidence">${{quoted(item.trecho_1 || item.trecho)}}</div>
          <p><strong>Trecho 2:</strong></p>
          <div class="evidence">${{quoted(item.trecho_2 || item.trecho)}}</div>
          <p><strong>Explicacao:</strong> ${{esc(item.explicacao)}}</p>
        </div>
      `).join("");
    }}

    function renderLacunas(items) {{
      if (!items || items.length === 0) {{
        return '<p class="muted">Nenhuma lacuna identificada.</p>';
      }}
      return items.map((item) => `
        <div class="item">
          <h4>${{esc(item.assunto)}}</h4>
          <div class="chips">
            <span class="chip">Impacto: ${{esc(item.impacto)}}</span>
            <span class="chip">Afetadas: ${{esc((item.fontes_afetadas || []).join(", ") || "-")}}</span>
            <span class="chip">Referencia: ${{esc((item.fontes_referencia || []).join(", ") || "-")}}</span>
          </div>
          <p>${{esc(item.explicacao)}}</p>
        </div>
      `).join("");
    }}

    form.addEventListener("submit", async (ev) => {{
      ev.preventDefault();
      setStatus("Processando auditoria...", true);
      resultPanel.style.display = "none";
      btnDocx.style.display = "none";
      btnHtml.style.display = "none";
      btnJson.style.display = "none";

      const fd = new FormData();
      fd.append("url", document.getElementById("url").value.trim());
      fd.append("file_path", document.getElementById("file_path").value.trim());
      if (document.getElementById("debug").checked) fd.append("debug", "on");
      if (document.getElementById("dynamic_scraping").checked) fd.append("dynamic_scraping", "on");

      const fileInput = document.getElementById("file");
      if (fileInput.files.length > 0) {{
        fd.append("file", fileInput.files[0]);
      }}

      try {{
        const res = await fetch("/audit/simple/run", {{ method: "POST", body: fd }});
        const data = await res.json();
        if (!res.ok) {{
          throw new Error(data.detail || data.message || JSON.stringify(data));
        }}

        const report = data.report;
        const artifacts = data.artifacts;
        const sourceMap = Object.fromEntries((report.mapa_conteudo || []).map((s) => [s.source_id, s]));

        document.getElementById("summaryText").textContent = report.resumo_executivo.visao_geral || "";
        document.getElementById("mFontes").textContent = report.resumo_executivo.total_fontes ?? 0;
        document.getElementById("mDivergencias").textContent = report.resumo_executivo.total_divergencias ?? 0;
        document.getElementById("mInconsistencias").textContent = report.resumo_executivo.total_inconsistencias_internas ?? 0;
        document.getElementById("mLacunas").textContent = report.resumo_executivo.total_lacunas ?? 0;
        document.getElementById("divergencias").innerHTML = renderDivergencias(report.divergencias_encontradas, sourceMap);
        document.getElementById("inconsistencias").innerHTML = renderInconsistencias(report.inconsistencias_internas, sourceMap);
        document.getElementById("lacunas").innerHTML = renderLacunas(report.lacunas_identificadas);
        outputEl.textContent = JSON.stringify(report, null, 2);

        btnDocx.href = artifacts.docx_url;
        btnDocx.style.display = "inline-block";
        btnHtml.href = artifacts.html_url;
        btnHtml.style.display = "inline-block";
        btnJson.href = artifacts.json_url;
        btnJson.style.display = "inline-block";

        setStatus("Auditoria concluida com sucesso.", true);
        resultPanel.style.display = "block";
      }} catch (err) {{
        setStatus("Erro: " + err.message, false);
      }}
    }});
  </script>
</body>
</html>
"""
