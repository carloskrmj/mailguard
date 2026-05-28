import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

try:
    from html_utils import processar_html_completo
except ModuleNotFoundError:
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[2]))
    from html_utils import processar_html_completo

from app_core.template_scoring import evaluate_template_score

# ---------------------------------------------------------------------------
# Variações Criativas — constantes
# ---------------------------------------------------------------------------

_CREATIVE_SYSTEM_PROMPT = """Você é um designer de email marketing especializado em comunicação institucional premium para a FGV (Fundação Getulio Vargas).

Crie o CORPO HTML interno de um email marketing. Você tem liberdade criativa para estruturar o layout: blocos com fundo colorido, listas estilizadas, separadores visuais, destaques tipográficos, tabelas de benefícios, etc.

REGRAS OBRIGATÓRIAS (orquestrador.md — não negociáveis):

1. VARIÁVEIS SALESFORCE — use SOMENTE estas, no formato exato:
   %%Nome%% | %%NomeCurso%% | %%DataEntrevistaTexto%% | %%HoraEntrevista%% | %%LocalEntrevista%%
   %%InicioTurmaTexto%% | %%DataFimOfertaTexto%% | %%HashEntrevista%% | %%LinkProcesso%% | %%UrlPrograma%%
   - Não invente novas variáveis.
   - Nunca cole variável em palavra: CORRETO "em %%NomeCurso%% na FGV" / ERRADO "em%%NomeCurso%%na".
   - %%Nome%% NÃO pode aparecer no corpo — a saudação "Olá %%Nome%%." já está no template antes do seu output.
     Se o corpo incluir um título ou cabeçalho visual (h2, strong, etc.), ele NÃO deve conter %%Nome%%.
   - Não repita a mesma variável mais de 1 vez.

2. TOM — consultivo, sem imperativo:
   PROIBIDO: "Agende agora", "Matricule-se já", "Clique aqui", "Finalize hoje".
   PREFERIR: "Quando quiser, podemos avançar", "Estamos prontos para te apoiar".

3. LINKS — não inclua links no corpo de texto. O botão CTA é injetado separadamente pelo sistema.

4. SEM EMOJIS. SEM formalismo jurídico. SEM linguagem burocrática.

5. Não comece com "Olá" — a saudação já existe no template pai, antes do seu output.

6. HTML INLINE STYLE apenas (compatível com Outlook e Gmail).

7. WIDTH máxima: 500px (há padding lateral de 50px em cada lado no template pai).

8. NÃO inclua <html>, <head>, <body> — apenas o CORPO INTERNO.

9. ALINHAMENTO — todo texto deve ser alinhado à esquerda.
   PROIBIDO: text-align: center em qualquer elemento de texto (parágrafos, títulos, listas).
   O botão CTA é o único elemento centralizado e é gerado fora do seu output.

10. PALETA DE CORES — use exclusivamente as cores institucionais presentes no template:
    - #002D4B — azul primário FGV (títulos, destaques, textos de ênfase)
    - #002D4D — azul escuro (bordas, separadores, fundos de destaque escuro)
    - #003a78 — azul secundário (subtítulos, textos de apoio)
    - #dbe1e4 — cinza-azulado claro (fundos de bloco de destaque, caixas de informação)
    - #5b5b5f — cinza médio (corpo de texto corrido)
    - #444444 — cinza escuro (textos secundários, legendas)
    - #FFFFFF — branco (fundos de seção, texto sobre fundo escuro)
    PROIBIDO: usar qualquer cor fora desta lista (ex.: laranja, verde, vermelho, amarelo, tons de azul não listados).

11. TEXTO DO BOTÃO CTA — na PRIMEIRA linha da sua resposta, escreva o texto do botão no formato:
    TEXTO DO BOTÃO: SUA FRASE AQUI
    Em seguida coloque "---" como separador e depois o HTML do corpo.
    Regras do texto do botão:
    - Máximo 5 palavras, em CAIXA ALTA.
    - Deve ser inspirado no conteúdo e no objetivo da etapa — nunca use texto genérico como "REAGENDE" ou "AGENDAR".
    - Exemplos de bom texto: "ESCOLHA SEU NOVO HORÁRIO", "VER PRÓXIMAS VAGAS", "DAR O PRÓXIMO PASSO", "CONTINUAR MINHA JORNADA".
    - Exemplos proibidos: "REAGENDE", "AGENDE", "CLIQUE AQUI", "SAIBA MAIS", "MATRICULE-SE"."""

_VARIANT_APPROACHES: list[tuple[str, str]] = [
    (
        "Visual",
        (
            "Abordagem VISUAL: use ao menos um bloco com fundo colorido da paleta institucional "
            "(sugestão: #dbe1e4 para bloco claro ou #002D4B com texto #FFFFFF para bloco escuro de destaque), "
            "destaque numérico ou tipográfico, e um separador visual entre seções. "
            "O layout deve chamar atenção visualmente antes mesmo de ler o texto."
        ),
    ),
    (
        "Lista",
        (
            "Abordagem LISTA DE BENEFÍCIOS: organize as informações centrais em uma lista estilizada "
            "ou tabela de vantagens com 3 a 4 itens objetivos. "
            "Use ícones tipográficos simples (→, •, ▸) se necessário. "
            "Cada item deve ter uma linha de texto curta e direta."
        ),
    ),
    (
        "Narrativa",
        (
            "Abordagem NARRATIVA: texto fluido e envolvente em 2 a 3 parágrafos. "
            "Sem estrutura de lista. Use hierarquia tipográfica clara: "
            "um título interno de destaque, um parágrafo de contexto e um fechamento acolhedor. "
            "O foco é na relação com o candidato, não na estrutura visual."
        ),
    ),
]


CAMPO_NOME = "%%Nome%%"
CAMPO_NOME_CURSO = "%%NomeCurso%%"
EMAIL_CONTATO = "cursopresencialsp@fgv.br"
HEADER_URL = "https://www18.fgv.br/mailing/_EXT/2026/Header/POS_IDE.png"
FOOTER_URL = (
    "https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/10268_mestrado/"
    "DPE/inscricao/images/footer.png"
)
WHATSAPP_IMAGE_URL = (
    "https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png"
)
SMS_TOTAL_LIMIT = 160
SMS_PREFIX = "FGV: "
SMS_OPTOUT = "(p/ sair envie ENCERRAR)"
SMS_LINK_TAG = "%%LinkSMS%%"
SMS_LINK_LEN_FOR_COUNT = 21
ALLOWED_DYNAMIC_FIELDS = [
    CAMPO_NOME,
    CAMPO_NOME_CURSO,
    "%%DataEntrevistaTexto%%",
    "%%HoraEntrevista%%",
    "%%LocalEntrevista%%",
    "%%InicioTurmaTexto%%",
    "%%DataFimOfertaTexto%%",
    "%%HashEntrevista%%",
    "%%LinkProcesso%%",
    "%%UrlPrograma%%",
]
ALLOWED_SMS_VARIABLES = {SMS_LINK_TAG, *ALLOWED_DYNAMIC_FIELDS}


@dataclass(frozen=True)
class TemplateProfile:
    cta_text: str
    cta_url_field: str
    whatsapp_url: str


