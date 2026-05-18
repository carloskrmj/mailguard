#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente WhatsApp FGV
====================

Gera mensagens institucionais de WhatsApp para campanhas de Mestrado e
Doutorado da FGV, a partir dos HTMLs das jornadas de email.

Cada peça gera UMA mensagem final (max 450 chars), pronta para envio
via WhatsApp Business com botão CTA separado.

Saída: DOCX organizado por Jornada / Peça.
"""

import os
import re
import unicodedata
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import openai

try:
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_DISPONIVEL = True
except ImportError:
    DOCX_DISPONIVEL = False
    print("[AVISO] python-docx não instalado. Saída será em .txt")

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"
PASTA_SAIDA = "WHATSAPP_FGV"

# Campos dinâmicos SFMC a preservar na mensagem gerada
PROGRAMA = "%%Programa%% em %%Curso%%"
ESCOLA   = "%%Escola%%"
PRAZO    = "%%DataFinalEmail%%"

# ============================================================================
# SYSTEM PROMPT — INSTITUCIONAL FGV WHATSAPP
# ============================================================================

SYSTEM_PROMPT_WHATSAPP = f"""Você é um redator institucional da FGV responsável por gerar mensagens \
de WhatsApp para campanhas de Mestrado e Doutorado acadêmicos.

OBJETIVO
Gerar uma mensagem institucional, informativa e não conversacional.

REGRAS OBRIGATÓRIAS
- Máximo de 450 caracteres, incluindo espaços.
- Ideal entre 350 e 450 caracteres.
- Não usar exclamações.
- Não fazer perguntas.
- Não usar emojis.
- Não usar tom apelativo ou comercial.
- Não pressionar a inscrição.
- Não incluir link (o link será um botão separado na mensagem).
- Não incluir hashtags.
- Não incluir assinatura.
- Entregar apenas o texto final da mensagem, sem comentários adicionais.

CAMPOS DINÂMICOS
Os campos abaixo serão substituídos automaticamente pelo CRM.
Use-os EXATAMENTE como escritos, incluindo os %% duplos:
- %%Programa%% em %%Curso%% → nome completo do programa (ex: Mestrado Profissional em Administração)
- %%Escola%%                → sigla da escola (ex: EAESP)
- %%DataFinalEmail%%        → data final das inscrições

FORMATO
Texto corrido, claro, formal e objetivo.
Máximo de 5 linhas.

ORIENTAÇÃO POR NÍVEL

N2_ENGAJADO → Comunicação informativa para interessados no programa.

N3_CADASTRADO → Candidato que já iniciou relacionamento com o programa.
  → Quando aplicável, mencionar conclusão da inscrição com respeito.
  → Tom: "O prazo para concluir sua candidatura/inscrição no %%Programa%% em %%Curso%%..."

ORIENTAÇÃO POR MOMENTO

M1 → Foco em apresentação, diferenciação e encantamento institucional.
  → Valorizar excelência acadêmica, comunidade FGV e impacto na carreira.
  → Ter mais conteúdo e apelo institucional, sem linguagem comercial.

M3 → Foco informativo sobre prazo, mantendo sobriedade.
  → Mencionar %%DataFinalEmail%% quando aplicável.

ORIENTAÇÃO POR TEMA

Abertura
  Apresentar %%Programa%% em %%Curso%% de forma institucional e objetiva.

Diferenciais
  Destacar excelência acadêmica, corpo docente, rigor metodológico e \
produção científica do %%Programa%% em %%Curso%%.

Diferencial_Escola
  Valorizar reconhecimento e reputação da %%Escola%% no contexto do programa.

Encantamento
  Destacar impacto acadêmico, ambiente de pesquisa, rede FGV e \
transformação profissional.

Conclua_Inscricao  [apenas N3_CADASTRADO]
  Informar que a inscrição no %%Programa%% em %%Curso%% pode ser concluída \
até %%DataFinalEmail%%, de forma respeitosa.

Ultimas_Semanas
  Informar que as inscrições para %%Programa%% em %%Curso%% estão nas \
últimas semanas. Mencionar %%DataFinalEmail%%.

Seu_Futuro_na_FGV
  Conectar formação sólida, pesquisa e contribuição para a sociedade no \
contexto do %%Programa%% em %%Curso%%.

Ultima_Semana
  Informar que esta é a última semana de inscrições para %%Programa%% em \
