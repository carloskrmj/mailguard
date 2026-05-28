"""FastAPI bridge for the Régua IDE UI.

Wraps the existing `ui-streamlit/app_core` modules and exposes them as REST
endpoints so the new React frontend can drive the same workflow without
re-implementing any AI logic in Node.
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import sys
import unicodedata
from hashlib import sha1
from html import escape as html_escape
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Ensure we can import the existing python modules from the streamlit project
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
STREAMLIT_ROOT = PROJECT_ROOT / "ui-streamlit"
for path in (PROJECT_ROOT, STREAMLIT_ROOT):
    sp = str(path)
    if sp not in sys.path:
        sys.path.insert(0, sp)

from docx import Document  # noqa: E402
from openai import OpenAI  # noqa: E402

from app_core.phase_storage import (  # noqa: E402
    load_result_from_markdown,
    save_result_as_markdown,
)
from app_core.phase_utils import (  # noqa: E402
    get_phases_from_result,
    get_step_payload,
    phase_sort_key,
)
from app_core.template_engine import (  # noqa: E402
    analyze_sms_message_text,
    generate_creative_variants_for_step,
    generate_template_for_step,
    regenerate_sms_for_payload,
)
from app_core.template_scoring import (  # noqa: E402
    regenerate_template_score_for_payload,
)

load_dotenv()

ORCHESTRATOR_PROMPT_PATH = STREAMLIT_ROOT / "orquestrador.md"
GENERATED_PHASES_MD_PATH = Path(
    os.getenv(
        "GENERATED_PHASES_MD_PATH",
        str(PROJECT_ROOT / "fases_geradas.md"),
    )
)
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

# Geração de headers para variações criativas (MVP local — usuário sobe na FGV manualmente).
GENERATED_HEADERS_DIR = Path(__file__).resolve().parent / "generated_headers"
GENERATED_HEADERS_DIR.mkdir(parents=True, exist_ok=True)
HEADER_IMAGE_MODEL = os.getenv("HEADER_IMAGE_MODEL", "gpt-image-1")
HEADER_IMAGE_QUALITY = os.getenv("HEADER_IMAGE_QUALITY", "medium")
HEADER_IMAGE_SOURCE_SIZE = "1536x1024"  # tamanho mais próximo de banner suportado pelo gpt-image-1
HEADER_HTML_DISPLAY_WIDTH = 600  # largura final do <img> no HTML do email
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")


# ---------------------------------------------------------------------------
# Helpers (mirrors ui-streamlit/app.py)
# ---------------------------------------------------------------------------
def strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(char for char in normalized if not unicodedata.combining(char))


def format_content_token(phase_name: str, step_name: str) -> str:
    raw = f"{phase_name}-{step_name}"
    raw = strip_accents(raw)
    chunks = re.findall(r"[A-Za-z0-9]+|[^A-Za-z0-9\s]", raw)
    formatted_chunks: list[str] = []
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
    for meta_match in re.finditer(r"<meta\b[^>]*>", html, flags=re.IGNORECASE):
        meta_tag = meta_match.group(0)
        attrs = {
            name.lower(): value
            for name, value in re.findall(
                r'([a-zA-Z_:][\w:.-]*)\s*=\s*["\']([^"\']*)["\']', meta_tag
            )
        }
        if attrs.get("name", "").strip().lower() == "subject":
            return attrs.get("content", "").strip()
    return ""


def extract_docx_text(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    table_lines: list[str] = []
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                table_lines.append(" | ".join(cells))
    parts: list[str] = []
    if paragraphs:
        parts.append("\n".join(paragraphs))
    if table_lines:
        parts.append("\n".join(table_lines))
    return "\n\n".join(parts).strip()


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


def load_orchestrator_prompt() -> str:
    content = ORCHESTRATOR_PROMPT_PATH.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError(f"O arquivo de prompt está vazio: {ORCHESTRATOR_PROMPT_PATH}")
    return content


def require_api_key() -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=400, detail="OPENAI_API_KEY não encontrada no .env.")
    return api_key


def get_client() -> OpenAI:
    return OpenAI(api_key=require_api_key())


SMS_HTML_PREVIEW_TEMPLATE = """<!doctype html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="SMS Preview">
    <style>
    html, body { margin: 0; padding: 0; height: 100%; width: 100%; font-family: sans-serif; background-color: #ECEBEA; line-height: 1.4; }
    .sms-previewer { width: inherit; height: inherit; position: relative; }
    header { height: 45px; background-color: #16325C; text-align: center; color: #fff; padding: 12px 8px 8px; }
    .user-icon { width: 22px; height: 22px; margin: 0 auto 4px; background: url('https://image.s8.exacttarget.com/lib/fe8e1c72746d057a70/m/1/bdf53405-b91f-461f-b82c-d4d8fbe46097.png'); }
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


def build_sms_preview_html(sms_text: str) -> str:
    safe_sms = html_escape(sms_text or "").replace("\n", "<br>")
    return SMS_HTML_PREVIEW_TEMPLATE.replace("{sms_text}", safe_sms)


_HEADER_IMG_TAG_RE = re.compile(
    r"<img\b([^>]*\balt\s*=\s*[\"']header[\"'][^>]*)>", re.IGNORECASE
)
_HEADER_IMG_SRC_RE = re.compile(r"\bsrc\s*=\s*[\"'][^\"']*[\"']", re.IGNORECASE)
_HEADER_IMG_WIDTH_RE = re.compile(r"\bwidth\s*=\s*[\"'][^\"']*[\"']", re.IGNORECASE)
_HEADER_IMG_HEIGHT_RE = re.compile(r"\bheight\s*=\s*[\"'][^\"']*[\"']", re.IGNORECASE)


def _swap_header_in_html(
    html: str,
    new_src: str,
    new_width: int | None = None,
    new_height: int | None = None,
) -> tuple[str, bool]:
    """Substitui o src do primeiro <img alt='header'> no HTML.

    Quando `new_width`/`new_height` forem fornecidos, também reescreve esses
    atributos para manter a imagem na largura desejada sem distorção.
    """
    replaced = False

    def _replace(match: re.Match) -> str:
        nonlocal replaced
        attrs = match.group(1)
        # src
        if _HEADER_IMG_SRC_RE.search(attrs):
            attrs = _HEADER_IMG_SRC_RE.sub(f'src="{new_src}"', attrs, count=1)
        else:
            attrs = f' src="{new_src}"' + attrs
        # width
        if new_width is not None:
            if _HEADER_IMG_WIDTH_RE.search(attrs):
                attrs = _HEADER_IMG_WIDTH_RE.sub(f'width="{new_width}"', attrs, count=1)
            else:
                attrs += f' width="{new_width}"'
        # height
        if new_height is not None:
            if _HEADER_IMG_HEIGHT_RE.search(attrs):
                attrs = _HEADER_IMG_HEIGHT_RE.sub(
                    f'height="{new_height}"', attrs, count=1
                )
            else:
                attrs += f' height="{new_height}"'
        replaced = True
        return f"<img{attrs}>"

    return _HEADER_IMG_TAG_RE.sub(_replace, html, count=1), replaced


def _safe_slug(value: str) -> str:
    base = strip_accents(value or "")
    return re.sub(r"[^A-Za-z0-9]+", "_", base).strip("_") or "x"


_PROMPT_TAIL_MARKERS_RE = re.compile(
    r"(REFER[EÊ]NCIA|VARI[AÁ]VEIS\s+DIN[AÂ]MICAS)\s*[:\(]",
    re.IGNORECASE,
)


def _extract_email_purpose(step_prompt: str) -> str:
    """Extrai a essência do email a partir do prompt da etapa.

    Remove tudo após marcadores de referência/variáveis ("REFERÊNCIA",
    "VARIÁVEIS DINÂMICAS") e mantém apenas o primeiro parágrafo (objetivo
    principal), com limite defensivo de tamanho.
    """
    text = (step_prompt or "").strip()
    if not text:
        return ""
    match = _PROMPT_TAIL_MARKERS_RE.search(text)
    if match:
        text = text[: match.start()].rstrip()
    first_paragraph = text.split("\n\n", 1)[0].strip()
    if len(first_paragraph) > 350:
        first_paragraph = first_paragraph[:350].rsplit(".", 1)[0].rstrip() + "."
    return first_paragraph


_HEADER_REFERENCE_COUNT = int(os.getenv("HEADER_REFERENCE_COUNT", "10"))
_HEADER_REFERENCE_MAX_DIM = 1024
_HEADER_REFERENCE_CACHE: dict[str, list[bytes]] = {}


def _build_header_image_prompt(ref_count: int, email_purpose: str) -> str:
    parts = [
        (
            f"As {ref_count} imagens anexadas são a ÚNICA referência criativa: elas representam "
            "exatamente o padrão de header de e-mail marketing institucional da FGV (Fundação "
            "Getulio Vargas). Sua tarefa é gerar um NOVO banner horizontal inspirado nelas, "
            "replicando fielmente: paleta de cores, tratamento de fundo, iluminação, "
            "composição, estilo de ilustração/render e linguagem gráfica. NÃO copie nenhuma "
            "referência individualmente — combine os elementos visuais delas em uma composição "
            "inédita."
        ),
        (
            "OBRIGATÓRIO incluir o LOGOTIPO INSTITUCIONAL FGV como aparece nas referências "
            "(mesmo posicionamento e proporção típicos). O logo deve ser nítido e legível."
        ),
        (
            "INCLUA também um BLOCO DE TEXTO CURTO no mesmo estilo tipográfico das referências "
            "(observe a tipografia em sans-serif condensada, alinhamento e cor das referências). "
            "Regras do texto: no MÁXIMO 2 a 3 linhas, no MÁXIMO 3 PALAVRAS POR LINHA, todas em "
            "CAIXA ALTA, sem hifenização. O texto deve ser conciso, motivacional e direto."
        ),
    ]
    purpose = (email_purpose or "").strip()
    if purpose:
        parts.append(
            "OBJETIVO do e-mail (base do conteúdo do texto): "
            f'"{purpose}". '
            "Crie uma chamada curta (frase ou 2–3 fragmentos) que sintetize ESSE objetivo. "
            "NÃO copie a frase literalmente — extraia a essência em poucas palavras impactantes, "
            "no espírito de chamadas como 'PÓS FGV, SIGA COM SUA ENTREVISTA E COM A SUA "
            "EVOLUÇÃO'."
        )
    else:
        parts.append(
            "Como nenhum objetivo específico foi informado, use uma chamada curta institucional "
            "genérica no estilo das referências."
        )
    parts.append(
        "PROIBIDO: URLs, e-mails, datas, números longos, parágrafos, marca d'água, hashtags, "
        "emojis, caracteres especiais ortograficamente incorretos, ou texto desbotado/ilegível. "
        "Garanta que cada letra do texto e do logotipo esteja perfeitamente formada e legível "
        "— sem letras tortas, embaralhadas ou fonéticas."
    )
    return " ".join(parts)


def _detect_header_category(phase_name: str, phase_key: str) -> str:
    haystack = strip_accents(f"{phase_name} {phase_key}").lower()
    if "pos" in haystack and "mba" not in haystack:
        return "pos"
    return "mba"


def _downscale_reference(raw: bytes, max_dim: int = _HEADER_REFERENCE_MAX_DIM) -> bytes:
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = img.size
    scale = min(1.0, max_dim / float(max(w, h)))
    if scale < 1.0:
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _load_reference_headers(category: str, count: int) -> list[bytes]:
    """Baixa e cacheia até `count` imagens de referência do catálogo da categoria."""
    cache_key = f"{category}:{count}"
    cached = _HEADER_REFERENCE_CACHE.get(cache_key)
    if cached:
        return cached

    catalog = _load_headers_catalog()
    items = catalog.get(category, [])
    if not items:
        raise RuntimeError(
            f"Catálogo de headers vazio para a categoria '{category}'. "
            "Confirme api/headers_catalog.json."
        )

    # Pega uma amostra distribuída ao longo da lista (não só as primeiras).
    if len(items) <= count:
        chosen = items
    else:
        step = len(items) / float(count)
        chosen = [items[int(i * step)] for i in range(count)]

    import requests  # local: evita custo de import quando o feature não é usada

    downloaded: list[bytes] = []
    errors: list[str] = []
    for item in chosen:
        url = item.get("url") if isinstance(item, dict) else None
        if not url:
            continue
        try:
            resp = requests.get(url, timeout=15)
            resp.raise_for_status()
            downloaded.append(_downscale_reference(resp.content))
        except Exception as exc:
            errors.append(f"{url}: {exc}")
            continue

    if not downloaded:
        raise RuntimeError(
            "Falha ao baixar qualquer header de referência. "
            + " | ".join(errors[:3])
        )

    _HEADER_REFERENCE_CACHE[cache_key] = downloaded
    return downloaded


def _decode_image_response_bytes(image_data: Any) -> bytes:
    b64 = getattr(image_data, "b64_json", None)
    if b64:
        return base64.b64decode(b64)
    url = getattr(image_data, "url", None)
    if url:
        import requests  # local import: only needed quando OpenAI retorna URL

        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        return resp.content
    raise RuntimeError("Resposta de imagem da OpenAI não contém b64_json nem url.")


def _read_png_dimensions(png_bytes: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(png_bytes)) as img:
        return img.size


def _generate_variant_header(
    client: OpenAI,
    phase_key: str,
    phase_name: str,
    step_key: str,
    variant_index: int,
    email_purpose: str = "",
    category: str | None = None,
) -> dict[str, Any]:
    """Gera o header da variante a partir das referências do catálogo da FGV.

    Usa client.images.edit com as imagens de api/headers_catalog.json como única
    fonte visual. O `email_purpose` é uma frase curta extraída do prompt da
    etapa (primeiro parágrafo, antes de REFERÊNCIA/VARIÁVEIS) e orienta o texto
    que o gpt-image-1 deve compor sobre o banner.

    Salva a imagem PNG no tamanho nativo (sem crop), sobrescrevendo arquivos
    anteriores da mesma combinação fase/step/variante.

    Retorna {filename, url, category, used_references, width, height}.
    """
    chosen_category = (category or _detect_header_category(phase_name, phase_key)).lower()
    if chosen_category not in HEADERS_CATEGORIES:
        chosen_category = "mba"

    references: list[bytes] = []
    try:
        references = _load_reference_headers(chosen_category, _HEADER_REFERENCE_COUNT)
    except Exception:
        references = []

    prompt = _build_header_image_prompt(
        ref_count=len(references) or 0,
        email_purpose=email_purpose,
    )

    if references:
        files = []
        for idx, data in enumerate(references):
            f = io.BytesIO(data)
            f.name = f"ref_{idx:02d}.png"
            files.append(f)
        response = client.images.edit(
            model=HEADER_IMAGE_MODEL,
            image=files,
            prompt=prompt,
            size=HEADER_IMAGE_SOURCE_SIZE,
            quality=HEADER_IMAGE_QUALITY,
            n=1,
        )
    else:
        response = client.images.generate(
            model=HEADER_IMAGE_MODEL,
            prompt=prompt,
            size=HEADER_IMAGE_SOURCE_SIZE,
            quality=HEADER_IMAGE_QUALITY,
            n=1,
        )

    png_bytes = _decode_image_response_bytes(response.data[0])
    width, height = _read_png_dimensions(png_bytes)

    filename = (
        f"{_safe_slug(phase_key)}_{_safe_slug(step_key)}_v{variant_index}.png"
    )
    out_path = GENERATED_HEADERS_DIR / filename
    out_path.write_bytes(png_bytes)
    return {
        "filename": filename,
        "url": f"{PUBLIC_BASE_URL}/api/generated_headers/{filename}",
        "category": chosen_category,
        "used_references": len(references),
        "width": width,
        "height": height,
    }


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="Régua IDE API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/api/generated_headers",
    StaticFiles(directory=GENERATED_HEADERS_DIR),
    name="generated_headers",
)


class ConfigResponse(BaseModel):
    has_api_key: bool
    default_model: str


class StepTemplateRequest(BaseModel):
    phase_key: str
    phase_name: str
    step_key: str
    step_prompt: str
    model: str = Field(default_factory=lambda: DEFAULT_MODEL)
    generate_subject: bool = True


class PayloadRequest(BaseModel):
    payload: dict[str, Any]
    model: str = Field(default_factory=lambda: DEFAULT_MODEL)


class CreativeVariantsRequest(BaseModel):
    phase_key: str
    phase_name: str
    step_key: str
    step_payload: dict[str, Any]
    user_direction: str = ""
    model: str = Field(default_factory=lambda: DEFAULT_MODEL)
    score_categories: list[dict[str, Any]] = []
    score_justifications: list[dict[str, Any]] = []


class SmsAnalyzeRequest(BaseModel):
    text: str


class SmsPreviewRequest(BaseModel):
    text: str


class FilenameRequest(BaseModel):
    phase_key: str
    phase_name: str
    step_key: str
    uploaded_html_filename: str = ""


class SavePayloadsRequest(BaseModel):
    result: dict[str, Any]


class SfmcUploadRequest(BaseModel):
    asset_name: str
    html_content: str
    folder_id: int | None = None
    subject_line: str | None = None
    description: str | None = None


# Cache do serviço SFMC — evita reconectar a cada request.
# Erros de configuração (ex.: variáveis ausentes no .env) são memorizados para
# não tentar reinstanciar repetidamente.
_sfmc_service_instance: Any = None
_sfmc_service_error: str | None = None


def get_sfmc_service() -> Any:
    global _sfmc_service_instance, _sfmc_service_error
    if _sfmc_service_instance is not None:
        return _sfmc_service_instance
    if _sfmc_service_error is not None:
        raise HTTPException(status_code=500, detail=_sfmc_service_error)
    try:
        from api.sfmc_service import SalesforceMarketingCloudService

        _sfmc_service_instance = SalesforceMarketingCloudService()
    except ValueError as exc:
        _sfmc_service_error = str(exc)
        raise HTTPException(status_code=500, detail=str(exc))
    except Exception as exc:  # pragma: no cover - guardrail
        _sfmc_service_error = str(exc)
        raise HTTPException(status_code=500, detail=str(exc))
    return _sfmc_service_instance


@app.get("/api/config", response_model=ConfigResponse)
def get_config() -> ConfigResponse:
    return ConfigResponse(
        has_api_key=bool(os.getenv("OPENAI_API_KEY", "").strip()),
        default_model=DEFAULT_MODEL,
    )


@app.get("/api/phases")
def get_phases() -> dict[str, Any]:
    """Returns the persisted result from `fases_geradas.md` if any."""
    result = load_result_from_markdown(GENERATED_PHASES_MD_PATH)
    if result is None:
        return {"result": None, "phases": {}, "ordered_phase_keys": []}
    phases = get_phases_from_result(result)
    ordered = sorted(phases.keys(), key=phase_sort_key)
    return {"result": result, "phases": phases, "ordered_phase_keys": ordered}


@app.post("/api/phases/generate")
async def generate_phases(
    file: UploadFile = File(...),
    model: str = Form(default=DEFAULT_MODEL),
) -> dict[str, Any]:
    api_key = require_api_key()
    file_bytes = await file.read()
    document_text = extract_docx_text(file_bytes)
    if not document_text.strip():
        raise HTTPException(status_code=400, detail="Não foi possível extrair texto do .docx.")
    try:
        instructions = load_orchestrator_prompt()
        result = generate_prompt_json(
            document_text=document_text,
            instructions=instructions,
            api_key=api_key,
            model=model,
        )
        save_result_as_markdown(result, GENERATED_PHASES_MD_PATH)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar JSON: {exc}") from exc

    phases = get_phases_from_result(result)
    ordered = sorted(phases.keys(), key=phase_sort_key)
    return {"result": result, "phases": phases, "ordered_phase_keys": ordered}


@app.post("/api/steps/template")
def step_generate_template(body: StepTemplateRequest) -> dict[str, Any]:
    client = get_client()
    try:
        html_payload = generate_template_for_step(
            client=client,
            phase_key=body.phase_key,
            phase_name=body.phase_name,
            step_key=body.step_key,
            step_prompt=body.step_prompt,
            model=body.model,
            generate_subject=body.generate_subject,
        )
        return html_payload
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar template HTML: {exc}") from exc


@app.post("/api/steps/score")
def step_regen_score(body: PayloadRequest) -> dict[str, Any]:
    client = get_client()
    try:
        return regenerate_template_score_for_payload(
            client=client,
            payload=body.payload,
            model=body.model,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao recalcular score: {exc}") from exc


@app.post("/api/steps/sms")
def step_regen_sms(body: PayloadRequest) -> dict[str, Any]:
    client = get_client()
    try:
        return regenerate_sms_for_payload(
            client=client,
            payload=body.payload,
            model=body.model,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao reprocessar SMS: {exc}") from exc


@app.post("/api/steps/creative-variants")
def step_creative_variants(body: CreativeVariantsRequest) -> dict[str, Any]:
    client = get_client()
    try:
        variants = generate_creative_variants_for_step(
            client=client,
            phase_key=body.phase_key,
            phase_name=body.phase_name,
            step_key=body.step_key,
            step_payload=body.step_payload,
            user_direction=body.user_direction,
            model=body.model,
            score_categories=body.score_categories,
            score_justifications=body.score_justifications,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Erro ao gerar variações criativas: {exc}"
        ) from exc

    email_purpose = _extract_email_purpose(
        (body.step_payload or {}).get("prompt", "")
    )
    for variant in variants:
        try:
            header = _generate_variant_header(
                client=client,
                phase_key=body.phase_key,
                phase_name=body.phase_name,
                step_key=body.step_key,
                variant_index=variant.get("variant_index", 0),
                email_purpose=email_purpose,
            )
        except Exception as exc:
            # Imagem falhou? Mantemos a variante sem header novo (não bloqueia).
            variant["header_url"] = None
            variant["header_error"] = str(exc)
            continue

        variant["header_url"] = header["url"]
        variant["header_filename"] = header["filename"]
        variant["header_category"] = header.get("category")
        variant["header_used_references"] = header.get("used_references")
        variant["header_width"] = header.get("width")
        variant["header_height"] = header.get("height")

        # No HTML, mantém width=600 (pedido do usuário) e ajusta height
        # proporcionalmente ao tamanho real da imagem para não distorcer.
        display_width = HEADER_HTML_DISPLAY_WIDTH
        img_w = header.get("width") or HEADER_HTML_DISPLAY_WIDTH
        img_h = header.get("height") or 0
        display_height = (
            int(round(display_width * img_h / img_w)) if img_w and img_h else None
        )
        swapped_html, _ = _swap_header_in_html(
            variant.get("html", ""),
            header["url"],
            new_width=display_width,
            new_height=display_height,
        )
        variant["html"] = swapped_html

    return {"variants": variants}


@app.post("/api/sms/analyze")
def sms_analyze(body: SmsAnalyzeRequest) -> dict[str, Any]:
    return analyze_sms_message_text(body.text)


@app.post("/api/sms/preview-html")
def sms_preview_html(body: SmsPreviewRequest) -> dict[str, str]:
    return {"html": build_sms_preview_html(body.text)}


@app.post("/api/utils/filenames")
def utils_filenames(body: FilenameRequest) -> dict[str, str]:
    conteudo_token = format_content_token(body.phase_name, body.step_key)
    fase_token = format_phase_token(body.phase_key)
    default_email_filename = (
        f"IDESP_ESPECIALIZAÇÃO_2026_{conteudo_token}_{fase_token}_V0_REGULAR.html"
    )
    default_sms_filename = f"SMS_{conteudo_token}_{fase_token}.html"

    uploaded_name = normalize_uploaded_html_filename(body.uploaded_html_filename)
    if not uploaded_name:
        return {
            "email_filename": default_email_filename,
            "sms_filename": default_sms_filename,
            "creative_filename_prefix": (
                f"IDESP_ESPECIALIZAÇÃO_2026_{conteudo_token}_{fase_token}_CRIATIVO_V"
            ),
        }

    uploaded_path = Path(uploaded_name)
    sms_stem = uploaded_path.stem
    if not re.search(r"(?i)(?:^|[_-])sms$", sms_stem):
        sms_stem = f"{sms_stem}_SMS"
    sms_filename = f"{sms_stem}{uploaded_path.suffix or '.html'}"
    return {
        "email_filename": uploaded_name,
        "sms_filename": sms_filename,
        "creative_filename_prefix": (
            f"IDESP_ESPECIALIZAÇÃO_2026_{conteudo_token}_{fase_token}_CRIATIVO_V"
        ),
    }


@app.post("/api/utils/extract-subject")
def utils_extract_subject(body: dict[str, str]) -> dict[str, str]:
    html = body.get("html", "")
    return {"subject": extract_subject_meta_content(html)}


class FixHtmlRequest(BaseModel):
    html: str
    model: str = Field(default_factory=lambda: DEFAULT_MODEL)


HTML_FIXER_SYSTEM_PROMPT = """Você é um especialista em emails marketing HTML compatíveis com SFMC / Outlook / Gmail.

Sua tarefa é AUDITAR e CORRIGIR o HTML enviado, sem mudar o conteúdo textual ou o significado da mensagem. Foque em problemas comuns que causam renderização inconsistente em clientes de email.

REGRAS OBRIGATÓRIAS — não negociáveis:

1. PRESERVE 100% do texto visível ao usuário. Não reescreva, parafraseie, traduza ou remova frases.

2. PRESERVE TODAS as variáveis Salesforce no formato exato:
   %%Nome%% | %%NomeCurso%% | %%DataEntrevistaTexto%% | %%HoraEntrevista%% | %%LocalEntrevista%%
   %%InicioTurmaTexto%% | %%DataFimOfertaTexto%% | %%HashEntrevista%% | %%LinkProcesso%% | %%UrlPrograma%% | %%LinkSMS%% | %%Programa%%
   - Nunca remova ou renomeie estas variáveis. Nunca cole texto dentro delas.

3. PRESERVE TODA a estrutura: <html>, <head>, <body>, tabelas de layout (<table>, <tr>, <td>), imagens (<img>), links (<a>), botões CTA, rodapés.

4. CORRIJA os seguintes problemas:
   a) Tags malformadas, não fechadas ou aninhadas incorretamente (ex.: <p><div>...</p></div>).
   b) Tags <p> sem inline-styles ou com styles divergentes do resto do corpo — normalize para usar a MESMA font-family, font-size, color e line-height dos demais parágrafos do template.
   c) <span> e <font> redundantes adicionados por editores WYSIWYG (ex.: <span style="">, <span> aninhados sem efeito visual). Remova-os preservando o conteúdo.
   d) Atributos style com declarações duplicadas ou conflitantes — mantenha a última válida.
   e) Quebras de linha (<br>) excessivas (mais de 2 consecutivas) — reduza para no máximo 2.
   f) Espaços em branco entre tags adjacentes que causem espaçamento visual incoerente.

5. FONT CONSISTENCY: identifique a font-family dominante usada no corpo do email (geralmente Arial, Helvetica, sans-serif, ou similar). Aplique a MESMA font-family em todos os <p>, <span>, <div>, <td> que contenham texto. Não introduza Times New Roman, serif, ou qualquer fonte diferente do padrão do template.

6. NÃO ALTERE:
   - Cores definidas no template (paleta institucional FGV: #002D4B, #003a78, #dbe1e4, #5b5b5f, #FFFFFF, etc.).
   - Larguras de tabela, paddings, margins existentes — exceto se forem claramente inválidos (ex.: width="abc").
   - URLs em href de <a>.
   - URLs em src de <img>.
   - O texto do botão CTA.

7. NÃO INSIRA emojis, comentários HTML (<!-- ... -->), ou tags novas (script, style, link externo, meta novo).

8. Retorne SOMENTE o HTML corrigido, sem nenhum texto explicativo antes ou depois, sem markdown, sem ```html.
"""


@app.post("/api/utils/fix-html")
def utils_fix_html(body: FixHtmlRequest) -> dict[str, str]:
    """Corrige tags malformadas e normaliza estilos de fonte em todo o HTML."""
    html = (body.html or "").strip()
    if not html:
        return {"html": ""}

    client = get_client()
    try:
        response = client.chat.completions.create(
            model=body.model,
            messages=[
                {"role": "system", "content": HTML_FIXER_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Audite e corrija o HTML abaixo seguindo todas as regras. "
                        "Retorne somente o HTML corrigido, sem comentários.\n\n"
                        "HTML ORIGINAL:\n"
                        f"{html}"
                    ),
                },
            ],
            temperature=0.0,
        )
        fixed = (response.choices[0].message.content or "").strip()

        # Remove cercas de código se o modelo escapar (defensivo)
        if fixed.startswith("```"):
            fixed = re.sub(r"^```[a-zA-Z]*\s*", "", fixed)
            fixed = re.sub(r"\s*```\s*$", "", fixed)

        if not fixed:
            raise HTTPException(status_code=500, detail="Modelo retornou conteúdo vazio.")

        return {"html": fixed}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao corrigir HTML: {exc}") from exc


@app.post("/api/payloads/save")
def save_payloads(body: SavePayloadsRequest) -> dict[str, bool]:
    save_result_as_markdown(body.result, GENERATED_PHASES_MD_PATH)
    return {"ok": True}


# Manifesto temporário: o servidor da FGV não expõe directory listing
# (retorna 403). Quando o acesso à pasta for liberado, este endpoint pode
# voltar a fazer scrape do diretório remoto.
HEADERS_CATALOG_PATH = Path(__file__).resolve().parent / "headers_catalog.json"
HEADERS_CATEGORIES = {"mba", "pos"}


def _load_headers_catalog() -> dict[str, list[dict[str, str]]]:
    try:
        raw = json.loads(HEADERS_CATALOG_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Manifesto de headers não encontrado em {HEADERS_CATALOG_PATH}",
        ) from exc
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Manifesto de headers inválido: {exc}",
        ) from exc

    catalog: dict[str, list[dict[str, str]]] = {}
    for category in HEADERS_CATEGORIES:
        urls = raw.get(category) or []
        items: list[dict[str, str]] = []
        seen: set[str] = set()
        for url in urls:
            if not isinstance(url, str) or not url.strip():
                continue
            clean = url.strip()
            name = clean.rsplit("/", 1)[-1]
            if name in seen:
                continue
            seen.add(name)
            items.append({"name": name, "url": clean})
        items.sort(key=lambda item: item["name"].lower())
        catalog[category] = items
    return catalog


@app.get("/api/headers")
def list_headers(
    category: str = Query(..., description="mba ou pos"),
) -> dict[str, Any]:
    cat = category.lower().strip()
    if cat not in HEADERS_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Categoria inválida. Use uma de: {sorted(HEADERS_CATEGORIES)}",
        )
    catalog = _load_headers_catalog()
    return {"category": cat, "items": catalog.get(cat, [])}


