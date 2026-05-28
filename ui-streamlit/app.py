import io
import json
import os
import re
import unicodedata
from hashlib import sha1
from html import escape as html_escape
from pathlib import Path

import pandas as pd
import streamlit as st
from docx import Document
from dotenv import load_dotenv
from openai import OpenAI

from app_core.html_editor import render_editor
from app_core.phase_storage import load_result_from_markdown, save_result_as_markdown
from app_core.phase_utils import get_phases_from_result, get_step_payload, phase_sort_key
from app_core.template_scoring import regenerate_template_score_for_payload
from app_core.template_engine import (
    analyze_sms_message_text,
    generate_creative_variants_for_step,
    generate_template_for_step,
    regenerate_sms_for_payload,
)

# rodar a partir da pasta raiz do projeto
# streamlit run ui-streamlit/app.py --server.port 8502

st.set_page_config(page_title="DOCX -> Prompt JSON", layout="wide")
load_dotenv()
st.markdown("<style>.block-container { padding-top: 2.5rem; }</style>", unsafe_allow_html=True)
_img_col, _, _ = st.columns(3)
with _img_col:
    st.image(str(Path(__file__).parent / "assets" / "Midia.png"), use_container_width=True)
st.title("Régua IDE")

ORCHESTRATOR_PROMPT_PATH = Path(__file__).with_name("orquestrador.md")
GENERATED_PHASES_MD_PATH = Path(
    os.getenv(
        "GENERATED_PHASES_MD_PATH",
        str(Path(__file__).resolve().parent.parent / "fases_geradas.md"),
    )
)

SMS_HTML_PREVIEW_TEMPLATE = """<!doctype html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="SMS Preview">
    <style>
    html, body { margin: 0; padding: 0; height: 100%; width: 100%; font-family: sans-serif; background-color: #ECEBEA; line-height: 1.4; }
    .sms-previewer { width: inherit; height: inherit; position: relative; }
    header { height: 45px; background-color: #16325C; text-align: center; color: #fff; padding: 12px 8px 8px; }
    .user-icon { width: 22px; height: 22px; margin: 0 auto 4px; background: url('https://image.s8.exacttarget.com/lib/fe8e1c72746d057a70/m/1/bdf53405-b91f-461f-b82c-d4d8fbe46097.png%27); }
    .from-name { font-size: 12px; }
    .sms-content-container { padding: 24px 12px; }
    .text-bubble { position: relative; padding: 12px; background: white; border-radius: 10px; color: black; display: block; font-size: 14px; max-width: 214px; margin: 0px 54px 8px 7px; word-break: break-word; white-space: pre-wrap; }
    .text-bubble:before { content: ""; position: absolute; z-index: 2; bottom: -2px; left: -7px; height: 20px; border-left: 20px solid white; border-bottom-right-radius: 16px 14px; transform: translate(0, -2px); }
    .text-bubble:after { content: ""; position: absolute; z-index: 3; bottom: -2px; left: 4px; width: 26px; height: 20px; background: #ecebea; border-bottom-right-radius: 10px; transform: translate(-30px, -2px); }
    .clearfix:after { visibility: hidden; display: block; content: ""; clear: both; height: 0; }
    </style>
</head>
<body>
    <div class="sms-previewer">
        <header>
            <div class="user-icon"></div>
            <div class="from-name">[FROM NAME]</div>
        </header>
        <div class="sms-content-container clearfix">
            <div class="text-bubble"><span>{sms_text}</span></div>
        </div>
    </div>
</body>
</html>"""


# VARIÁVEL QUE SÓ SERÁ INSERIDA APÓS O FECHAMENTO DO TEXTO
# %%Programa%% - é o link da imagem do head do template, a princípio serão apenas 3 imagens mas depois vou colocar mais, mas 

def strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(char for char in normalized if not unicodedata.combining(char))


def format_content_token(phase_name: str, step_name: str) -> str:
    raw = f"{phase_name}-{step_name}"
    raw = strip_accents(raw)
    chunks = re.findall(r"[A-Za-z0-9]+|[^A-Za-z0-9\s]", raw)
    formatted_chunks = []
    for chunk in chunks:
        if re.fullmatch(r"[A-Za-z0-9]+", chunk):
            formatted_chunks.append(chunk[:1].upper() + chunk[1:].lower())
        elif chunk in {"(", ")", "-"}:
            formatted_chunks.append(chunk)
    token = "".join(formatted_chunks)
    token = re.sub(r"-{2,}", "-", token).strip("-")
    return token or "NA"


def format_phase_token(phase_key: str) -> str:
    normalized = strip_accents(phase_key).upper()
    match = re.search(r"FASE\s*([0-9]+)", normalized)
    if match:
        return f"FASE{match.group(1)}"
    fallback = re.search(r"([0-9]+)", normalized)
    if fallback:
        return f"FASE{fallback.group(1)}"
    return "FASE"


def normalize_uploaded_html_filename(filename: str) -> str:
    cleaned = Path(str(filename or "").strip()).name
    if not cleaned:
        return ""
    stem = Path(cleaned).stem.strip()
    suffix = Path(cleaned).suffix.lower()
    if not stem:
        return ""
    if suffix not in {".html", ".htm"}:
        suffix = ".html"
    return f"{stem}{suffix}"