PROFILES_BY_PHASE_KEY = {
    "fase4.1": TemplateProfile(
        cta_text="AGENDAMENTO",
        cta_url_field="%%URLAgenda%%",
        whatsapp_url="https://api.whatsapp.com/send/?phone=551137993455&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+agendamento+da+entrevista+do+MBA+da+FGV.&type=phone_number&app_absent=0",
    ),
    "fase4.2": TemplateProfile(
        cta_text="REAGENDE",
        cta_url_field="%%URLReagenda%%",
        whatsapp_url="https://api.whatsapp.com/send/?phone=551137993455&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+reagendamento+da+entrevista+do+MBA+da+FGV.&type=phone_number&app_absent=0",
    ),
    "fase4.3": TemplateProfile(
        cta_text="MATRICULE-SE",
        cta_url_field="%%URLMatricula%%",
        whatsapp_url="https://api.whatsapp.com/send/?phone=551137993455&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+a+matr%C3%ADcula+do+MBA+da+FGV.&type=phone_number&app_absent=0",
    ),
    "fase4.4": TemplateProfile(
        cta_text="FINALIZAR",
        cta_url_field="%%URLDocumentacao%%",
        whatsapp_url="https://api.whatsapp.com/send/?phone=551137993455&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+documentos+do+MBA+da+FGV.&type=phone_number&app_absent=0",
    ),
    "fase4.5": TemplateProfile(
        cta_text="PAGAMENTOS",
        cta_url_field="%%URLPagamento%%",
        whatsapp_url="https://api.whatsapp.com/send/?phone=551137993455&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+pagamentos+do+MBA+da+FGV.&type=phone_number&app_absent=0",
    ),
    "fase4.6": TemplateProfile(
        cta_text="PENDÊNCIAS",
        cta_url_field="%%URLPendencia%%",
        whatsapp_url="https://api.whatsapp.com/send/?phone=551137993455&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+as+pend%C3%AAncias+para+o+MBA+da+FGV.&type=phone_number&app_absent=0",
    ),
}

# Regras específicas por fase/etapa para sobrescrever o CTA padrão do profile.
# mode:
# - "primary": usa botão principal da fase (com possibilidade de sobrescrever texto/url)
# - "contact": usa botão de contato (WhatsApp)
# - "none": não renderiza botão
PHASE_STEP_CTA_OVERRIDES = {
    "fase4.1": {
        "confirmacao": {"mode": "none"},
    },
    "fase4.3": {
        "reprovado": {"mode": "primary", "text": "SAIBA MAIS"},
    },
}