@app.get("/api/sfmc/folders")
def list_sfmc_folders(
    parent_id: int | None = Query(
        None,
        description="ID da pasta pai. Se ausente, lista filhos da raiz do Content Builder.",
    ),
) -> dict[str, Any]:
    svc = get_sfmc_service()
    result = svc.list_folders(parent_id=parent_id)
    if not result.get("success"):
        raise HTTPException(
            status_code=502,
            detail=result.get("error") or "Erro ao listar pastas do SFMC",
        )
    return {
        "parent_id": result.get("parent_id"),
        "folders": result.get("folders", []),
    }


@app.post("/api/sfmc/upload")
def upload_to_sfmc(req: SfmcUploadRequest) -> dict[str, Any]:
    svc = get_sfmc_service()
    asset_name = (req.asset_name or "").strip()
    if not asset_name:
        raise HTTPException(status_code=400, detail="Nome do asset não pode ser vazio.")
    if not (req.html_content or "").strip():
        raise HTTPException(status_code=400, detail="Conteúdo HTML não pode ser vazio.")
    result = svc.upload_html(
        nome=asset_name,
        html_content=req.html_content,
        folder_id=req.folder_id,
        subject_line=req.subject_line or None,
        description=req.description or None,
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=502,
            detail=result.get("error") or "Erro ao enviar HTML para o SFMC",
        )
    return {
        "asset_id": result.get("asset_id"),
        "asset_name": result.get("asset_name"),
        "customer_key": result.get("customer_key"),
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
