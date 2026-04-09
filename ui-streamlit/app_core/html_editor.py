import hashlib
from typing import Dict, List

import pandas as pd
import streamlit as st
from bs4 import BeautifulSoup, Comment, Doctype


SKIP_TAGS = {"script", "style", "noscript", "meta", "link", "svg"}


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
        options=["Texto detectado no HTML", "HTML livre"],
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

    entering_html_livre = st.session_state.get(prev_mode_key) != "HTML livre"
    if entering_html_livre:
        pretty_html = format_html_for_editor(template_html)
        st.session_state[raw_state_key] = pretty_html
        st.session_state[raw_widget_key] = pretty_html
    else:
        if raw_widget_key not in st.session_state:
            fallback_html = st.session_state.get(raw_state_key, template_html)
            st.session_state[raw_widget_key] = format_html_for_editor(fallback_html)

    st.text_area("Edite o HTML completo", key=raw_widget_key, height=320)
    st.session_state[raw_state_key] = st.session_state.get(raw_widget_key, "")
    st.session_state[prev_mode_key] = mode
    current_html = st.session_state[raw_state_key]
    st.session_state[hash_key] = _html_hash(current_html)
    return current_html