def extract_subject_meta_content(html: str) -> str:
    """Extrai o content da tag <meta name='subject'>, se existir."""
    for meta_match in re.finditer(r"<meta\b[^>]*>", html, flags=re.IGNORECASE):
        meta_tag = meta_match.group(0)
        attrs = {
            name.lower(): value
            for name, value in re.findall(r'([a-zA-Z_:][\w:.-]*)\s*=\s*["\']([^"\']*)["\']', meta_tag)
        }
        if attrs.get("name", "").strip().lower() == "subject":
            return attrs.get("content", "").strip()
    return ""


def resolve_download_filenames(
    payload: dict,
    default_email_filename: str,
    default_sms_filename: str,
) -> tuple[str, str]:
    uploaded_name = normalize_uploaded_html_filename(payload.get("uploaded_html_filename", ""))
    if not uploaded_name:
        return default_email_filename, default_sms_filename

    uploaded_path = Path(uploaded_name)
    sms_stem = uploaded_path.stem
    if not re.search(r"(?i)(?:^|[_-])sms$", sms_stem):
        sms_stem = f"{sms_stem}_SMS"
    sms_filename = f"{sms_stem}{uploaded_path.suffix or '.html'}"
    return uploaded_name, sms_filename


def load_orchestrator_prompt(path: Path) -> str:
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError(f"O arquivo de prompt está vazio: {path}")
    return content


def build_template_score_input_hash(payload: dict) -> str:
    data = {
        "title": str(payload.get("title", "")).strip(),
        "content": str(payload.get("content", "")).strip(),
        "cta_text": str(payload.get("cta_text", "")).strip(),
        "html": str(payload.get("html", "")).strip(),
    }
    serialized = json.dumps(data, sort_keys=True, ensure_ascii=False)
    return sha1(serialized.encode("utf-8")).hexdigest()


def empty_template_score(status: str = "not_generated") -> dict:
    return {
        "template_hash": "",
        "total": 0,
        "max_total": 25,
        "percentage": 0.0,
        "categories": [
            {"key": "clareza", "label": "Clareza", "score": 0, "max": 5, "notes": ""},
            {"key": "estrutura", "label": "Estrutura", "score": 0, "max": 5, "notes": ""},
            {"key": "copy", "label": "Copy", "score": 0, "max": 5, "notes": ""},
            {"key": "cta", "label": "CTA", "score": 0, "max": 5, "notes": ""},
            {"key": "conversao", "label": "Conversão", "score": 0, "max": 5, "notes": ""},
        ],
        "justifications": [],
        "overall_notes": "",
        "knowledge": {"local_pdf_dir": "", "local_pdf_count": 0, "fallback_articles_used": False},
        "status": status,
        "error": "",
        "evaluated_at": "",
        "model": "",
    }


def upsert_pipeline_stage(payload: dict, stage_name: str, status: str, artifacts: list[str]) -> None:
    pipeline = payload.get("pipeline", {})
    stages = pipeline.get("stages", [])
    found = False
    for stage in stages:
        if stage.get("stage") == stage_name:
            stage["status"] = status
            stage["artifacts"] = artifacts
            found = True
            break
    if not found:
        stages.append({"stage": stage_name, "status": status, "artifacts": artifacts})
    pipeline["stages"] = stages
    reprocessable = pipeline.get("reprocessable", {})
    reprocessable["score_only"] = True
    pipeline["reprocessable"] = reprocessable
    payload["pipeline"] = pipeline


def build_sms_preview_html(sms_text: str) -> str:
    safe_sms = html_escape(sms_text or "").replace("\n", "<br>")
    return SMS_HTML_PREVIEW_TEMPLATE.replace("{sms_text}", safe_sms)


def build_sms_phone_mock_html(sms_text: str) -> str:
    safe_sms = html_escape(sms_text or "").replace("\n", "<br>")
    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    html, body {{
      margin: 0;
      padding: 0;
      background: #f3f4f6;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    .phone {{
      width: 280px;
      height: 460px;
      margin: 8px auto;
      border: 10px solid #1f2937;
      border-radius: 36px;
      background: #ecebea;
      box-shadow: 0 10px 24px rgba(0, 0, 0, 0.2);
      position: relative;
      overflow: hidden;
    }}
    .notch {{
      position: absolute;
      top: 0;
      left: 50%;
      transform: translateX(-50%);
      width: 120px;
      height: 18px;
      background: #1f2937;
      border-bottom-left-radius: 12px;
      border-bottom-right-radius: 12px;
      z-index: 2;
    }}
    .header {{
      background: #16325C;
      color: #fff;
      text-align: center;
      padding: 20px 8px 10px;
      font-size: 12px;
      position: relative;
    }}
    .body {{
      padding: 16px 10px;
    }}
    .bubble {{
      background: #fff;
      color: #111827;
      padding: 10px 12px;
      border-radius: 12px;
      font-size: 13px;
      line-height: 1.35;
      max-width: 214px;
      word-break: break-word;
      white-space: pre-wrap;
      box-shadow: 0 1px 2px rgba(0,0,0,0.08);
    }}
  </style>