def _normalize_text(text: str) -> str:
    text = text.replace("```html", "").replace("```", "").strip()
    text = text.replace(" – ", ". ").replace(" — ", ". ")
    # Evita blocos com quebras excessivas vindas da LLM.
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"\n{2,}", "\n", text)
    text = re.sub(r"[ \t]*\n[ \t]*", " ", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def _replace_dynamic_fields(text: str) -> str:
    # Normaliza somente padrões conhecidos para evitar duplicação de %%...%%.
    replacements = [
        (r"%%\s*Nome\s*%%", CAMPO_NOME),
        (r"%%\s*Programa\s*%%\s*em\s*%%\s*Curso\s*%%", CAMPO_NOME_CURSO),
        (r"%%\s*Programa\s*%%", CAMPO_NOME_CURSO),
        (r"%%\s*Curso\s*%%", CAMPO_NOME_CURSO),
        (r"\{\{\s*CAMPO_NOME\s*}_CURSO\s*}", CAMPO_NOME_CURSO),
        (r"\{\{\s*CAMPO_NOME_CURSO\s*}}", CAMPO_NOME_CURSO),
        (r"\{\{\s*CAMPO_NOME\s*}}", CAMPO_NOME),
        (r"\{\s*CAMPO_NOME_CURSO\s*\}", CAMPO_NOME_CURSO),
        (r"\{\s*CAMPO_NOME\s*\}", CAMPO_NOME),
        (r"%%\s*CAMPO_NOME\s*%%", CAMPO_NOME),
        (r"%%\s*CAMPO_NOME_CURSO\s*%%", CAMPO_NOME_CURSO),
        (r"%%\s*CAMPO_NOME\s*%%\s*_CURSO\s*%%", CAMPO_NOME_CURSO),
        (r"%%\s*NomeCurso\s*%%", CAMPO_NOME_CURSO),
        (r"%%\s*Nome\s*%%", CAMPO_NOME),
    ]
    for pattern, target in replacements:
        text = re.sub(pattern, target, text, flags=re.IGNORECASE)

    # Corrige artefatos como %%%%CAMPO_NOME%%%% -> %%Nome%%
    text = re.sub(r"%{3,}\s*CAMPO_NOME\s*%{3,}", CAMPO_NOME, text, flags=re.IGNORECASE)
    text = re.sub(
        r"%{3,}\s*CAMPO_NOME_CURSO\s*%{3,}",
        CAMPO_NOME_CURSO,
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"%{3,}\s*Nome\s*%{3,}", CAMPO_NOME, text, flags=re.IGNORECASE)
    text = re.sub(r"%{3,}\s*NomeCurso\s*%{3,}", CAMPO_NOME_CURSO, text, flags=re.IGNORECASE)
    text = re.sub(r"%{4,}", "%%", text)

    # Substitui tokens nus apenas quando são palavras isoladas, sem tocar em %%...%% já corretos.
    text = re.sub(r"(?<![%\w])CAMPO_NOME_CURSO(?![%\w])", CAMPO_NOME_CURSO, text)
    text = re.sub(r"(?<![%\w])CAMPO_NOME(?![%\w])", CAMPO_NOME, text)
    return text.strip()


def _bold_dynamic_fields(text: str) -> str:
    for field in (CAMPO_NOME_CURSO, CAMPO_NOME):
        # Se já estiver em negrito, não altera.
        text = re.sub(
            rf"(?i)<\s*b\s*>\s*{re.escape(field)}\s*<\s*/\s*b\s*>",
            f"<b>{field}</b>",
            text,
        )
        # Aplica negrito sem capturar/remover espaços adjacentes.
        text = re.sub(
            rf"(?i)(?<!>){re.escape(field)}(?!<)",
            f"<b>{field}</b>",
            text,
        )
    return text


def _enforce_spacing_around_dynamic_fields(text: str) -> str:
    if not text:
        return text

    # Garante 1 espaço quando variável (ou variável em <b>) encosta em letra/número.
    boundary_chars = r"A-Za-zÀ-ÖØ-öø-ÿ0-9"
    targets = [
        CAMPO_NOME,
        CAMPO_NOME_CURSO,
        f"<b>{CAMPO_NOME}</b>",
        f"<b>{CAMPO_NOME_CURSO}</b>",
        "%%Nome%%",
        "%%NomeCurso%%",
        "<b>%%Nome%%</b>",
        "<b>%%NomeCurso%%</b>",
    ]
    for token in targets:
        escaped = re.escape(token)
        text = re.sub(rf"([{boundary_chars}])({escaped})", r"\1 \2", text)
        text = re.sub(rf"({escaped})([{boundary_chars}])", r"\1 \2", text)

    # Normaliza espaços múltiplos, preservando quebras com <br>.
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    return text.strip()


def _remove_unwanted_links_from_content(text: str) -> str:
    # Remove âncoras HTML mantendo apenas o texto.
    text = re.sub(r"(?is)<a\b[^>]*>(.*?)</a>", r"\1", text)
    # Remove links markdown.
    text = re.sub(r"\[([^\]]+)\]\((https?://[^\)]+)\)", r"\1", text)
    # Remove URLs em texto puro.
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text


def _mandatory_sections() -> str:
    return """

INSTRUÇÕES DE ESCRITA:
- Siga estritamente as instruções da etapa recebidas no prompt.
- Não invente contexto, persona, tom, estrutura ou regras que não estejam no prompt da etapa.
- Fale diretamente com o candidato usando "você" e linguagem simples.
- Mantenha o texto curto e escaneável.
- Escreva de forma objetiva, com 2 a 3 frases curtas por parágrafo.
- Não incluir links no corpo do texto (o CTA é tratado separadamente no template).
- A última frase deve ser apenas de encerramento institucional, com tom cordial e informativo.
- Não adicione nenhuma frase extra após o encerramento.

PROIBIDOS:
- Tom de bronca ou culpa.
- Expressões agressivas ou negativas.
- Formalismo excessivo.
- Emojis.
- Linguagem jurídica ou burocrática.
- É proibido terminar com comandos como: "Reagendar entrevista agora", "Clique aqui", "Inscreva-se", "Agende", "Compre agora".
- Não repetir no corpo o mesmo comando/intenção do texto do botão CTA.

REGRAS OBRIGATÓRIAS DE VARIÁVEIS DINÂMICAS (CRÍTICO):
- Use variáveis de forma contextual, somente quando fizer sentido para a etapa.
- Se usar variável, utilize exatamente uma das formas permitidas:
  - %%Nome%%
  - %%NomeCurso%%
  - %%DataEntrevistaTexto%%
  - %%HoraEntrevista%%
  - %%LocalEntrevista%%
  - %%InicioTurmaTexto%%
  - %%DataFimOfertaTexto%%
  - %%HashEntrevista%%
  - %%LinkProcesso%%
  - %%UrlPrograma%%
- Não invente novas variáveis.
- Evite repetição de variáveis no corpo.
- No corpo do email, %%Nome%% deve aparecer no máximo 1 vez (preferencialmente 0, pois a saudação já usa %%Nome%%).
- Evite repetir na primeira frase do corpo a mesma formulação do título.
- As variáveis NUNCA podem ficar coladas em palavras.
- Se houver texto antes e depois da variável, deve existir 1 espaço antes e 1 espaço depois.
- Formato correto: "Especialização em %%NomeCurso%% na FGV".
- Formato proibido: "Especialização em%%NomeCurso%%na FGV".
- Também é proibido: "em%%NomeCurso%%", "%%NomeCurso%%na".

AUTO-VALIDAÇÃO ANTES DE RESPONDER:
1. Revise todo o texto.
2. Corrija qualquer ocorrência de variável colada.
3. Valide se o texto respeita as instruções da etapa sem adicionar regras externas.
4. Só finalize quando NÃO existir padrão de variável colada (letra+%% ou %%+letra).
5. Não use quebras extras: somente <br><br> entre os dois parágrafos.

""".strip()


def _remove_nome_from_title(title: str) -> str:
    if not title:
        return title
    cleaned = title
    cleaned = re.sub(rf"\s*{re.escape(CAMPO_NOME)}\s*", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,.;:!?-")
    return cleaned or "Sua jornada na FGV continua"


def _plain_text_for_compare(text: str) -> str:
    text = re.sub(r"(?is)<[^>]+>", " ", text or "")
    text = re.sub(r"%%[^%]+%%", " ", text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^A-Za-z0-9 ]+", " ", text).lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _remove_first_sentence_if_echo(content: str, title: str) -> str:
    if not content:
        return content
    first_part, sep, rest = content.partition("<br><br>")
    first_part = first_part.strip()
    if not first_part:
        return content

    sentence_match = re.match(r"(.+?[.!?])(\s+|$)", first_part)
    first_sentence = sentence_match.group(1).strip() if sentence_match else first_part

    title_cmp = _plain_text_for_compare(title)
    sentence_cmp = _plain_text_for_compare(first_sentence)
    if not title_cmp or not sentence_cmp:
        return content

    similarity = SequenceMatcher(a=title_cmp, b=sentence_cmp).ratio()
    if similarity < 0.78 and sentence_cmp not in title_cmp and title_cmp not in sentence_cmp:
        return content

    updated_first = first_part[len(first_sentence) :].lstrip(" ,.:;!-")
    if sep:
        updated = updated_first
        if rest:
            updated = f"{updated_first}<br><br>{rest}" if updated_first else rest
        return updated.strip()
    return updated_first.strip() or content


def _limit_dynamic_variable_repetition_in_content(content: str) -> str:
    if not content:
        return content
    limits = {var: 1 for var in ALLOWED_DYNAMIC_FIELDS}
    limits[CAMPO_NOME] = 0

    cleaned = content
    for variable, allowed_count in limits.items():
        count = 0

        def _replace(match: re.Match) -> str:
            nonlocal count
            count += 1
            return match.group(0) if count <= allowed_count else ""

        cleaned = re.sub(re.escape(variable), _replace, cleaned)

    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([,;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"\s*<br>\s*", "<br>", cleaned)
    cleaned = re.sub(r"(<br>){3,}", "<br><br>", cleaned)
    cleaned = cleaned.strip(" ,;:!?")
    return cleaned.strip()


def _ensure_paragraphs(text: str) -> str:
    if not text:
        return text
    if "<br><br>" in text or "<br/><br/>" in text:
        return (
            text.replace("<br/><br/>", "<br><br>")
            .replace("<br /><br />", "<br><br>")
            .replace("<br><br><br>", "<br><br>")
        )
    if "<br>" in text or "<br/>" in text:
        text = text.replace("<br/>", "<br>")
        text = text.replace("<br><br>", "|||BREAK|||")
        text = text.replace("<br>", "<br><br>")
        return text.replace("|||BREAK|||", "<br><br>")

    sentences = text.replace(". ", ".|").split("|")
    if len(sentences) < 3:
        return text
    size = len(sentences) // 2
    p1 = " ".join(sentences[:size]).strip()
    p2 = " ".join(sentences[size:]).strip()
    return f"{p1}<br><br>{p2}".strip("<br><br>")


def _normalize_paragraph_breaks(text: str) -> str:
    if not text:
        return text
    normalized = text.replace("<br/>", "<br>").replace("<br />", "<br>")
    normalized = re.sub(r"\s*<br>\s*", "<br>", normalized)
    normalized = re.sub(r"(<br>){3,}", "<br><br>", normalized)
    normalized = re.sub(r"^(<br>)+", "", normalized)
    normalized = re.sub(r"(<br>)+$", "", normalized)
    return normalized.strip()


def _split_sentences(text: str) -> list[str]:
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p and p.strip()]


def _shorten_paragraph(paragraph: str, max_sentences: int = 3, max_chars: int = 340) -> str:
    sentences = _split_sentences(paragraph)
    if not sentences:
        return paragraph.strip()
    if len(sentences) > max_sentences:
        sentences = sentences[:max_sentences]
    while len(" ".join(sentences)) > max_chars and len(sentences) > 2:
        sentences = sentences[:-1]
    return " ".join(sentences).strip()


def _calibrate_content_length(content: str) -> str:
    if not content:
        return content
    parts = content.split("<br><br>")
    if len(parts) < 2:
        parts = _ensure_paragraphs(content).split("<br><br>")
    if len(parts) >= 2:
        p1 = _shorten_paragraph(parts[0])
        p2 = _shorten_paragraph(parts[1])
        return f"{p1}<br><br>{p2}".strip("<br><br>")
    return _shorten_paragraph(content)


def _remove_cta_echo_from_content(content: str, cta_text: str) -> str:
    if not content or not cta_text:
        return content

    cta_cmp = _plain_text_for_compare(cta_text)
    if not cta_cmp:
        return content

    cta_tokens = {token for token in cta_cmp.split() if len(token) >= 3}
    if not cta_tokens:
        return content

    action_verbs = {
        "agende",
        "agendar",
        "reagende",
        "reagendar",
        "matricule",
        "matricular",
        "clique",
        "clicar",
        "finalize",
        "finalizar",
        "acesse",
        "acessar",
        "defina",
        "definir",
        "gere",
        "gerar",
        "pague",
        "pagar",
        "continue",
        "continuar",
    }

    def _looks_like_cta_echo(sentence: str) -> bool:
        sentence_cmp = _plain_text_for_compare(sentence)
        if not sentence_cmp:
            return False
        words = sentence_cmp.split()
        if len(words) > 8:
            return False

        similarity = SequenceMatcher(a=cta_cmp, b=sentence_cmp).ratio()
        token_overlap = len(set(words) & cta_tokens)
        starts_with_action = bool(words) and words[0] in action_verbs

        if sentence_cmp in cta_cmp or cta_cmp in sentence_cmp:
            return True
        if similarity >= 0.72:
            return True
        if starts_with_action and token_overlap >= 1:
            return True
        return False

    paragraphs = _normalize_paragraph_breaks(content).split("<br><br>")
    cleaned_paragraphs: list[str] = []
    for paragraph in paragraphs:
        sentences = _split_sentences(paragraph)
        if not sentences:
            if paragraph.strip():
                cleaned_paragraphs.append(paragraph.strip())
            continue
        kept = [s for s in sentences if not _looks_like_cta_echo(s)]
        rebuilt = " ".join(kept).strip()
        if rebuilt:
            cleaned_paragraphs.append(rebuilt)

    if not cleaned_paragraphs:
        return content
    return "<br><br>".join(cleaned_paragraphs)


def _resolve_profile(phase_key: str, phase_name: str) -> TemplateProfile:
    profile = PROFILES_BY_PHASE_KEY.get(phase_key)
    if profile:
        return profile

    phase_name_lower = phase_name.lower()
    if "reagendamento" in phase_name_lower:
        return PROFILES_BY_PHASE_KEY["fase4.2"]
    if "entrevista" in phase_name_lower:
        return PROFILES_BY_PHASE_KEY["fase4.1"]
    if "aprova" in phase_name_lower:
        return PROFILES_BY_PHASE_KEY["fase4.3"]
    if "document" in phase_name_lower:
        return PROFILES_BY_PHASE_KEY["fase4.4"]
    if "pagamento" in phase_name_lower or "financeiro" in phase_name_lower:
        return PROFILES_BY_PHASE_KEY["fase4.5"]
    if "pend" in phase_name_lower:
        return PROFILES_BY_PHASE_KEY["fase4.6"]
    return PROFILES_BY_PHASE_KEY["fase4.1"]


def _normalize_for_match(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return normalized.lower().strip()


def _resolve_cta_mode(step_key: str, step_title: str) -> str:
    step_key_n = _normalize_for_match(step_key)
    step_title_n = _normalize_for_match(step_title)
    joined = f"{step_key_n} {step_title_n}"

    if any(token in joined for token in ("approach", "chamada")):
        return "contact"
    if any(token in joined for token in ("sem_cta", "sem cta", "no_cta", "no cta")):
        return "none"
    if any(token in joined for token in ("confirmacao", "confirmado", "matriculado", "lembrete")):
        return "none"
    return "primary"


def _resolve_phase_step_cta_override(
    phase_key: str, step_key: str, step_title: str
) -> dict[str, str] | None:
    phase_rules = PHASE_STEP_CTA_OVERRIDES.get((phase_key or "").strip().lower())
    if not phase_rules:
        return None

    step_key_n = _normalize_for_match(step_key)
    step_title_n = _normalize_for_match(step_title)

    for rule_step, rule_config in phase_rules.items():
        rule_step_n = _normalize_for_match(rule_step)
        if rule_step_n in step_key_n or rule_step_n in step_title_n:
            return rule_config
    return None


def _resolve_cta_mode_with_override(
    phase_key: str, step_key: str, step_title: str
) -> tuple[str, dict[str, str] | None]:
    override = _resolve_phase_step_cta_override(
        phase_key=phase_key,
        step_key=step_key,
        step_title=step_title,
    )
    cta_mode = (override or {}).get(
        "mode",
        _resolve_cta_mode(step_key=step_key, step_title=step_title),
    )
    return cta_mode, override


def _build_button_section(url_botao: str, texto_botao: str) -> str:
    return f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_botao}" target="_blank" style="text-decoration: none; color: #FFFFFF;">{texto_botao}</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>"""


def _resolve_cta_section(
    profile: TemplateProfile,
    phase_key: str,
    step_key: str,
    step_title: str,
    cta_text_ai: str = "",
) -> str:
    cta_mode, override = _resolve_cta_mode_with_override(
        phase_key=phase_key,
        step_key=step_key,
        step_title=step_title,
    )
    if cta_mode == "none":
        return ""
    if cta_mode == "contact":
        contato_url = (override or {}).get("url", profile.whatsapp_url)
        contato_texto = (cta_text_ai or "").strip() or (override or {}).get("text", "ENTRE EM CONTATO")
        if not contato_url:
            raise ValueError("CTA de contato solicitado, mas URL de WhatsApp não foi configurada.")
        if not contato_texto:
            raise ValueError("CTA de contato solicitado, mas texto de botão não foi configurado.")
        return _build_button_section(url_botao=contato_url, texto_botao=contato_texto)

    primary_url = (override or {}).get("url", profile.cta_url_field)
    primary_text = (cta_text_ai or "").strip() or (override or {}).get("text", profile.cta_text)
    if not primary_url:
        raise ValueError("CTA principal solicitado, mas campo de URL de botão não foi configurado.")
    if not primary_text:
        raise ValueError("CTA principal solicitado, mas texto de botão não foi configurado.")
    return _build_button_section(url_botao=primary_url, texto_botao=primary_text)


def _build_html_template(
    phase_key: str,
    titulo: str,
    conteudo: str,
    profile: TemplateProfile,
    step_key: str,
    cta_text_ai: str = "",
) -> str:
    secao_botao = _resolve_cta_section(
        profile=profile,
        phase_key=phase_key,
        step_key=step_key,
        step_title=titulo,
        cta_text_ai=cta_text_ai,
    )
    
    # retirei a variavel {titulo}, ela ficava logo abaixo do campo nome
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV - {titulo}</title>
</head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td><img src="{HEADER_URL}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td>
  </tr>
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="40"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="auto">
        <p style="font-family: Arial, verdana, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;">
            <strong style="color: #002D4B; font-size: 18px;">
                Olá <b>{CAMPO_NOME}</b>.<br/>
                
            </strong><br/>
        
        {conteudo}
        </p></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="30"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
{secao_botao}
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="1" bgcolor="#002D4D"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">
  <tr>
    <td width="50" height="auto"></td>
    <td width="320" height="20"></td>
    <td width="30" height="20"></td>
    <td width="150" height="20"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50"></td>
    <td width="300" align="left">
    <p style="font-family: Arial, verdana, sans-serif; color: #003a78; font-size: 16px; line-height: 23px; margin: 0px; letter-spacing: 0.3px">Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail <a href="mailto:{EMAIL_CONTATO}" target="_blank" style="color: #002d4b; text-decoration: none;"><strong>{EMAIL_CONTATO}</strong></a> ou pelo telefone <strong style="color: #002d4b;">(11) 3799-3455</strong></p>
    </td>
    <td width="50"></td>
    <td width="150">
    <a href="{profile.whatsapp_url}" target="_blank" style="border: 0;"><img src="{WHATSAPP_IMAGE_URL}" style="display: block; border: 0;" alt="Graduação FGV" width="150" height="auto"/></a>
    </td>
    <td width="50"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="320" height="20"></td>
    <td width="30" height="20"></td>
    <td width="150" height="20"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
<td width="600" height="30">
</td>
</tr>
  <tr>
<td width="600" height="auto">
<img src="{FOOTER_URL}" width="600" height="auto" alt="Além de tudo, FGV" style="display: block; border: 0;"/>
</td>
</tr>
</table>
<!--Barra DICOM 2024 Portugues-->
<table width="600" height="53" border="0" cellpadding="0" cellspacing="0" align="center" bgcolor="#ffffff">
  <tr>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://portal.fgv.br/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_01.png" width="363" height="53" alt="DICOM" style="display:block; border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.linkedin.com/company/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_02.png" width="42" height="53" alt="LinkedIn" style="display:block;border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.facebook.com/FGV/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_03.png" width="26" height="53" alt="Facebook" style="display:block;border:0px"></a></td>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://www.instagram.com/FGV.OFICIAL/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_04.png" width="27" height="53" alt="Instagram" style="display:block; border:0px"></a></td>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://twitter.com/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_05.png" width="26" height="53" alt="Twitter" style="display:block; border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.tiktok.com/@fgv.oficial" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_06.png" width="26" height="53" alt="TikTok" style="display:block;border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.youtube.com/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_07.png" width="27" height="53" alt="YouTube" style="display:block;border:0px"></a></td>
    <td width="30"></td>
  </tr>
</table>
<!--Barra DICOM 2024 Portugues-->
<custom name="opencounter" type="tracking"/>
<p>
  &nbsp;
</p>
 
<table cellpadding="2" cellspacing="0" ID="Table5" Border=0 width="100%">
  <tr>
    <td align="center">
      <font face="Arial, sans-serif" color="#444444" size="1">
        Este e-mail foi enviado por: <b>%%Member_Busname%%</b><br>%%Member_Addr%% %%Member_City%%, %%Member_State%%, %%Member_PostalCode%%, %%Member_Country%%<br><br>
    
        Para visualizar este e-mail como página da web, acesse <a href="%%view_email_url%%"> aqui</a>.<br><br>
        Acesse <a href="%%profile_center_url%%">aqui</a> para atualizar seus dados conosco.<br><br>
 
        Caso não queira mais receber nossos e-mails, clique <a href="%%unsub_center_url%%" alias="Unsubscribe">aqui</a>.
      </font>
    </td>
  </tr>
</table>

<p>
  &nbsp;
</p>
</body>
</html>"""


def _generate_step_content(client: Any, step_title: str, step_prompt: str, model: str) -> str:
    enforced_prompt = f"{step_prompt.strip()}\n\n{_mandatory_sections()}"
    system_prompt = f"""
Você é um especialista em email marketing para instituições de ensino premium.

TAREFA:
{enforced_prompt}

FORMATO OBRIGATÓRIO:
- Retorne apenas o conteúdo HTML do corpo do email (sem template completo).
- O conteúdo deve ter exatamente 2 parágrafos separados por <br><br>.
- Cada parágrafo deve ter entre 2 e 3 frases curtas e objetivas.
- Não começar com "Olá" (a saudação já existe no template base).
- Não incluir blocos markdown.
- Não incluir links (nem em texto, nem em tag HTML).
- Não inserir linhas em branco extras ou sequências repetidas de <br>.
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Gere o conteúdo do email: {step_title}"},
        ],
        temperature=0.3,
        max_tokens=1400,
    )
    return response.choices[0].message.content or ""