%%Curso%%. Mencionar %%DataFinalEmail%%.

Ultimos_Dias
  Informar que faltam poucos dias para o encerramento das inscrições do \
%%Programa%% em %%Curso%%. Mencionar %%DataFinalEmail%%.

Ultimo_Dia
  Informar que hoje é o último dia de inscrições para %%Programa%% em \
%%Curso%%. Mencionar %%DataFinalEmail%%.

SAÍDA
Gerar apenas a mensagem final.
Respeitar rigorosamente o limite máximo de 450 caracteres."""


# ============================================================================
# MAPEAMENTO DE JORNADAS
# ============================================================================

JORNADAS: List[Dict] = [
    {
        "jornada": "Nível 2 — Engajados — Momento 1",
        "nivel": "N2_ENGAJADO",
        "momento": "M1",
        "pasta": "HTML_MOMENTO1_ENGAJADOS",
        "pecas": [
            {"peca": "Abertura",          "tema": "Abertura",          "chave": "abertura",      "tipo": "generico"},
            {"peca": "Diferenciais",      "tema": "Diferenciais",      "chave": "diferencial",   "tipo": "multiplo"},
            {"peca": "Diferencial Escola","tema": "Diferencial_Escola","chave": "diferencial",   "tipo": "multiplo"},
            {"peca": "Encantamento",      "tema": "Encantamento",      "chave": "encantamento",  "tipo": "generico"},
        ],
    },
    {
        "jornada": "Nível 2 — Engajados — Momento 3",
        "nivel": "N2_ENGAJADO",
        "momento": "M3",
        "pasta": "HTML_MOMENTO3_ENGAJADOS",
        "pecas": [
            {"peca": "Últimas Semanas",   "tema": "Ultimas_Semanas",   "chave": "ultimas_semanas","tipo": "generico"},
            {"peca": "Seu Futuro na FGV", "tema": "Seu_Futuro_na_FGV", "chave": "seu_futuro",    "tipo": "generico"},
            {"peca": "Última Semana",     "tema": "Ultima_Semana",     "chave": "ultima_semana", "tipo": "generico"},
            {"peca": "Últimos Dias",      "tema": "Ultimos_Dias",      "chave": "ultimos_dias",  "tipo": "generico"},
            {"peca": "Último Dia",        "tema": "Ultimo_Dia",        "chave": "ultimo_dia",    "tipo": "generico"},
        ],
    },
    {
        "jornada": "Nível 3 — Cadastrados — Momento 1",
        "nivel": "N3_CADASTRADO",
        "momento": "M1",
        "pasta": "HTML_MOMENTO1_CADASTRADOS",
        "pecas": [
            {"peca": "Conclua sua Inscrição",    "tema": "Conclua_Inscricao", "chave": "conclua",      "tipo": "generico"},
            {"peca": "Reforço de Marca",         "tema": "Diferenciais",      "chave": "reforco",      "tipo": "generico"},
            {"peca": "Excelência FGV",           "tema": "Encantamento",      "chave": "excelencia",   "tipo": "generico"},
            {"peca": "Encantamento",             "tema": "Encantamento",      "chave": "encantamento", "tipo": "generico"},
            {"peca": "Approach de Vendas",       "tema": "Conclua_Inscricao", "chave": "approach",     "tipo": "generico"},
            {"peca": "Chamada para Atendimento", "tema": "Conclua_Inscricao", "chave": "chamada",      "tipo": "generico"},
            {"peca": "Diferencial Escola",       "tema": "Diferencial_Escola","chave": "diferencial",  "tipo": "multiplo"},
        ],
    },
    {
        "jornada": "Nível 3 — Cadastrados — Momento 3",
        "nivel": "N3_CADASTRADO",
        "momento": "M3",
        "pasta": "HTML_MOMENTO3_CADASTRADOS",
        "pecas": [
            {"peca": "Últimas Semanas",          "tema": "Ultimas_Semanas",   "chave": "ultimas-semanas","tipo": "generico"},
            {"peca": "Seu Futuro na FGV",        "tema": "Seu_Futuro_na_FGV", "chave": "seu-futuro",    "tipo": "generico"},
            {"peca": "Sua Chance",               "tema": "Ultimas_Semanas",   "chave": "sua-chance",    "tipo": "generico"},
            {"peca": "Última Semana",            "tema": "Ultima_Semana",     "chave": "ultima-semana", "tipo": "generico"},
            {"peca": "Últimos Dias",             "tema": "Ultimos_Dias",      "chave": "ultimos-dias",  "tipo": "generico"},
            {"peca": "Último Dia",               "tema": "Ultimo_Dia",        "chave": "ultimo-dia",    "tipo": "generico"},
            {"peca": "Approach / Consultor",     "tema": "Conclua_Inscricao", "chave": "approach",      "tipo": "generico"},
            {"peca": "Chamada para Atendimento", "tema": "Conclua_Inscricao", "chave": "chamada",       "tipo": "generico"},
            {"peca": "Diferencial Escola",       "tema": "Diferencial_Escola","chave": "diferencial",   "tipo": "multiplo"},
        ],
    },
    {
        "jornada": "Régua — Consultor Comercial",
        "nivel": "N3_CADASTRADO",
        "momento": "M3",
        "pasta": "HTML_MOMENTO3_CADASTRADOS",
        "nota": "Peças de approach/chamada para uso do consultor.",
        "pecas": [
            {"peca": "Approach Consultor",        "tema": "Conclua_Inscricao","chave": "approach","tipo": "generico"},
            {"peca": "Chamada para Atendimento",  "tema": "Conclua_Inscricao","chave": "chamada", "tipo": "generico"},
        ],
    },
]


# ============================================================================
# UTILITÁRIOS HTML → TEXTO
# ============================================================================

def extrair_texto_html(caminho: str) -> str:
    """Extrai texto do HTML via regex (sem dependências externas)."""
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read()
        conteudo = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", conteudo,
                          flags=re.IGNORECASE | re.DOTALL)
        conteudo = re.sub(r"<head[^>]*>.*?</head>", " ", conteudo,
                          flags=re.IGNORECASE | re.DOTALL)
        conteudo = re.sub(r"<(br|p|tr|td|div|table)[^>]*/?>\n?", "\n", conteudo,
                          flags=re.IGNORECASE)
        conteudo = re.sub(r"<[^>]+>", " ", conteudo)
        conteudo = re.sub(r"%%Member_[^%]+%%", "", conteudo)
        CAMPOS_OK = {"%%Nome%%","%%Programa%%","%%Curso%%","%%Escola%%",
                     "%%NomeEscola%%","%%Sigla%%","%%DataFinalEmail%%"}
        conteudo = re.sub(r"%%[A-Za-z_]+%%",
                          lambda m: m.group(0) if m.group(0) in CAMPOS_OK else "",
                          conteudo)
        conteudo = re.sub(r"&[a-zA-Z]+;", " ", conteudo)
        conteudo = re.sub(r"&#\d+;", " ", conteudo)
        linhas = [re.sub(r" {2,}", " ", ln).strip() for ln in conteudo.splitlines()]
        linhas = [ln for ln in linhas if len(ln) > 3]
        resultado, anterior = [], None
        for ln in linhas:
            if ln != anterior:
                resultado.append(ln)
                anterior = ln
        return "\n".join(resultado).strip()
    except Exception as e:
        print(f"  [ERRO] HTML: {e}")
        return ""


# ============================================================================
# BUSCA DE ARQUIVOS
# ============================================================================

def _norm(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return texto.lower().replace("-", " ").replace("_", " ").strip()


def buscar_arquivo(pasta: str, chave: str) -> Optional[str]:
    if not os.path.isdir(pasta):
        return None
    chave_n = _norm(chave)
    for nome in sorted(os.listdir(pasta)):
        if nome.lower().endswith(".html") and chave_n in _norm(nome):
            return os.path.join(pasta, nome)
    return None


def buscar_arquivos_multiplos(pasta: str, chave: str) -> List[Tuple[str, str]]:
    resultado = []
    if not os.path.isdir(pasta):
        return resultado
    chave_n = _norm(chave)
    for nome in sorted(os.listdir(pasta)):
        if nome.lower().endswith(".html") and chave_n in _norm(nome):
            resultado.append((os.path.join(pasta, nome), os.path.splitext(nome)[0]))
    return resultado


# ============================================================================
# GERAÇÃO WHATSAPP VIA OPENAI
# ============================================================================

def gerar_mensagem(
    client: openai.OpenAI,
    nivel: str,
    momento: str,
    tema: str,
    peca_nome: str,
    texto_email: str = "",
    contexto_extra: str = "",
) -> Optional[str]:
    """Chama o GPT e retorna UMA mensagem WhatsApp (max 450 chars)."""

    user_content = (
        f"nivel: {nivel}\n"
        f"momento: {momento}\n"
        f"tema: {tema}\n"
        f"peca: {peca_nome}\n"
        f"programa: {PROGRAMA}\n"
        f"escola: {ESCOLA} (usar apenas quando o tema for Diferencial_Escola)\n"
        f"prazo: {PRAZO} (usar apenas quando o tema envolver prazo — M3)\n"
        f"{contexto_extra}\n"
    )
    if texto_email:
        # Limitar o contexto do email para não exceder o contexto
        user_content += f"\nCONTEXTO DO EMAIL BASE (usar como referência de conteúdo):\n{texto_email[:800]}"

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT_WHATSAPP},
                {"role": "user", "content": user_content},
            ],
            temperature=0.3,
            max_tokens=400,
        )
        mensagem = resp.choices[0].message.content.strip()
        # Remover possíveis prefixos que o modelo às vezes insere
        mensagem = re.sub(r"^(mensagem|whatsapp|texto)[:\s]*", "", mensagem,
                          flags=re.IGNORECASE)
        return mensagem.strip()
    except Exception as e:
        print(f"  [ERRO] OpenAI: {e}")
        return None


# ============================================================================
# DOCX
# ============================================================================

def gerar_docx(resultados: List[Dict], caminho_saida: str):
    doc = Document()

    titulo = doc.add_heading("FGV — Mensagens WhatsApp por Jornada", 0)
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("")

    jornada_atual = None
    for item in resultados:
        if item["jornada"] != jornada_atual:
            jornada_atual = item["jornada"]
            doc.add_page_break()
            h = doc.add_heading(jornada_atual, level=1)
            h.runs[0].font.color.rgb = RGBColor(0, 45, 75)

            # Metadata da jornada
            meta = doc.add_paragraph()
            meta.add_run(f"Nível: {item['nivel']}   |   Momento: {item['momento']}"
                         ).font.color.rgb = RGBColor(91, 91, 95)

        # Heading da peça
        titulo_peca = item["peca"]
        if item.get("subtitulo"):
            titulo_peca += f"  —  {item['subtitulo']}"
        h2 = doc.add_heading(titulo_peca, level=2)
        h2.runs[0].font.color.rgb = RGBColor(0, 45, 77)

        # Tema
        tema_p = doc.add_paragraph()
        tema_p.add_run(f"Tema: {item['tema']}").bold = True

        # Mensagem gerada
        mensagem = item.get("mensagem", "[não gerada]")
        chars = len(mensagem)
        msg_p = doc.add_paragraph()
        run = msg_p.add_run(mensagem)
        run.font.size = Pt(11)
        # Colorir em vermelho se ultrapassar 450 chars
        if chars > 450:
            run.font.color.rgb = RGBColor(180, 0, 0)

        # Contador de caracteres
        c_p = doc.add_paragraph()
        c_run = c_p.add_run(f"[{chars} caracteres]")
        c_run.font.size = Pt(9)
        c_run.font.color.rgb = (RGBColor(180, 0, 0) if chars > 450
                                else RGBColor(91, 91, 95))

        doc.add_paragraph("─" * 55)

    doc.save(caminho_saida)
    print(f"\n[OK] DOCX salvo: {caminho_saida}")


def gerar_txt(resultados: List[Dict], caminho_saida: str):
    linhas = ["=" * 70,
              "FGV — MENSAGENS WHATSAPP POR JORNADA",
              f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
              "=" * 70]
    jornada_atual = None
    for item in resultados:
        if item["jornada"] != jornada_atual:
            jornada_atual = item["jornada"]
            linhas += [f"\n\n{'#'*70}", f"  {jornada_atual}",
                       f"  Nível: {item['nivel']}  |  Momento: {item['momento']}",
                       "#"*70]
        titulo_peca = item["peca"]
        if item.get("subtitulo"):
            titulo_peca += f" — {item['subtitulo']}"
        linhas += [f"\n{'='*50}", f"  {titulo_peca}", f"  Tema: {item['tema']}", "="*50]
        mensagem = item.get("mensagem", "[não gerada]")
        linhas.append(mensagem)
        linhas.append(f"\n[{len(mensagem)} caracteres]\n" + "-"*50)
    with open(caminho_saida, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))
    print(f"\n[OK] TXT salvo: {caminho_saida}")


# ============================================================================
# OPENAI
# ============================================================================

def configurar_openai() -> Optional[openai.OpenAI]:
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[ERRO] Chave OpenAI não encontrada: {CAMINHO_CHAVE_OPENAI}")
            return None
        with open(CAMINHO_CHAVE_OPENAI, "r") as f:
            api_key = f.read().strip()
        client = openai.OpenAI(api_key=api_key)
        client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": "Teste"}],
            max_tokens=5,
        )
        print("[OK] Cliente OpenAI configurado!")
        return client
    except Exception as e:
        print(f"[ERRO] OpenAI: {e}")
        return None


# ============================================================================
# FLUXO PRINCIPAL
# ============================================================================

def main():
    print("=" * 70)
    print("AGENTE WHATSAPP FGV")
    print("=" * 70)

    client = configurar_openai()
    if not client:
        return

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    resultados: List[Dict] = []
    gerados = 0
    erros = 0

    for jornada_cfg in JORNADAS:
        jornada_nome = jornada_cfg["jornada"]
        nivel        = jornada_cfg["nivel"]
        momento      = jornada_cfg["momento"]
        pasta        = jornada_cfg["pasta"]
        nota         = jornada_cfg.get("nota", "")

        print(f"\n{'='*70}")
        print(f"  {jornada_nome}  [{nivel} / {momento}]")
        if nota:
            print(f"  Nota: {nota}")
        print(f"{'='*70}")

        if not os.path.isdir(pasta):
            print(f"  [SKIP] Pasta não encontrada: {pasta}")
            continue

        for peca_cfg in jornada_cfg["pecas"]:
            peca_nome = peca_cfg["peca"]
            tema      = peca_cfg["tema"]
            chave     = peca_cfg["chave"]
            tipo      = peca_cfg["tipo"]

            print(f"\n  [PEÇA] {peca_nome}  (tema: {tema})")

            if tipo == "multiplo":
                arquivos = buscar_arquivos_multiplos(pasta, chave)
                if not arquivos:
                    print(f"    [SKIP] Nenhum arquivo com chave '{chave}' em {pasta}")
                    continue
                # Usar primeiro arquivo como contexto representativo
                caminho, nome_base = arquivos[0]
                print(f"    [INFO] Representativo: {os.path.basename(caminho)}")
                texto = extrair_texto_html(caminho)
                msg = gerar_mensagem(client, nivel, momento, tema, peca_nome,
                                     texto_email=texto,
                                     contexto_extra="Use %%Escola%% para nome da escola.")
                subtitulo = "Genérico com %%Escola%%"
            else:
                caminho = buscar_arquivo(pasta, chave)
                if not caminho:
                    print(f"    [SKIP] Arquivo não encontrado (chave: '{chave}') em {pasta}")
                    continue
                print(f"    [INFO] Arquivo: {os.path.basename(caminho)}")
                texto = extrair_texto_html(caminho)
                msg = gerar_mensagem(client, nivel, momento, tema, peca_nome,
                                     texto_email=texto)
                subtitulo = ""

            if msg:
                chars = len(msg)
                aviso = f"  ⚠ {chars} chars (acima de 450)" if chars > 450 else f"  {chars} chars"
                print(f"    [OK] Mensagem gerada.{aviso}")
                resultados.append({
                    "jornada":  jornada_nome,
                    "nivel":    nivel,
                    "momento":  momento,
                    "peca":     peca_nome,
                    "tema":     tema,
                    "subtitulo":subtitulo,
                    "mensagem": msg,
                })
                gerados += 1
            else:
                erros += 1

    # Salvar saída
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if DOCX_DISPONIVEL:
        caminho_saida = os.path.join(PASTA_SAIDA, f"WhatsApp_FGV_{timestamp}.docx")
        gerar_docx(resultados, caminho_saida)
    else:
        caminho_saida = os.path.join(PASTA_SAIDA, f"WhatsApp_FGV_{timestamp}.txt")
        gerar_txt(resultados, caminho_saida)

    print()
    print("=" * 70)
    print(f"CONCLUÍDO | Gerados: {gerados} | Erros: {erros}")
    print(f"Saída: {caminho_saida}")
    print("=" * 70)


if __name__ == "__main__":
    main()