</head>
<body>
  <div class="phone">
    <div class="notch"></div>
    <div class="header">[FROM NAME]</div>
    <div class="body">
      <div class="bubble">{safe_sms}</div>
    </div>
  </div>
</body>
</html>"""


def extract_docx_text(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))

    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    table_lines = []
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                table_lines.append(" | ".join(cells))

    full_text_parts = []
    if paragraphs:
        full_text_parts.append("\n".join(paragraphs))
    if table_lines:
        full_text_parts.append("\n".join(table_lines))
    return "\n\n".join(full_text_parts).strip()


def generate_prompt_json(document_text: str, instructions: str, api_key: str, model: str) -> dict:
    client = OpenAI(api_key=api_key)
    normalized_doc = strip_accents(document_text).lower()
    has_reference_marker = "referencia" in normalized_doc
    reference_instruction = ""
    if has_reference_marker:
        reference_instruction = (
            "\n\nREGRA ADICIONAL OBRIGATÓRIA:\n"
            "- Se uma etapa do documento trouxer seção 'Referência'/'Referencia', "
            "inclua esse conteúdo dentro do campo 'prompt' da etapa, em bloco textual "
            "com o cabeçalho 'REFERÊNCIA (EXEMPLO DO DOCUMENTO):'.\n"
            "- Não crie chave extra no JSON para referência."
        )

    system_msg = (
        "Você é um especialista em escrita de prompts para CRM. "
        "Siga estritamente as instruções do usuário e retorne APENAS JSON válido."
    )
    user_msg = (
        "INSTRUÇÕES DO USUÁRIO:\n"
        f"{instructions}\n\n"
        "CONTEÚDO DO DOCUMENTO:\n"
        f"{document_text}\n\n"
        f"{reference_instruction}\n\n"
        "Retorne somente JSON, sem markdown."
    )

    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.2,
    )
    return json.loads(response.choices[0].message.content)


def render_phase_cards(phases: dict) -> None:
    if not phases:
        st.info("O JSON retornado não contém fases no formato esperado.")
        return

    st.subheader("PLATAFORMA DE VALIDAÇÃO DE CONTEÚDO")
    phase_names = sorted(phases.keys(), key=phase_sort_key)
    cards_per_row = 3

    for row_start in range(0, len(phase_names), cards_per_row):
        row_phase_names = phase_names[row_start : row_start + cards_per_row]
        row_columns = st.columns(cards_per_row)

        for col_index, phase_name in enumerate(row_phase_names):
            phase_data = phases.get(phase_name, {})
            phase_display_name = (
                phase_data.get("nome_fase", phase_name)
                if isinstance(phase_data, dict)
                else phase_name
            )
            step_names = (
                [key for key in phase_data.keys() if key != "nome_fase"]
                if isinstance(phase_data, dict)
                else []
            )

            with row_columns[col_index]:
                with st.container(border=True):
                    st.markdown(f"**{phase_display_name}**")
                    st.caption(phase_name)
                    for step_name in step_names:
                        if st.button(
                            step_name,
                            key=f"step_btn_{phase_name}_{step_name}",
                            use_container_width=True,
                        ):
                            st.session_state["selected_phase"] = phase_name
                            st.session_state["selected_step"] = step_name


def process_uploaded_docx(uploaded_docx, api_key: str, model: str) -> bool:
    file_bytes = uploaded_docx.getvalue()
    document_text = extract_docx_text(file_bytes)

    if not api_key:
        st.error("OPENAI_API_KEY não encontrada no .env.")
        return False
    if not document_text.strip():
        st.error("Não foi possível extrair texto do arquivo .docx enviado.")
        return False

    with st.spinner("Gerando fases a partir do documento..."):
        try:
            instructions = load_orchestrator_prompt(ORCHESTRATOR_PROMPT_PATH)
            result = generate_prompt_json(
                document_text=document_text,
                instructions=instructions,
                api_key=api_key,
                model=model,
            )
            st.session_state["generated_result"] = result
            st.session_state.pop("selected_phase", None)
            st.session_state.pop("selected_step", None)
            st.session_state.pop("generated_html_payloads", None)
            save_result_as_markdown(result, GENERATED_PHASES_MD_PATH)
            st.success("Fases geradas e salvas com sucesso.")
            return True
        except Exception as exc:
            st.error(f"Erro ao gerar JSON: {exc}")
            return False


def render_selected_step(phases: dict, api_key: str, model: str, render_height: int, generate_subject: bool) -> None:
    selected_phase = st.session_state.get("selected_phase")
    selected_step = st.session_state.get("selected_step")
    if not selected_phase or not selected_step:
        return

    step_payload = get_step_payload(phases, selected_phase, selected_step)
    if not step_payload:
        return

    phase_display_name = phases[selected_phase].get("nome_fase", selected_phase)
    st.markdown(f"### {phase_display_name} - {selected_step}")
    st.caption("Fluxo: 1) Geração  2) Avaliação  3) Edição  4) Exportação")

    selected_key = f"{selected_phase}::{selected_step}"

    with st.container(border=True):
        st.markdown("#### 1. Geração e Entrada")
        col_generate, col_load, col_prompt = st.columns([1.4, 1, 1])
        with col_generate:
            if st.button("Gerar template HTML desta etapa", key=f"generate_html_{selected_phase}_{selected_step}"):
                if not api_key:
                    st.error("OPENAI_API_KEY não encontrada no .env.")
                else:
                    with st.spinner("Gerando email, adaptando SMS e avaliando score do template..."):
                        try:
                            client = OpenAI(api_key=api_key)
                            html_payload = generate_template_for_step(
                                client=client,
                                phase_key=selected_phase,
                                phase_name=phase_display_name,
                                step_key=selected_step,
                                step_prompt=step_payload["prompt"],
                                model=model,
                                generate_subject=generate_subject,
                            )
                            payloads = st.session_state.get("generated_html_payloads", {})
                            payloads[selected_key] = html_payload
                            st.session_state["generated_html_payloads"] = payloads
                            st.success("Email, SMS e score do template gerados com sucesso.")
                        except Exception as exc:
                            st.error(f"Erro ao gerar template HTML: {exc}")

        with col_load:
            uploaded_html = st.file_uploader(
                "Carregar HTML",
                type=["html", "htm"],
                key=f"upload_html_{selected_phase}_{selected_step}",
                help="O HTML carregado será exibido no editor e no preview desta etapa.",
            )

        with col_prompt:
            with st.expander("Ver prompt da etapa", expanded=False):
                st.code(step_payload["prompt"], language="text")

        if uploaded_html is not None:
            try:
                file_bytes = uploaded_html.getvalue()
                upload_sig = sha1(file_bytes).hexdigest()
                upload_sig_key = f"upload_html_sig_{selected_key}"
                if st.session_state.get(upload_sig_key) == upload_sig:
                    # Evita sobrescrever payload/score em todo rerun com o mesmo arquivo já carregado.
                    pass
                else:
                    st.session_state[upload_sig_key] = upload_sig
                try:
                    html_loaded = file_bytes.decode("utf-8")
                except UnicodeDecodeError:
                    html_loaded = file_bytes.decode("latin-1")

                if st.session_state.get(upload_sig_key) == upload_sig:
                    payloads = st.session_state.get("generated_html_payloads", {})
                    html_payload = payloads.get(
                        selected_key,
                        {
                            "subject": "",
                            "content": "",
                            "title": "",
                            "phase_key": selected_phase,
                            "phase_name": phase_display_name,
                            "step_key": selected_step,
                            "sms_text": "",
                            "sms": {
                                "text": "",
                                "char_count": 0,
                                "max_chars": 160,
                                "status": "not_generated",
                                "source": "manual_html",
                                "rules": {},
                            },
                            "pipeline": {
                                "stages": [
                                    {
                                        "stage": "email_generation",
                                        "status": "uploaded_html",
                                        "artifacts": ["html"],
                                    },
                                    {
                                        "stage": "sms_adaptation",
                                        "status": "not_generated",
                                        "artifacts": ["sms_text"],
                                    },
                                    {
                                        "stage": "template_scoring",
                                        "status": "not_generated",
                                        "artifacts": ["template_score"],
                                    },
                                ],
                                "reprocessable": {"sms_only": True, "score_only": True},
                            },
                        },
                    )
                    # Só inicializa/zera score quando de fato um novo arquivo foi carregado.
                    previous_sig = st.session_state.get(f"upload_html_applied_sig_{selected_key}")
                    if previous_sig != upload_sig:
                        subject_from_meta = extract_subject_meta_content(html_loaded)
                        html_payload["html"] = html_loaded
                        html_payload["subject"] = subject_from_meta or "Assunto não disponível para HTML carregado"
                        html_payload["uploaded_html_filename"] = normalize_uploaded_html_filename(uploaded_html.name)
                        html_payload["template_score"] = empty_template_score(status="not_generated")
                        payloads[selected_key] = html_payload
                        st.session_state["generated_html_payloads"] = payloads
                        st.session_state[f"upload_html_applied_sig_{selected_key}"] = upload_sig
                        st.success("Template HTML carregado com sucesso.")
                        st.caption(f"{html_payload['uploaded_html_filename']}: {html_payload['subject']}")
            except Exception as exc:
                st.error(f"Erro ao carregar HTML: {exc}")

    payloads = st.session_state.get("generated_html_payloads", {})
    selected_payload = payloads.get(selected_key)
    if not selected_payload:
        return

    with st.container(border=True):
        st.markdown("#### 2. Avaliação do Template")
    template_score = selected_payload.get("template_score", empty_template_score())
    current_hash = build_template_score_input_hash(selected_payload)
    score_hash = str(template_score.get("template_hash", "")).strip()
    score_status = str(template_score.get("status", "not_generated")).strip() or "not_generated"
    score_stale = score_hash and score_hash != current_hash

    score_left_col, score_right_col = st.columns([1, 2], gap="large")
    with score_left_col:
        total_label = "Score total"
        total_value = f"{template_score.get('total', 0)} / {template_score.get('max_total', 25)}"
        pct_label = "Percentual"
        pct_value = f"{template_score.get('percentage', 0)}%"
        st.markdown(
            f"""
            <div class="score-stack">
              <div class="score-card">
                <div class="score-label">{total_label}</div>
                <div class="score-value">{total_value}</div>
              </div>
              <div class="score-card">
                <div class="score-label">{pct_label}</div>
                <div class="score-value">{pct_value}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with score_right_col:
        evaluated_at = str(template_score.get("evaluated_at", "")).strip()
        model_used = str(template_score.get("model", "")).strip()
        if evaluated_at:
            st.caption(f"Avaliado em: {evaluated_at}")
        if model_used:
            st.caption(f"Modelo: {model_used}")

        action_col1, _ = st.columns([1, 2])
        with action_col1:
            if st.button("Recalcular score do template", key=f"regenerate_score_{selected_phase}_{selected_step}"):
                if not api_key:
                    st.error("OPENAI_API_KEY não encontrada no .env.")
                else:
                    with st.spinner("Recalculando score com base no template e referências..."):
                        try:
                            client = OpenAI(api_key=api_key)
                            score_payload = regenerate_template_score_for_payload(
                                client=client,
                                payload=selected_payload,
                                model=model,
                            )
                            selected_payload["template_score"] = score_payload
                            upsert_pipeline_stage(
                                selected_payload,
                                stage_name="template_scoring",
                                status=score_payload.get("status", "error"),
                                artifacts=["template_score"],
                            )
                            payloads[selected_key] = selected_payload
                            st.session_state["generated_html_payloads"] = payloads
                            st.success("Score recalculado com sucesso.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Erro ao recalcular score: {exc}")

    with score_right_col:
        if score_status == "error":
            st.warning(f"Falha ao gerar score: {template_score.get('error', 'erro desconhecido')}")
        elif score_status == "not_generated":
            st.info("Score ainda não foi gerado para este template.")

        if score_stale:
            st.warning("O score está desatualizado em relação ao HTML atual. Recalcule para refletir as últimas edições.")

        categories = template_score.get("categories", [])
        if categories:
            card_cols = st.columns(len(categories))
            for idx, row in enumerate(categories):
                with card_cols[idx]:
                    score_val = int(row.get("score", 0))
                    score_max = int(row.get("max", 5))
                    label = row.get("label", row.get("key", "Categoria"))
                    st.markdown(f"**{label}**")
                    st.progress(score_val / score_max if score_max else 0.0, text=f"{score_val}/{score_max}")

            score_df = pd.DataFrame(
                [
                    {
                        "Categoria": row.get("label", row.get("key", "")),
                        "Score": row.get("score", 0),
                        "Máximo": row.get("max", 5),
                        "Notas": row.get("notes", ""),
                    }
                    for row in categories
                ]
            )
            with st.expander("Detalhes por categoria", expanded=False):
                st.dataframe(score_df, use_container_width=True, hide_index=True)

        knowledge_meta = template_score.get("knowledge", {})
        st.caption(
            "Base de evidência: "
            f"{knowledge_meta.get('local_pdf_count', 0)} PDF(s) local(is) "
            f"{'(com fallback em artigos)' if knowledge_meta.get('fallback_articles_used', False) else '(sem fallback web)'}"
        )

        justifications = template_score.get("justifications", [])
        if justifications:
            for item in justifications:
                cat = str(item.get("category_key", "")).strip()
                with st.expander(f"Justificativa: {cat}", expanded=False):
                    reason = str(item.get("reason", "")).strip()
                    if reason:
                        st.write(reason)
                    evs = item.get("evidence", [])
                    if not evs:
                        st.caption("Sem evidências disponíveis para esta categoria.")
                    for ev in evs:
                        source = str(ev.get("source", "")).strip() or "fonte não informada"
                        source_type = str(ev.get("source_type", "")).strip()
                        page = ev.get("page")
                        snippet = str(ev.get("snippet", "")).strip()
                        url = str(ev.get("url", "")).strip()
                        doi = str(ev.get("doi", "")).strip()
                        label = f"{source} [{source_type}]"
                        if page:
                            label += f" p.{page}"
                        st.markdown(f"- **{label}**")
                        if snippet:
                            st.caption(snippet)
                        if doi:
                            st.caption(f"DOI: {doi}")
                        if url:
                            st.caption(f"URL: {url}")

    conteudo_token = format_content_token(phase_display_name, selected_step)
    fase_token = format_phase_token(selected_phase)
    default_email_filename = f"IDESP_ESPECIALIZAÇÃO_2026_{conteudo_token}_{fase_token}_V0_REGULAR.html"
    default_sms_filename = f"SMS_{conteudo_token}_{fase_token}.html"
    download_filename, sms_filename = resolve_download_filenames(
        payload=selected_payload,
        default_email_filename=default_email_filename,
        default_sms_filename=default_sms_filename,
    )
    col_edit, col_channels = st.columns([1.35, 1], gap="large")
    with col_edit:
        st.markdown("#### 3. Edição")
        with st.container(border=True):
            html_renderizado = render_editor(
                state_key=selected_key,
                template_html=selected_payload["html"],
            )
        selected_payload["html"] = html_renderizado
        payloads[selected_key] = selected_payload
        st.session_state["generated_html_payloads"] = payloads

    with col_channels:
        st.markdown("#### 4. Canais e Exportação")
        with st.container(border=True):
            tab_email, tab_sms = st.tabs(["Email", "SMS"])
            with tab_email:
                email_header_col1, email_header_col2 = st.columns([2, 1])
                with email_header_col1:
                    st.markdown("##### Preview Email")
                with email_header_col2:
                    st.download_button(
                        "Baixar HTML editado",
                        data=html_renderizado,
                        file_name=download_filename,
                        mime="text/html",
                        key=f"download_html_{selected_phase}_{selected_step}",
                        use_container_width=True,
                    )
                st.components.v1.html(html_renderizado, height=render_height, scrolling=True)

            with tab_sms:
                st.markdown("##### Texto SMS")
                sms_payload = selected_payload.get("sms", {})
                sms_text = selected_payload.get("sms_text", sms_payload.get("text", ""))
                max_chars = int(sms_payload.get("max_chars", 160))
                sms_status = sms_payload.get("status", "na")
                sms_source = sms_payload.get("source", "na")
                sms_generated_at = sms_payload.get("generated_at", "")
                sms_editor_key = f"sms_editor_{selected_key}"
                sms_sync_key = f"sms_editor_sync_{selected_key}"
                sms_signature = f"{sms_generated_at}|{sms_source}|{sms_text}"
                if st.session_state.get(sms_sync_key) != sms_signature:
                    st.session_state[sms_editor_key] = sms_text
                    st.session_state[sms_sync_key] = sms_signature
                st.text_area(
                    "SMS adaptado do email",
                    height=260,
                    key=sms_editor_key,
                )
                edited_sms_text = st.session_state.get(sms_editor_key, "")
                sms_analysis = analyze_sms_message_text(edited_sms_text)
                selected_payload["sms_text"] = edited_sms_text
                selected_payload["sms"] = {
                    **sms_payload,
                    "text": edited_sms_text,
                    "char_count": sms_analysis["char_count"],
                    "max_chars": max_chars,
                    "rules": sms_analysis["rules"],
                    "source": "manual_edit" if edited_sms_text != sms_text else sms_source,
                    "status": sms_status,
                    "generated_at": sms_generated_at or sms_analysis["generated_at"],
                }
                payloads[selected_key] = selected_payload
                st.session_state["generated_html_payloads"] = payloads

                st.caption(f"Caracteres (contagem SMS): {sms_analysis['char_count']} / {max_chars}")
                rules = sms_analysis.get("rules", {})
                sms_warnings = []
                if not rules.get("starts_with_prefix", False):
                    sms_warnings.append('O SMS precisa começar com "FGV: ".')
                if not rules.get("ends_with_optout", False):
                    sms_warnings.append('O SMS precisa terminar com "(p/ sair envie ENCERRAR)".')
                if rules.get("has_accents", False):
                    sms_warnings.append("Remova acentos e cedilha do SMS.")
                if not rules.get("contains_only_allowed_variables", False):
                    sms_warnings.append("Use apenas variáveis permitidas no SMS.")
                if not rules.get("contains_link_tag", False):
                    sms_warnings.append("Inclua a variável obrigatória %%LinkSMS%% no SMS.")
                if not rules.get("within_total_limit", False):
                    sms_warnings.append("SMS acima do limite configurado.")
                if sms_warnings:
                    with st.expander("Validações do SMS", expanded=True):
                        for warning in sms_warnings:
                            st.warning(warning)
                st.caption(
                    f"Corpo estimado: {rules.get('body_estimated_chars', 0)} / {rules.get('body_budget', 130)} "
                    f"(sem link)."
                )
                if rules.get("contains_link_tag", False):
                    st.caption(
                        f"Com %%LinkSMS%%: sobram {rules.get('body_text_budget_if_link', 109)} caracteres para texto."
                    )
                sms_html_content = build_sms_preview_html(edited_sms_text)
                action_col1, action_col2 = st.columns([1, 1])
                with action_col1:
                    if st.button("Reprocessar SMS", key=f"regenerate_sms_{selected_phase}_{selected_step}"):
                        if not api_key:
                            st.error("OPENAI_API_KEY não encontrada no .env.")
                        else:
                            with st.spinner("Reprocessando apenas o SMS a partir do conteúdo do email..."):
                                try:
                                    client = OpenAI(api_key=api_key)
                                    sms_payload = regenerate_sms_for_payload(
                                        client=client,
                                        payload=selected_payload,
                                        model=model,
                                    )
                                    selected_payload["sms"] = sms_payload
                                    selected_payload["sms_text"] = sms_payload.get("text", "")
                                    pipeline = selected_payload.get("pipeline", {})
                                    stages = pipeline.get("stages", [])
                                    sms_stage_updated = False
                                    for stage in stages:
                                        if stage.get("stage") == "sms_adaptation":
                                            stage["status"] = sms_payload.get("status", "generated")
                                            sms_stage_updated = True
                                            break
                                    if not sms_stage_updated:
                                        stages.append(
                                            {
                                                "stage": "sms_adaptation",
                                                "status": sms_payload.get("status", "generated"),
                                                "artifacts": ["sms_text"],
                                            }
                                        )
                                    pipeline["stages"] = stages
                                    reprocessable = pipeline.get("reprocessable", {})
                                    reprocessable["sms_only"] = True
                                    reprocessable["score_only"] = True
                                    pipeline["reprocessable"] = reprocessable
                                    selected_payload["pipeline"] = pipeline
                                    payloads[selected_key] = selected_payload
                                    st.session_state["generated_html_payloads"] = payloads
                                    st.success("SMS reprocessado com sucesso.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Erro ao reprocessar SMS: {exc}")
                with action_col2:
                    st.download_button(
                        "Baixar SMS",
                        data=sms_html_content,
                        file_name=sms_filename,
                        mime="text/html",
                        key=f"download_sms_{selected_phase}_{selected_step}",
                        use_container_width=True,
                    )
                st.markdown("##### Preview celular")
                st.components.v1.html(build_sms_phone_mock_html(edited_sms_text), height=359, scrolling=False)

    with st.container(border=True):
        st.markdown("#### 5. Variações Criativas")
        st.caption(
            "A IA tem liberdade para criar 3 layouts alternativos do corpo do email. "
            "Header, rodapé, bloco de contato e imagem FGV são mantidos fixos."
        )

        creative_direction_key = f"creative_direction_{selected_key}"
        creative_variants_key = f"creative_variants_{selected_key}"

        st.text_area(
            "Direção criativa (opcional)",
            key=creative_direction_key,
            height=80,
            placeholder="Ex: destaque os benefícios do MBA com blocos coloridos e linguagem motivacional",
        )
        user_direction = st.session_state.get(creative_direction_key, "")

        if st.button("Gerar 3 variações criativas", key=f"gen_creative_{selected_phase}_{selected_step}"):
            if not api_key:
                st.error("OPENAI_API_KEY não encontrada no .env.")
            else:
                with st.spinner("Gerando 3 variações criativas (pode levar alguns segundos)..."):
                    try:
                        client = OpenAI(api_key=api_key)
                        variants = generate_creative_variants_for_step(
                            client=client,
                            phase_key=selected_phase,
                            phase_name=phase_display_name,
                            step_key=selected_step,
                            step_payload=step_payload,
                            user_direction=user_direction,
                            model=model,
                        )
                        st.session_state[creative_variants_key] = variants
                        st.success("3 variações criativas geradas com sucesso.")
                    except Exception as exc:
                        st.error(f"Erro ao gerar variações criativas: {exc}")

        creative_variants = st.session_state.get(creative_variants_key)
        if creative_variants:
            creative_titulo = step_payload.get("titulo", phase_display_name)
            tab_labels = [v["variant_label"] for v in creative_variants]
            tabs = st.tabs(tab_labels)
            for tab_idx, (tab, variant) in enumerate(zip(tabs, creative_variants)):
                with tab:
                    v_index = variant["variant_index"]
                    creative_filename = (
                        f"IDESP_ESPECIALIZAÇÃO_2026_{conteudo_token}_{fase_token}"
                        f"_CRIATIVO_V{v_index}.html"
                    )

                    # ── Score ──────────────────────────────────────────────
                    with st.container(border=True):
                        st.markdown("##### Score")
                        c_score = variant.get("template_score", empty_template_score())
                        c_score_status = str(c_score.get("status", "not_generated")).strip() or "not_generated"

                        sc_left, sc_right = st.columns([1, 2], gap="large")
                        with sc_left:
                            st.markdown(
                                f"""
                                <div class="score-stack">
                                  <div class="score-card">
                                    <div class="score-label">Score total</div>
                                    <div class="score-value">{c_score.get('total', 0)} / {c_score.get('max_total', 25)}</div>
                                  </div>
                                  <div class="score-card">
                                    <div class="score-label">Percentual</div>
                                    <div class="score-value">{c_score.get('percentage', 0)}%</div>
                                  </div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

                        with sc_right:
                            sc_btn_col, _ = st.columns([1, 2])
                            with sc_btn_col:
                                if st.button(
                                    "Calcular score",
                                    key=f"score_creative_{selected_phase}_{selected_step}_{v_index}",
                                    use_container_width=True,
                                ):
                                    if not api_key:
                                        st.error("OPENAI_API_KEY não encontrada no .env.")
                                    else:
                                        with st.spinner("Calculando score..."):
                                            try:
                                                client = OpenAI(api_key=api_key)
                                                score_input = {
                                                    "html": variant["html"],
                                                    "title": creative_titulo,
                                                    "content": "",
                                                    "cta_text": variant.get("cta_text", ""),
                                                }
                                                new_score = regenerate_template_score_for_payload(
                                                    client=client,
                                                    payload=score_input,
                                                    model=model,
                                                )
                                                creative_variants[tab_idx]["template_score"] = new_score
                                                st.session_state[creative_variants_key] = creative_variants
                                                st.success("Score calculado.")
                                                st.rerun()
                                            except Exception as exc:
                                                st.error(f"Erro ao calcular score: {exc}")

                            if c_score_status == "error":
                                st.warning(f"Falha: {c_score.get('error', 'erro desconhecido')}")
                            elif c_score_status == "not_generated":
                                st.info("Score ainda não calculado para esta variação.")

                            c_categories = c_score.get("categories", [])
                            if c_categories:
                                cat_cols = st.columns(len(c_categories))
                                for cat_idx, cat_row in enumerate(c_categories):
                                    with cat_cols[cat_idx]:
                                        cat_val = int(cat_row.get("score", 0))
                                        cat_max = int(cat_row.get("max", 5))
                                        cat_label = cat_row.get("label", cat_row.get("key", ""))
                                        st.markdown(f"**{cat_label}**")
                                        st.progress(
                                            cat_val / cat_max if cat_max else 0.0,
                                            text=f"{cat_val}/{cat_max}",
                                        )

                    # ── Edição (esq) + Preview (dir) ───────────────────────
                    cv_edit_col, cv_preview_col = st.columns([1.35, 1], gap="large")
                    with cv_edit_col:
                        st.markdown("##### Edição")
                        with st.container(border=True):
                            html_renderizado_creative = render_editor(
                                state_key=f"creative_{selected_key}_{v_index}",
                                template_html=variant["html"],
                            )
                        creative_variants[tab_idx]["html"] = html_renderizado_creative
                        st.session_state[creative_variants_key] = creative_variants

                    with cv_preview_col:
                        dl_col2, _ = st.columns([1, 2])
                        with dl_col2:
                            st.download_button(
                                "Baixar HTML",
                                data=html_renderizado_creative,
                                file_name=creative_filename,
                                mime="text/html",
                                key=f"download_creative_{selected_phase}_{selected_step}_{v_index}",
                                use_container_width=True,
                            )
                        st.components.v1.html(html_renderizado_creative, height=render_height, scrolling=True)


with st.sidebar:
    st.header("Configuração")
    model = st.text_input("Modelo OpenAI", value=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))
    render_height = st.slider("Altura do preview", min_value=400, max_value=2000, value=850, step=50)
    generate_subject = st.checkbox("Gerar linha de assunto", value=True)

api_key = os.getenv("OPENAI_API_KEY", "")

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2.4rem;
        padding-bottom: 2rem;
        max-width: 1800px;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    div[data-testid="stFileUploader"] {
        max-width: 420px;
    }
    div[data-testid="column"] div.stButton > button {
        min-height: 42px;
        border-radius: 10px;
        font-weight: 600;
    }
    div[data-testid="stMetric"] {
        border: 1px solid #E6E8EC;
        border-radius: 12px;
        padding: 0.6rem 0.8rem;
        background: #FAFBFC;
    }
    div[data-testid="stMetricLabel"] {
        color: #1F2937 !important;
    }
    div[data-testid="stMetricLabel"] * {
        color: #1F2937 !important;
    }
    div[data-testid="stMetricLabel"] p {
        color: #1F2937 !important;
    }
    div[data-testid="stMetricValue"] {
        color: #111827 !important;
    }
    div[data-testid="stMetricValue"] * {
        color: #111827 !important;
    }
    .score-stack {
        display: flex;
        flex-direction: column;
        gap: 12px;
        min-height: 420px;
    }
    .score-card {
        border: 1px solid #E6E8EC;
        border-radius: 12px;
        background: #FAFBFC;
        padding: 14px 16px;
        min-height: 204px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .score-label {
        color: #1F2937;
        font-size: 0.96rem;
        font-weight: 700;
        line-height: 1.2;
    }
    .score-value {
        color: #111827;
        font-size: 2rem;
        font-weight: 700;
        line-height: 1;
    }
    div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stAlert"]) {
        margin-bottom: 0.45rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "generated_result" not in st.session_state:
    persisted_result = load_result_from_markdown(GENERATED_PHASES_MD_PATH)
    if persisted_result is not None:
        st.session_state["generated_result"] = persisted_result

new_file = st.file_uploader("Gerar novas fases", type=["docx"], key="top_new_docx")
if new_file is not None:
    new_file_sig = sha1(new_file.getvalue()).hexdigest()
    if st.session_state.get("top_new_docx_processed_sig") != new_file_sig:
        processed_ok = process_uploaded_docx(new_file, api_key=api_key, model=model)
        if processed_ok:
            st.session_state["top_new_docx_processed_sig"] = new_file_sig

tab_ide, tab_mestradao = st.tabs(["Régua IDE", "Mestradão"])
with tab_ide:
    if "generated_result" in st.session_state:
        generated_result = st.session_state["generated_result"]
        phases = get_phases_from_result(generated_result)
        render_phase_cards(phases)
        render_selected_step(
            phases=phases,
            api_key=api_key,
            model=model,
            render_height=render_height,
            generate_subject=generate_subject,
        )
    else:
        st.info("Envie um arquivo .docx em 'Gerar novas fases' para iniciar a régua.")