def _generate_step_title(client: Any, phase_name: str, step_key: str, step_prompt: str, model: str) -> str:
    system_prompt = """
Você é especialista em CRM educacional da FGV.
Crie UM título de email em português (pt-BR), curto e natural, para a etapa informada.

REGRAS OBRIGATÓRIAS:
- Não use %%Nome%% no título (a saudação já inclui o nome no template).
- Retorne somente o título, sem aspas, sem markdown e sem explicações.
- Não use emojis.
- Não use quebras de linha.
- Tamanho recomendado: até 70 caracteres.
""".strip()
    user_prompt = (
        f"Fase: {phase_name}\n"
        f"Etapa: {step_key}\n\n"
        f"Instruções da etapa:\n{step_prompt}\n\n"
        "Gere o título agora."
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.6,
        max_tokens=80,
    )
    raw_title = (response.choices[0].message.content or "").strip().strip('"').strip("'")
    raw_title = " ".join(raw_title.split())
    title = _remove_nome_from_title(_replace_dynamic_fields(raw_title))
    return title


def _extract_cta_reference_from_step_prompt(step_prompt: str) -> str:
    if not step_prompt:
        return ""

    # Prioriza linhas explícitas de referência de botão/CTA no prompt da etapa.
    lines = [line.strip() for line in step_prompt.splitlines() if line.strip()]
    explicit_patterns = [
        r"(?i)^(?:[-*]\s*)?(?:texto\s+do\s+bot[aã]o|bot[aã]o\s+cta|cta|call[\s-]?to[\s-]?action)\s*[:\-]\s*(.+)$",
        r"(?i)^(?:[-*]\s*)?(?:refer[eê]ncia\s+cta|refer[eê]ncia\s+de\s+cta|refer[eê]ncia\s+do\s+bot[aã]o)\s*[:\-]\s*(.+)$",
        r"(?i)\b(?:ex\.?|exemplo)\s*[:\-]\s*[\"“”']([^\"“”']{2,80})[\"“”']",
    ]
    for line in lines:
        for pattern in explicit_patterns:
            match = re.search(pattern, line)
            if match:
                candidate = match.group(1).strip().strip('"').strip("'")
                candidate = re.sub(r"\s+", " ", candidate).strip(" .;:,-")
                if candidate and _is_valid_cta_reference(candidate):
                    return candidate

    # Fallback: busca exemplos entre aspas em linhas que mencionam CTA/botão.
    for line in lines:
        line_n = _normalize_for_match(line)
        if "cta" in line_n or "botao" in line_n:
            quoted = re.findall(r"[\"“”']([^\"“”']{2,80})[\"“”']", line)
            if quoted:
                for candidate_raw in quoted:
                    candidate = candidate_raw.strip()
                    candidate = re.sub(r"\s+", " ", candidate).strip(" .;:,-")
                    if _is_valid_cta_reference(candidate):
                        return candidate

    return ""


