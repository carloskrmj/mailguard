import hashlib
import re
from collections import Counter
from typing import Dict, List

import pandas as pd
import streamlit as st
from bs4 import BeautifulSoup, Comment, Doctype


SKIP_TAGS = {"script", "style", "noscript", "meta", "link", "svg"}
ALLOWED_PLACEHOLDERS = {
    "%%Nome%%",
    "%%NomeCurso%%",
    "%%DataEntrevistaTexto%%",
    "%%HoraEntrevista%%",
    "%%LocalEntrevista%%",
    "%%InicioTurmaTexto%%",
    "%%DataFimOfertaTexto%%",
    "%%HashEntrevista%%",
    "%%LinkProcesso%%",
    "%%UrlPrograma%%",
    "%%URLAgenda%%",
    "%%URLReagenda%%",
    "%%URLMatricula%%",
    "%%URLDocumentacao%%",
    "%%URLPagamento%%",
    "%%URLPendencia%%",
    "%%LinkSMS%%",
    "%%Member_Busname%%",
    "%%Member_Addr%%",
    "%%Member_City%%",
    "%%Member_State%%",
    "%%Member_PostalCode%%",
    "%%Member_Country%%",
    "%%view_email_url%%",
    "%%profile_center_url%%",
    "%%unsub_center_url%%",
}

HTML_SNIPPETS = {
    "Título H2": "<h2 style=\"font-family: Arial, sans-serif; color:#002D4B; margin:0 0 12px 0;\">Título</h2>",
    "Parágrafo": "<p style=\"font-family: Arial, sans-serif; font-size:14px; line-height:21px; margin:0 0 14px 0;\">Seu texto aqui.</p>",
    "Texto em negrito": "<strong>Texto em destaque</strong>",
    "Link": "<a href=\"%%UrlPrograma%%\" target=\"_blank\" style=\"color:#002D4B; text-decoration:underline;\">Saiba mais</a>",
    "Lista com bullets": "<ul style=\"margin:0 0 14px 18px; padding:0;\"><li>Item 1</li><li>Item 2</li><li>Item 3</li></ul>",
    "Tabela simples": (
        "<table width=\"100%\" border=\"0\" cellpadding=\"0\" cellspacing=\"0\">"
        "<tr><td style=\"padding:8px; border:1px solid #d9d9d9;\">Coluna 1</td>"
        "<td style=\"padding:8px; border:1px solid #d9d9d9;\">Coluna 2</td></tr></table>"
    ),
    "Botão CTA": (
        "<table border=\"0\" cellpadding=\"0\" cellspacing=\"0\" align=\"center\">"
        "<tr><td bgcolor=\"#002D4D\" style=\"padding:12px 20px;\">"
        "<a href=\"%%URLAgenda%%\" target=\"_blank\" style=\"color:#FFFFFF; text-decoration:none; font-family: Arial, sans-serif; font-size:16px;\"><strong>AGENDAR</strong></a>"
        "</td></tr></table>"
    ),
}


def _html_hash(html: str) -> str:
    return hashlib.sha1(html.encode("utf-8")).hexdigest()