def _normalize_cta_label(text: str) -> str:
    raw = " ".join((text or "").split()).strip().strip('"').strip("'")
    # Mantém hífen para CTAs naturais como "Matricule-se".
    raw = re.sub(r"[^\wÀ-ÖØ-öø-ÿ \-]+", "", raw).strip()
    words = raw.split()
    if len(words) > 5:
        words = words[:5]
    return " ".join(words).strip()


def _is_valid_cta_reference(text: str) -> bool:
    normalized = _normalize_for_match(text)
    if not normalized:
        return False

    words = [w for w in normalized.split() if w]
    if not words:
        return False

    forbidden_single_words = {
        "voce",
        "você",
        "lead",
        "cta",
        "botao",
        "botão",
    }
    if len(words) == 1 and words[0] in forbidden_single_words:
        return False

    meta_terms = {
        "frase",
        "curta",
        "maximo",
        "máximo",
        "palavras",
        "narrativa",
        "emocional",
        "comunicacao",
        "comunicação",
        "direta",
        "tom",
        "instrucoes",
        "instruções",
    }
    if len(set(words) & meta_terms) >= 2:
        return False

    # CTA de botão tende a ser curto e objetivo.
    if len(words) > 6:
        return False

    return True


def _generate_cta_text(
    client: Any,
    phase_name: str,
    step_key: str,
    step_prompt: str,
    model: str,
    email_title: str = "",
    email_content: str = "",
) -> str:
    system_prompt = """
Você é especialista em copy de botões de email para CRM educacional.

Gere APENAS o texto do botão CTA em português (pt-BR).

REGRAS:
- Retorne somente o texto do botão, sem aspas e sem explicações.
- Máximo de 5 palavras.
- Use caixa normal (evite CAIXA ALTA).
- Sem pontuação final.
- Sem emojis.
- Priorize clareza, ação e naturalidade.
- Evite imperativos agressivos (ex: "MATRICULE-SE JÁ").
- Prefira CTAs mais suaves, inspiradores e orientados a benefício.
- O CTA deve parecer um próximo passo natural, não uma ordem direta.
- Use linguagem humana e fluida.

EXEMPLOS DE TOM ESPERADO:
- Garanta seu futuro
- Dê o próximo passo
- Continue sua jornada
- Avance com sua matrícula
- Faça essa escolha agora

Se houver referência explícita de botão:
- Use apenas como inspiração semântica
- NÃO copie
- NÃO viole as regras de formato
    """.strip()
    cta_reference = _extract_cta_reference_from_step_prompt(step_prompt)
    cta_reference_label = _normalize_cta_label(cta_reference)

    reference_block = ""
    if cta_reference:
        reference_block = (
            "\n\nREFERÊNCIA DE TEXTO DE BOTÃO EXTRAÍDA DO DOCUMENTO:\n"
            f"- {cta_reference}\n"
            "Use essa referência como base prioritária de intenção e redação."
        )

    email_title_clean = " ".join((email_title or "").split()).strip()
    email_content_clean = re.sub(r"(?i)<br\s*/?>", " ", email_content or "")
    email_content_clean = re.sub(r"<[^>]+>", " ", email_content_clean)
    email_content_clean = re.sub(r"\s{2,}", " ", email_content_clean).strip()
    if len(email_content_clean) > 900:
        email_content_clean = f"{email_content_clean[:900].rstrip()}..."

    email_context_block = ""
    if email_title_clean or email_content_clean:
        email_context_block = (
            "EMAIL GERADO (USE COMO CONTEXTO PARA O CTA):\n"
            f"- Título: {email_title_clean or '(não informado)'}\n"
            f"- Corpo: {email_content_clean or '(não informado)'}\n\n"
            "O CTA deve refletir a promessa principal desse email sem repetir frases longas do corpo."
        )

    user_prompt = (
        f"Fase: {phase_name}\n"
        f"Etapa: {step_key}\n\n"
        f"Instruções da etapa:\n{step_prompt}\n\n"
        f"{email_context_block}\n\n"
        f"{reference_block}\n\n"
        "Gere o texto do CTA do botão."
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,
        max_tokens=40,
    )
    raw = (response.choices[0].message.content or "").strip().strip('"').strip("'")
    text = _normalize_cta_label(raw)
    if text:
        return text.upper()
    # Contingência: usa referência explícita apenas se o modelo não retornar CTA válido.
    if cta_reference_label and _is_valid_cta_reference(cta_reference_label):
        return cta_reference_label
    return ""


def _extract_plain_text_for_sms(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"(?i)<br\s*/?>", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&nbsp;", " ")
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def _strip_accents_for_sms(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _remove_disallowed_sms_variables(text: str) -> str:
    def _repl(match: re.Match) -> str:
        token = match.group(0)
        return token if token in ALLOWED_SMS_VARIABLES else ""

    return re.sub(r"%%[^%]+%%", _repl, text)


def _sanitize_sms_body(text: str) -> str:
    text = _extract_plain_text_for_sms(text)
    text = text.replace(SMS_PREFIX, " ")
    text = text.replace(SMS_OPTOUT, " ")
    text = _replace_dynamic_fields(text)
    text = _remove_disallowed_sms_variables(text)
    text = _strip_accents_for_sms(text)
    text = re.sub(r"[^\x20-\x7E]+", " ", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text


def _estimated_sms_length(text: str) -> int:
    if not text:
        return 0
    expanded = text.replace(SMS_LINK_TAG, "X" * SMS_LINK_LEN_FOR_COUNT)
    return len(expanded)


def _truncate_sms_body_to_budget(text: str, body_budget: int) -> str:
    if body_budget <= 0:
        return ""
    if _estimated_sms_length(text) <= body_budget:
        return text.strip()

    out = []
    index = 0
    while index < len(text):
        if text.startswith(SMS_LINK_TAG, index):
            next_candidate = "".join(out) + SMS_LINK_TAG
            if _estimated_sms_length(next_candidate) > body_budget:
                break
            out.append(SMS_LINK_TAG)
            index += len(SMS_LINK_TAG)
            continue

        next_candidate = "".join(out) + text[index]
        if _estimated_sms_length(next_candidate) > body_budget:
            break
        out.append(text[index])
        index += 1

    truncated = "".join(out).rstrip()
    if " " in truncated and index < len(text):
        truncated = truncated.rsplit(" ", 1)[0].rstrip()
    return truncated


def _ensure_required_sms_link(text: str, body_budget: int) -> str:
    if body_budget <= 0:
        return ""

    # Mantém exatamente uma ocorrência do link obrigatório, no final.
    text_wo_link = (text or "").replace(SMS_LINK_TAG, " ")
    text_wo_link = re.sub(r"\s{2,}", " ", text_wo_link).strip()

    if body_budget <= SMS_LINK_LEN_FOR_COUNT:
        return SMS_LINK_TAG

    text_budget = body_budget - SMS_LINK_LEN_FOR_COUNT
    base_text = _truncate_sms_body_to_budget(text_wo_link, text_budget)
    if base_text:
        return f"{base_text} {SMS_LINK_TAG}"
    return SMS_LINK_TAG


def _build_final_sms_message(body_text: str) -> str:
    body_text = body_text.strip()
    if body_text:
        return f"{SMS_PREFIX}{body_text} {SMS_OPTOUT}"
    return f"{SMS_PREFIX}{SMS_OPTOUT}"


def _sms_body_budget() -> int:
    # 160 total - (cabecalho + espaco antes do opt-out + opt-out)
    # Exatamente a regra de 130 chars para corpo sem link.
    return SMS_TOTAL_LIMIT - len(SMS_PREFIX) - 1 - len(SMS_OPTOUT)


def analyze_sms_message_text(message_text: str) -> dict:
    body = message_text or ""
    if body.startswith(SMS_PREFIX):
        body = body[len(SMS_PREFIX) :]
    if body.endswith(SMS_OPTOUT):
        body = body[: -len(SMS_OPTOUT)]
    body = body.strip()
    if body.endswith(")"):
        # fallback para caso raro de opt-out colado com separador inconsistente
        body = re.sub(r"\(?p/\s*sair\s*envie\s*ENCERRAR\)?$", "", body).strip()

    full_estimated = _estimated_sms_length(message_text)
    has_accents = _strip_accents_for_sms(message_text) != message_text
    starts_ok = message_text.startswith(SMS_PREFIX)
    ends_ok = message_text.endswith(SMS_OPTOUT)
    body_budget = _sms_body_budget()
    body_estimated = _estimated_sms_length(body)
    contains_link = SMS_LINK_TAG in body
    body_text_budget = body_budget - (SMS_LINK_LEN_FOR_COUNT if contains_link else 0)

    return {
        "char_count": full_estimated,
        "max_chars": SMS_TOTAL_LIMIT,
        "status": "generated",
        "source": "manual",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "rules": {
            "starts_with_prefix": starts_ok,
            "ends_with_optout": ends_ok,
            "has_accents": has_accents,
            "contains_only_allowed_variables": _remove_disallowed_sms_variables(message_text) == message_text,
            "contains_link_tag": contains_link,
            "body_budget": body_budget,
            "body_estimated_chars": body_estimated,
            "body_text_budget_if_link": body_text_budget,
            "within_total_limit": full_estimated <= SMS_TOTAL_LIMIT,
        },
    }


def _build_sms_from_email_content(
    client: Any,
    phase_name: str,
    step_key: str,
    email_title: str,
    email_content: str,
    model: str,
    max_chars: int = SMS_TOTAL_LIMIT,
) -> dict:
    sms_system_prompt = """
Você adapta conteúdo de email para SMS em português (pt-BR).

REGRAS OBRIGATÓRIAS:
- Resuma e adapte para SMS curto e direto.
- Retorne APENAS o corpo da mensagem (sem "FGV: " e sem "(p/ sair envie ENCERRAR)").
- Limite do corpo: 130 caracteres (contando espacos).
- Nao use acentos e nao use cedilha.
- Nao usar HTML, markdown ou emojis.
- Se usar variavel, utilize exatamente uma das formas permitidas:
  - %%Nome%%
  - %%NomeCurso%%
  - %%DataEntrevistaTexto%%
  - %%HoraEntrevista%%
  - %%LocalEntrevista%%
  - %%InicioTurmaTexto%%
  - %%DataFimOfertaTexto%%
  - %%HashEntrevista%%
  - %%LinkProcesso%%
  - %%UrlPrograma%%
  - %%LinkSMS%%
- Nao invente novas variaveis.
- Evite repeticao de variaveis no corpo.
- As variaveis NUNCA podem ficar coladas em palavras.
- Formato correto: "no %%NomeCurso%% da FGV".
- Formato proibido: "no%%NomeCurso%%da FGV".
- Use obrigatoriamente %%LinkSMS%% no corpo do SMS.
- Preferencialmente, posicione %%LinkSMS%% no final do texto.
- %%LinkSMS%% conta como 21 caracteres no limite.
- Use escrita rapida aceitavel (ex.: p/, 18h).
""".strip()
    sms_user_prompt = (
        f"Fase: {phase_name}\n"
        f"Etapa: {step_key}\n"
        f"Título do email: {email_title}\n\n"
        f"Conteúdo do email:\n{email_content}\n\n"
        "Gere agora o corpo do SMS."
    )
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": sms_system_prompt.format(max_chars=max_chars)},
                {"role": "user", "content": sms_user_prompt},
            ],
            temperature=0.3,
            max_tokens=220,
        )
        raw_sms = (response.choices[0].message.content or "").strip().strip('"').strip("'")
        sms_body = _sanitize_sms_body(raw_sms)
        sms_body = _ensure_required_sms_link(sms_body, _sms_body_budget())
        sms_body = _truncate_sms_body_to_budget(sms_body, _sms_body_budget())
        sms_text = _build_final_sms_message(sms_body)
        sms_metrics = analyze_sms_message_text(sms_text)
        return {
            "text": sms_text,
            "char_count": sms_metrics["char_count"],
            "max_chars": max_chars,
            "status": "generated",
            "source": "ai",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "rules": sms_metrics["rules"],
        }
    except Exception:
        fallback_source = f"{email_title}. {email_content}".strip(". ").strip()
        fallback_body = _sanitize_sms_body(fallback_source)
        fallback_body = _ensure_required_sms_link(fallback_body, _sms_body_budget())
        fallback_body = _truncate_sms_body_to_budget(fallback_body, _sms_body_budget())
        fallback_sms = _build_final_sms_message(fallback_body)
        fallback_metrics = analyze_sms_message_text(fallback_sms)
        return {
            "text": fallback_sms,
            "char_count": fallback_metrics["char_count"],
            "max_chars": max_chars,
            "status": "fallback",
            "source": "fallback",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "rules": fallback_metrics["rules"],
        }


def regenerate_sms_for_payload(
    client: Any,
    payload: dict,
    model: str = "gpt-4.1-mini",
    max_chars: int = SMS_TOTAL_LIMIT,
) -> dict:
    phase_name = str(payload.get("phase_name", "")).strip()
    step_key = str(payload.get("step_key", "")).strip()
    email_title = str(payload.get("title", "")).strip()
    email_content = str(payload.get("content", "")).strip()

    # Quando o HTML foi carregado manualmente (sem geração IA prévia),
    # usamos o texto extraído do próprio HTML como fonte para adaptação do SMS.
    if not email_content:
        html_source = str(payload.get("html", "")).strip()
        email_content = _extract_plain_text_for_sms(html_source)

    if not email_title:
        email_title = f"{phase_name} - {step_key}".strip(" -")

    return _build_sms_from_email_content(
        client=client,
        phase_name=phase_name,
        step_key=step_key,
        email_title=email_title,
        email_content=email_content,
        model=model,
        max_chars=max_chars,
    )


def generate_template_for_step(
    client: Any,
    phase_key: str,
    phase_name: str,
    step_key: str,
    step_prompt: str,
    model: str = "gpt-4.1-mini",
    generate_subject: bool = True,
) -> dict:
    profile = _resolve_profile(phase_key, phase_name)
    step_title = _generate_step_title(
        client=client,
        phase_name=phase_name,
        step_key=step_key,
        step_prompt=step_prompt,
        model=model,
    )
    title = _enforce_spacing_around_dynamic_fields(
        _bold_dynamic_fields(_replace_dynamic_fields(step_title))
    )
    cta_mode, _ = _resolve_cta_mode_with_override(
        phase_key=phase_key,
        step_key=step_key,
        step_title=title,
    )
    generated = _generate_step_content(client, step_title, step_prompt, model=model)
    content_base = _normalize_paragraph_breaks(
        _ensure_paragraphs(
        _remove_unwanted_links_from_content(
            _replace_dynamic_fields(_normalize_text(generated))
        )
        )
    )
    content_base = _remove_first_sentence_if_echo(content_base, title)
    content_base = _limit_dynamic_variable_repetition_in_content(content_base)
    cta_text_ai = ""
    if cta_mode != "none":
        cta_text_ai = _generate_cta_text(
            client=client,
            phase_name=phase_name,
            step_key=step_key,
            step_prompt=step_prompt,
            model=model,
            email_title=title,
            email_content=content_base,
        )
    content_base = _remove_cta_echo_from_content(content_base, cta_text_ai)
    content_base = _calibrate_content_length(content_base)
    content_base = _normalize_paragraph_breaks(content_base)
    content = _enforce_spacing_around_dynamic_fields(
        _bold_dynamic_fields(content_base)
    )

    html = _build_html_template(
        phase_key=phase_key,
        titulo=title,
        conteudo=content,
        profile=profile,
        step_key=step_key,
        cta_text_ai=cta_text_ai,
    )
    subject = ""
    if generate_subject:
        try:
            html, subject = processar_html_completo(
                html=html,
                client=client,
                tema=f"{phase_name} - {step_key}",
                gerar_assunto=True,
            )
        except Exception:
            subject = ""

    sms_artifact = _build_sms_from_email_content(
        client=client,
        phase_name=phase_name,
        step_key=step_key,
        email_title=title,
        email_content=content,
        model=model,
        max_chars=SMS_TOTAL_LIMIT,
    )
    template_score = evaluate_template_score(
        client=client,
        model=model,
        html=html,
        title=title,
        content=content,
        cta_text=cta_text_ai,
    )

    pipeline_stages = [
        {
            "stage": "email_generation",
            "status": "generated",
            "artifacts": ["title", "content", "html", "subject"],
        },
        {
            "stage": "sms_adaptation",
            "status": sms_artifact["status"],
            "artifacts": ["sms_text"],
        },
        {
            "stage": "template_scoring",
            "status": template_score.get("status", "error"),
            "artifacts": ["template_score"],
        },
    ]

    return {
        "html": html,
        "subject": subject,
        "content": content,
        "title": title,
        "cta_text": cta_text_ai,
        "phase_key": phase_key,
        "phase_name": phase_name,
        "step_key": step_key,
        "sms_text": sms_artifact["text"],
        "sms": sms_artifact,
        "template_score": template_score,
        "pipeline": {
            "stages": pipeline_stages,
            "reprocessable": {"sms_only": True, "score_only": True},
        },
    }


# ---------------------------------------------------------------------------
# Variações Criativas — funções públicas
# ---------------------------------------------------------------------------


def _build_creative_html_template(
    body_html: str,
    titulo: str,
    profile: TemplateProfile,
    phase_key: str,
    step_key: str,
    cta_text_ai: str = "",
) -> str:
    secao_botao = _resolve_cta_section(
        profile=profile,
        phase_key=phase_key,
        step_key=step_key,
        step_title=titulo,
        cta_text_ai=cta_text_ai,
    )
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV - {titulo}</title>
</head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td><img src="{HEADER_URL}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td>
  </tr>
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="40"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="auto">
      <p style="font-family: Arial, verdana, sans-serif; color: #002D4B; font-size: 18px; margin: 0 0 16px 0; line-height: 24px;">
        <strong>Olá <b>{CAMPO_NOME}</b>.</strong>
      </p>
      {body_html}
    </td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="30"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
{secao_botao}
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="1" bgcolor="#002D4D"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">
  <tr>
    <td width="50" height="auto"></td>
    <td width="320" height="20"></td>
    <td width="30" height="20"></td>
    <td width="150" height="20"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50"></td>
    <td width="300" align="left">
    <p style="font-family: Arial, verdana, sans-serif; color: #003a78; font-size: 16px; line-height: 23px; margin: 0px; letter-spacing: 0.3px">Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail <a href="mailto:{EMAIL_CONTATO}" target="_blank" style="color: #002d4b; text-decoration: none;"><strong>{EMAIL_CONTATO}</strong></a> ou pelo telefone <strong style="color: #002d4b;">(11) 3799-3455</strong></p>
    </td>
    <td width="50"></td>
    <td width="150">
    <a href="{profile.whatsapp_url}" target="_blank" style="border: 0;"><img src="{WHATSAPP_IMAGE_URL}" style="display: block; border: 0;" alt="Graduação FGV" width="150" height="auto"/></a>
    </td>
    <td width="50"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="320" height="20"></td>
    <td width="30" height="20"></td>
    <td width="150" height="20"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
<td width="600" height="30">
</td>
</tr>
  <tr>
<td width="600" height="auto">
<img src="{FOOTER_URL}" width="600" height="auto" alt="Além de tudo, FGV" style="display: block; border: 0;"/>
</td>
</tr>
</table>
<!--Barra DICOM 2024 Portugues-->
<table width="600" height="53" border="0" cellpadding="0" cellspacing="0" align="center" bgcolor="#ffffff">
  <tr>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://portal.fgv.br/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_01.png" width="363" height="53" alt="DICOM" style="display:block; border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.linkedin.com/company/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_02.png" width="42" height="53" alt="LinkedIn" style="display:block;border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.facebook.com/FGV/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_03.png" width="26" height="53" alt="Facebook" style="display:block;border:0px"></a></td>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://www.instagram.com/FGV.OFICIAL/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_04.png" width="27" height="53" alt="Instagram" style="display:block; border:0px"></a></td>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://twitter.com/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_05.png" width="26" height="53" alt="Twitter" style="display:block; border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.tiktok.com/@fgv.oficial" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_06.png" width="26" height="53" alt="TikTok" style="display:block;border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.youtube.com/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_07.png" width="27" height="53" alt="YouTube" style="display:block;border:0px"></a></td>
    <td width="30"></td>
  </tr>
</table>
<!--Barra DICOM 2024 Portugues-->
<custom name="opencounter" type="tracking"/>
<p>
  &nbsp;
</p>

<table cellpadding="2" cellspacing="0" ID="Table5" Border=0 width="100%">
  <tr>
    <td align="center">
      <font face="Arial, sans-serif" color="#444444" size="1">
        Este e-mail foi enviado por: <b>%%Member_Busname%%</b><br>%%Member_Addr%% %%Member_City%%, %%Member_State%%, %%Member_PostalCode%%, %%Member_Country%%<br><br>

        Para visualizar este e-mail como página da web, acesse <a href="%%view_email_url%%"> aqui</a>.<br><br>
        Acesse <a href="%%profile_center_url%%">aqui</a> para atualizar seus dados conosco.<br><br>

        Caso não queira mais receber nossos e-mails, clique <a href="%%unsub_center_url%%" alias="Unsubscribe">aqui</a>.
      </font>
    </td>
  </tr>
</table>

<p>
  &nbsp;
</p>
</body>
</html>"""


def _parse_creative_response(raw: str) -> tuple[str, str]:
    """Separa o texto do botão CTA e o HTML do corpo a partir da resposta do modelo.

    Formato esperado pelo prompt:
        TEXTO DO BOTÃO: FRASE DO CTA
        ---
        <html do corpo>

    Retorna (cta_text, body_html). Se o separador não for encontrado, retorna
    ("", raw) para não quebrar o fluxo.
    """
    raw = raw.strip()
    raw = re.sub(r"^```html?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)
    raw = raw.strip()

    cta_text = ""
    body_html = raw

    # Tenta extrair a linha "TEXTO DO BOTÃO: ..."
    cta_match = re.match(r"(?i)^texto\s+do\s+bot[aã]o\s*:\s*(.+)", raw)
    if cta_match:
        first_line_end = raw.index("\n") if "\n" in raw else len(raw)
        rest = raw[first_line_end:].lstrip()
        # Remove o separador "---" se presente
        rest = re.sub(r"^-{2,}\s*", "", rest).strip()
        cta_text = cta_match.group(1).strip().strip('"').strip("'")
        # Normaliza para caixa alta e limita a 5 palavras
        words = cta_text.upper().split()
        cta_text = " ".join(words[:5])
        body_html = rest

    return cta_text, body_html


def _format_score_context(
    score_categories: list[dict],
    score_justifications: list[dict],
) -> str:
    """Formata o score do email padrão como instrução de melhoria para o prompt."""
    if not score_justifications and not score_categories:
        return ""
    cat_map = {c["key"]: c for c in score_categories}
    total = sum(c.get("score", 0) for c in score_categories)
    max_total = sum(c.get("max", 5) for c in score_categories)
    lines = []
    for j in score_justifications:
        cat_key = j.get("category_key", "")
        reason = j.get("reason", "")
        cat = cat_map.get(cat_key, {})
        score = cat.get("score", "?")
        max_s = cat.get("max", 5)
        label = cat.get("label", cat_key.upper())
        lines.append(f"• {label} ({score}/{max_s}): {reason}")
    if not lines:
        return ""
    return (
        f"AVALIAÇÃO DO EMAIL PADRÃO ({total}/{max_total} pontos) — USE PARA SUPERAR:\n"
        "Sua variação deve apresentar soluções concretas para cada ponto de melhoria abaixo:\n"
        + "\n".join(lines)
    )


def _generate_single_creative_variant(
    client: Any,
    step_prompt: str,
    user_direction: str,
    variant_index: int,
    titulo: str,
    model: str,
    score_categories: list[dict] | None = None,
    score_justifications: list[dict] | None = None,
) -> dict[str, str]:
    """Retorna {"cta_text": str, "body_html": str}."""
    approach_label, approach_instruction = _VARIANT_APPROACHES[variant_index]
    direction_text = (
        user_direction.strip()
        or "Crie um email marketing visualmente interessante e persuasivo para a etapa descrita."
    )
    score_context = _format_score_context(
        score_categories or [],
        score_justifications or [],
    )
    user_msg = (
        f"CONTEXTO DA ETAPA:\n{step_prompt}\n\n"
        f"TÍTULO DA ETAPA: {titulo}\n\n"
        f"DIREÇÃO CRIATIVA:\n{direction_text}\n\n"
        + (f"{score_context}\n\n" if score_context else "")
        + f"VARIANTE {variant_index + 1} DE 3 — {approach_label.upper()}:\n{approach_instruction}\n\n"
        "Lembre-se: primeira linha deve ser o texto do botão (TEXTO DO BOTÃO: ...), "
        "depois '---', depois o HTML do corpo. Sem markdown, sem blocos de código, sem explicações."
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": _CREATIVE_SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.7,
    )
    raw = (response.choices[0].message.content or "").strip()
    cta_text, body_html = _parse_creative_response(raw)
    return {"cta_text": cta_text, "body_html": body_html}


def generate_creative_variants_for_step(
    client: Any,
    phase_key: str,
    phase_name: str,
    step_key: str,
    step_payload: dict,
    user_direction: str,
    model: str,
    score_categories: list[dict] | None = None,
    score_justifications: list[dict] | None = None,
) -> list[dict]:
    step_prompt = step_payload.get("prompt", "")
    titulo = step_payload.get("titulo", phase_name)
    profile = _resolve_profile(phase_key=phase_key, phase_name=phase_name)

    variants = []
    for i in range(3):
        result = _generate_single_creative_variant(
            client=client,
            step_prompt=step_prompt,
            user_direction=user_direction,
            variant_index=i,
            titulo=titulo,
            model=model,
            score_categories=score_categories,
            score_justifications=score_justifications,
        )
        full_html = _build_creative_html_template(
            body_html=result["body_html"],
            titulo=titulo,
            profile=profile,
            phase_key=phase_key,
            step_key=step_key,
            cta_text_ai=result["cta_text"],
        )
        approach_label = _VARIANT_APPROACHES[i][0]
        variants.append({
            "html": full_html,
            "variant_label": f"Variação {i + 1} — {approach_label}",
            "variant_index": i + 1,
            "approach": approach_label,
            "cta_text": result["cta_text"],
        })
    return variants