def format_html_for_editor(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    return soup.prettify()


def is_editable_text_node(node) -> bool:
    if isinstance(node, (Comment, Doctype)):
        return False
    parent = node.parent
    if parent is None:
        return False
    if parent.name and parent.name.lower() in SKIP_TAGS:
        return False
    text = str(node)
    if not text.strip():
        return False
    return True


def extract_text_nodes_rows(html: str) -> List[dict]:
    soup = BeautifulSoup(html, "html.parser")
    editable_nodes = [n for n in soup.find_all(string=True) if is_editable_text_node(n)]

    rows = []
    for idx, node in enumerate(editable_nodes):
        txt = str(node)
        rows.append({"id": idx, "original": txt, "editado": txt})
    return rows


def apply_text_node_edits(html: str, edits_by_id: Dict[int, str]) -> str:
    soup = BeautifulSoup(html, "html.parser")
    editable_nodes = [n for n in soup.find_all(string=True) if is_editable_text_node(n)]

    for idx, node in enumerate(editable_nodes):
        if idx in edits_by_id:
            node.replace_with(edits_by_id[idx])

    return str(soup)


def _compact_html_for_editor(html: str) -> str:
    text = html or ""
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def validate_html_placeholders(html: str) -> dict:
    text = html or ""
    token_matches = re.findall(r"%%[^%]+%%", text)
    counts = Counter(token_matches)
    invalid_tokens = sorted(token for token in counts if token not in ALLOWED_PLACEHOLDERS)

    # Detecta tentativas de placeholder quebrado, sem penalizar percentuais CSS (ex: 100%).
    suspicious_fragments_raw = re.findall(r"%{1,2}[A-Za-z][A-Za-z0-9_]*%{1,2}", text)
    suspicious_fragments = sorted(
        {
            frag
            for frag in suspicious_fragments_raw
            if frag not in ALLOWED_PLACEHOLDERS and not re.fullmatch(r"%%[^%]+%%", frag)
        }
    )

    nome_count = counts.get("%%Nome%%", 0)
    warnings = []
    if nome_count > 1:
        warnings.append("A variável %%Nome%% aparece mais de uma vez no HTML.")

    return {
        "is_valid": not invalid_tokens and not suspicious_fragments,
        "invalid_tokens": invalid_tokens,
        "suspicious_fragments": suspicious_fragments,
        "token_counts": dict(counts),
        "warnings": warnings,
    }


def ensure_editor_state(state_key: str, template_html: str) -> None:
    html_hash = _html_hash(template_html)
    hash_key = f"editor_hash_{state_key}"
    rows_key = f"editor_rows_{state_key}"
    raw_key = f"editor_raw_html_{state_key}"
    raw_widget_key = f"editor_raw_html_widget_{state_key}"
    data_editor_key = f"data_editor_{state_key}"

    if st.session_state.get(hash_key) != html_hash:
        fresh_html = format_html_for_editor(template_html)
        st.session_state[hash_key] = html_hash
        st.session_state[rows_key] = extract_text_nodes_rows(template_html)
        st.session_state[raw_key] = fresh_html
        st.session_state[raw_widget_key] = fresh_html

        if data_editor_key in st.session_state:
            st.session_state.pop(data_editor_key)

    if rows_key not in st.session_state:
        st.session_state[rows_key] = extract_text_nodes_rows(template_html)
    if raw_key not in st.session_state or not st.session_state[raw_key]:
        st.session_state[raw_key] = format_html_for_editor(template_html)
    if raw_widget_key not in st.session_state or not st.session_state[raw_widget_key]:
        st.session_state[raw_widget_key] = st.session_state[raw_key]


def render_editor(state_key: str, template_html: str) -> str:
    ensure_editor_state(state_key, template_html)

    hash_key = f"editor_hash_{state_key}"
    mode_key = f"editor_mode_{state_key}"
    prev_mode_key = f"editor_prev_mode_{state_key}"
    rows_key = f"editor_rows_{state_key}"
    raw_state_key = f"editor_raw_html_{state_key}"
    raw_widget_key = f"editor_raw_html_widget_{state_key}"

    mode = st.radio(
        "Modo de edição",
        options=["Texto detectado no HTML", "HTML livre turbo"],
        horizontal=True,
        key=mode_key,
    )

    if st.button("Resetar edição", key=f"reset_editor_{state_key}"):
        st.session_state[rows_key] = extract_text_nodes_rows(template_html)
        fresh_html = format_html_for_editor(template_html)
        st.session_state[raw_state_key] = fresh_html
        st.session_state[raw_widget_key] = fresh_html

    if mode == "Texto detectado no HTML":
        st.session_state[prev_mode_key] = mode

        df = pd.DataFrame(st.session_state[rows_key])
        edited_df = st.data_editor(
            df,
            height=791,
            use_container_width=True,
            hide_index=True,
            disabled=["id", "original"],
            key=f"data_editor_{state_key}",
            column_order=["original", "editado"],
            column_config={
                #"id": st.column_config.NumberColumn("ID", width="small"),
                "original": st.column_config.TextColumn("Original", width="medium"),
                "editado": st.column_config.TextColumn("Editado", width="large"),
            },
        )

        rows = edited_df.to_dict(orient="records")
        st.session_state[rows_key] = rows

        edits = {int(r["id"]): str(r["editado"]) for r in rows}
        edited_html = apply_text_node_edits(template_html, edits)
        st.session_state[hash_key] = _html_hash(edited_html)
        return edited_html

    entering_html_livre = st.session_state.get(prev_mode_key) != "HTML livre turbo"
    if entering_html_livre:
        pretty_html = format_html_for_editor(template_html)
        st.session_state[raw_state_key] = pretty_html
        st.session_state[raw_widget_key] = pretty_html
    else:
        if raw_widget_key not in st.session_state:
            fallback_html = st.session_state.get(raw_state_key, template_html)
            st.session_state[raw_widget_key] = format_html_for_editor(fallback_html)

    st.caption("Editor turbo: snippets, busca/substituição e normalização para acelerar ajustes.")
    toolbar_col1, toolbar_col2, toolbar_col3 = st.columns([1.2, 1.4, 1.2])
    snippet_key = f"editor_snippet_{state_key}"
    search_key = f"editor_search_{state_key}"
    replace_key = f"editor_replace_{state_key}"

    with toolbar_col1:
        st.selectbox("Snippet rápido", list(HTML_SNIPPETS.keys()), key=snippet_key)
        if st.button("Inserir snippet", key=f"insert_snippet_{state_key}", use_container_width=True):
            current = st.session_state.get(raw_widget_key, "")
            snippet = HTML_SNIPPETS.get(st.session_state.get(snippet_key, ""), "")
            st.session_state[raw_widget_key] = f"{current}\n{snippet}".strip()

    with toolbar_col2:
        st.text_input("Buscar", key=search_key, placeholder="Texto ou trecho HTML")
        st.text_input("Substituir por", key=replace_key, placeholder="Novo valor")
        if st.button("Aplicar substituição", key=f"replace_html_{state_key}", use_container_width=True):
            current = st.session_state.get(raw_widget_key, "")
            search_text = st.session_state.get(search_key, "")
            replace_text = st.session_state.get(replace_key, "")
            if search_text:
                st.session_state[raw_widget_key] = current.replace(search_text, replace_text)

    with toolbar_col3:
        if st.button("Normalizar HTML", key=f"normalize_html_{state_key}", use_container_width=True):
            st.session_state[raw_widget_key] = format_html_for_editor(st.session_state.get(raw_widget_key, ""))
        if st.button("Compactar linhas", key=f"compact_html_{state_key}", use_container_width=True):
            st.session_state[raw_widget_key] = _compact_html_for_editor(st.session_state.get(raw_widget_key, ""))
        if st.button("Atualizar da versão atual", key=f"reload_html_{state_key}", use_container_width=True):
            current = st.session_state.get(raw_state_key, template_html)
            st.session_state[raw_widget_key] = format_html_for_editor(current)

    st.text_area("Edite o HTML completo", key=raw_widget_key, height=760)
    st.session_state[raw_state_key] = st.session_state.get(raw_widget_key, "")
    st.session_state[prev_mode_key] = mode
    current_html = st.session_state[raw_state_key]
    st.session_state[hash_key] = _html_hash(current_html)
    return current_html
