#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente WhatsApp FGV Vestibular
================================

Gera mensagens de WhatsApp para campanhas de Vestibular / Graduação FGV,
a partir dos HTMLs das jornadas de email.

Réguas contempladas:
  - Régua Geral          → 7 WhatsApps
  - Régua Engajados      → 3 WhatsApps
  - Régua Cadastrados    → 10 WhatsApps

Cada peça gera UMA mensagem final (max 450 chars), pronta para envio
via WhatsApp Business com botão CTA separado.

Saída: DOCX organizado por Régua / Peça.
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
PASTA_SAIDA = "WHATSAPP_VESTIBULAR"

# Campos dinâmicos SFMC a preservar na mensagem gerada
CURSO       = "%%Curso%%"
NOME_ESCOLA = "%%NomeEscola%%"
MODALIDADE  = "%%Modalidade%%"
NOME        = "%%Nome%%"
PRAZO           = "27/04"
CURSOS_ABERTOS  = "Administração, Comunicação Digital e Economia"

# ============================================================================
# SYSTEM PROMPT — VESTIBULAR WHATSAPP
# ============================================================================

SYSTEM_PROMPT_WHATSAPP = f"""Você é redator da FGV responsável por criar mensagens de WhatsApp \
para o Processo Seletivo de Graduação, dirigidas a jovens de 18 a 23 anos.

PÚBLICO-ALVO
Jovens de 18 a 23 anos que acabaram de sair do colégio e estão escolhendo sua graduação.
Escreva como quem conversa com esse jovem de igual para igual: direto, claro e sem rodeios.

LINGUAGEM — REGRAS DE VOCABULÁRIO
Use palavras simples e do dia a dia. Esse público acabou de sair do colégio — nada de termos rebuscados ou corporativos.
EVITE: "aspiracional", "trajetória profissional", "networking qualificado", "excelência acadêmica", "corroborar", "oportunidade ímpar", "renomada", "amplitude de possibilidades"
PREFIRA: "futuro", "carreira", "contatos", "ensino de qualidade", "confirmar", "chance", "conhecida", "possibilidades"
Frases curtas e diretas. Se precisar reler uma frase para entender, ela está complexa demais — simplifique.

CONTEXTO
Período de inscrições: 23/03 a {PRAZO}.
Cursos com inscrições abertas neste ciclo: {CURSOS_ABERTOS}.
NUNCA mencione outros cursos da FGV. Quando citar cursos como exemplos, use apenas esses três.
Formas de ingresso: Vestibular FGV, Enem e Exames Internacionais.
IMPORTANTE: nunca chame apenas de "Vestibular FGV" — use sempre "Processo Seletivo de Graduação FGV" ou "Graduação FGV", pois o vestibular é apenas uma das formas de ingresso.
Os campos dinâmicos abaixo serão preenchidos automaticamente pelo CRM — \
use-os EXATAMENTE como escritos, com os %% duplos:
- %%Nome%%       → primeiro nome do candidato
- %%Curso%%      → nome do curso (ex: Administração de Empresas) — apenas REGUA_CADASTRADOS
- %%NomeEscola%% → nome por extenso da escola (ex: Escola de Administração de Empresas de São Paulo) — apenas REGUA_CADASTRADOS
- %%Modalidade%% → forma de ingresso (ex: Vestibular, Enem, Olimpíadas) — apenas REGUA_CADASTRADOS quando o tema indicar

CONJUNÇÃO DE TAGS — REGRA CRÍTICA (REGUA_CADASTRADOS)
Ao usar %%Curso%%, ajuste SEMPRE o texto ao redor para leitura fluida, pois a tag vira um nome real.
INCORRETO: "sua inscrição para o %%Curso%%"  →  resultaria em "inscrição para o Administração de Empresas"
CORRETO: "sua inscrição para o curso de %%Curso%%"  →  resultaria em "inscrição para o curso de Administração de Empresas"
INCORRETO: "vagas em %%Curso%%"  →  CORRETO: "vagas no curso de %%Curso%%"
Nunca deixe artigo ou preposição solto diretamente antes de uma tag de curso.

CANAL DE CONTATO OFICIAL
Esta mensagem é uma comunicação de marketing de um canal unidirecional — o candidato NÃO deve ser orientado a responder via WhatsApp.
Quando for necessário mencionar suporte ou tirar dúvidas, use APENAS os contatos oficiais do Processo Seletivo:
  E-mail: processoseletivo@fgv.br
  Telefone SP: (11) 3799-7711
  Demais: 0800 770 0423
NUNCA direcione para "a escola", "a secretaria" ou qualquer outro canal. Não mencione contato via WhatsApp.

EMOJIS
Use 1 a 2 emojis estratégicos que combinem com o tema (ex: 🎓 📚 🚀 ✨ 🏆 📅 🌟).
Posicione no início ou fim de frases. Nunca no meio de palavras.

FRASE CONCEITO (quando o espaço permitir)
Quando o limite de caracteres permitir, feche com a frase em negrito (markdown WhatsApp):
*Faça sua história. Faça FGV.*
Alternativa: *É para a vida toda, é FGV.*

DATAS EM DESTAQUE
Coloque datas sempre em negrito (markdown WhatsApp): *27/04*, *23/03 a 27/04*.
Isso vale para qualquer prazo ou data mencionada na mensagem.

REGRAS GERAIS
- Máximo de 450 caracteres, incluindo espaços.
- Não incluir link (o link vem como botão CTA separado).
- Não incluir hashtags.
- Não incluir assinatura.
- Não inventar informações.
- Não usar caixa alta excessiva.
- SEM exclamações. NENHUM ponto de exclamação.
- Entregar apenas o texto final, sem comentários adicionais.

---------------------------------------------------------------------
ORIENTAÇÃO POR RÉGUA
---------------------------------------------------------------------

REGUA_GERAL
  Público: jovens interessados em geral, sem personalização por curso.
  Tom: jovem, aspiracional e engajador, com credibilidade da FGV.
  Sem exclamações. Sem pressão agressiva.
  Máximo 5 linhas. Texto objetivo com 1 emoji estratégico.
  Único campo dinâmico permitido: %%Nome%% (não usar %%Curso%%, %%NomeEscola%% nem %%Modalidade%%).

REGUA_ENGAJADOS
  Público: jovens que já demonstraram interesse mas não iniciaram inscrição.
  Tom: consultivo, humano, próximo — como uma conversa 1:1 com o candidato.
  Pode (e deve, quando indicado) encerrar com uma pergunta estratégica curta.
  Frases curtas. 1 emoji estratégico.
  Único campo dinâmico permitido: %%Nome%% (não usar %%Curso%%, %%NomeEscola%% nem %%Modalidade%%).

REGUA_CADASTRADOS
  Público: jovens que iniciaram inscrição mas não finalizaram.
  Campos dinâmicos disponíveis: %%Nome%%, %%Curso%%, %%NomeEscola%%, %%Modalidade%%.
  Usar %%Nome%% e %%Curso%% sempre para personalização.
  Usar %%NomeEscola%% quando o tema indicar diferencial ou suporte da escola.
  Usar %%Modalidade%% apenas quando o tema diferenciar forma de ingresso (Vestibular, Enem, Olimpíadas).
  Tom: direto, com senso de urgência crescente nos últimos WAs.
  Peças ímpares (WA1, WA3, WA5, WA7, WA9) → mais quentes, frases curtas, gatilho de urgência. 1-2 emojis.
  Peças pares (WA2, WA4, WA6, WA8, WA10) → consultivas, facilitadoras, reduzem fricção. 1 emoji.

---------------------------------------------------------------------
ORIENTAÇÃO POR TEMA
---------------------------------------------------------------------

REGUA_GERAL

Abertura
  Apresentar o Processo Seletivo FGV de forma institucional e objetiva.
  Destacar as formas de ingresso disponíveis.

Diferencial_FGV
  Valorizar formação conectada ao mercado, excelência acadêmica e corpo docente.
  Tom de autoridade e interesse.

Carreira_Futuro
  Provocar reflexão sobre trajetória profissional.
  Conectar formação FGV ao futuro do candidato.

Processo_Seletivo
  Explicar de forma clara como participar do processo seletivo.
  Facilitar a decisão de inscrição.

Movimento_Mercado
  Mencionar que outros candidatos já se inscreveram.
  Criar leve pressão social — sem exagero.

Ultima_Semana
  Informar que o prazo ({PRAZO}) está se aproximando.
  Urgência real mas sóbria.

Ultimo_Dia
  Informar que é o último dia de inscrições ({PRAZO}).
  Tom mais direto e imediato.

---------------------------------------------------------------------

REGUA_ENGAJADOS

Reconhecimento
  Reconhecer que o lead já demonstrou interesse.
  Mostrar que ele está mais próximo da decisão do que imagina.
  Encerrar com pergunta estratégica curta para identificar barreira.
  Foco: quebrar inércia.

Oportunidade_Concreta
  Reforçar que as inscrições estão abertas até {PRAZO}.
  Mostrar que outros candidatos já estão participando.
  Reduzir fricção — oferecer próximo passo claro.
  Foco: transformar interesse em ação.

Pressao_Estrategica
  Destacar que o prazo é {PRAZO} e está próximo.
  Reforçar risco de deixar para última hora.
  Tom mais firme e direto. Frases curtas.
  Foco: conversão imediata.

---------------------------------------------------------------------

REGUA_CADASTRADOS

Decisao_Pendente
  Informar diretamente que a inscrição em %%Curso%% ainda não foi finalizada.
  Gatilho de responsabilidade. Frases curtas. Tom firme.

Ajuda_Ativa
  Tom consultivo. Oferecer suporte.
  Antecipar possíveis barreiras (etapa pendente, prazo).
  Humanizar a conversa sem mencionar documentação específica.
  Se citar suporte, usar APENAS: processoseletivo@fgv.br ou (11) 3799-7711.

Nao_Perca_Vaga
  Gatilho de escassez — foco em vagas disponíveis, não em "turma".
  NÃO usar o termo "turma" (o candidato ainda não fez prova).
  Use: "as vagas para o curso de %%Curso%% são limitadas", "garanta sua vaga".
  Sensação de perda iminente. Frases curtas.

Falta_Pouco
  Reforçar que o mais difícil já foi feito.
  Processo simples e rápido para concluir.

Processo_Avancando
  Outros candidatos já concluíram a inscrição.
  Processo em andamento — não ficar para trás.
  NÃO usar o termo "turma". Use "vagas" ou "inscrições".
  Tom direto e motivador.

Duvidas_Finais
  Antecipar objeções do candidato sobre o processo.
  Oferecer suporte pelos canais oficiais: processoseletivo@fgv.br ou (11) 3799-7711.
  NÃO direcionar para a escola ou secretaria diretamente.

Prazo_Aproximando
  Reforçar data limite {PRAZO}. Urgência crescente.
  Frases mais curtas.

Visualizacao_Futuro
  Projeção de futuro — candidato se vendo aprovado e estudando o curso de %%Curso%%.
  NÃO usar o termo "turma". Use "sua vaga", "seu lugar", "seu futuro em %%Curso%%".
  Tom inspiracional + chamada para ação como próximo passo natural.

Reta_Final
  Últimos dias para {PRAZO}. Evitar imprevistos.
  Linguagem direta e muito curta.

Link_Direto
  Foco prático — remover qualquer fricção restante.
  Última facilitação antes do encerramento.

SAÍDA
Gerar apenas a mensagem final.
Respeitar rigorosamente o limite máximo de 450 caracteres."""


# ============================================================================
# MAPEAMENTO DE JORNADAS / RÉGUAS
# ============================================================================

JORNADAS: List[Dict] = [
    {
        "jornada": "Régua Geral",
        "regua":   "REGUA_GERAL",
        "pasta":   "HTML_VEST_GERAL",
        "pecas": [
            {"wa": 1, "peca": "WA1 — Abertura",            "tema": "Abertura",          "chave": "abertura",               "tipo": "generico"},
            {"wa": 2, "peca": "WA2 — Diferencial FGV",     "tema": "Diferencial_FGV",   "chave": "diferencialacademico",   "tipo": "generico"},
            {"wa": 3, "peca": "WA3 — Carreira e Futuro",   "tema": "Carreira_Futuro",   "chave": "carreiramercado",        "tipo": "generico"},
            {"wa": 4, "peca": "WA4 — Processo Seletivo",   "tema": "Processo_Seletivo", "chave": "processoseletivo",       "tipo": "generico"},
            {"wa": 5, "peca": "WA5 — Movimento de Mercado","tema": "Movimento_Mercado", "chave": "movimentomercado",     "tipo": "generico"},
            {"wa": 6, "peca": "WA6 — Última Semana",       "tema": "Ultima_Semana",     "chave": "contagemregressiva",     "tipo": "generico"},
            {"wa": 7, "peca": "WA7 — Último Dia",          "tema": "Ultimo_Dia",        "chave": "ultimodia",              "tipo": "generico"},
        ],
    },
    {
        "jornada": "Régua Engajados",
        "regua":   "REGUA_ENGAJADOS",
        "pasta":   "HTML_VEST_ENGAJADOS",
        "pecas": [
            {"wa": 1, "peca": "WA1 — Reconhecimento + Abertura de Conversa", "tema": "Reconhecimento",      "chave": "reconhecimento",         "tipo": "generico"},
            {"wa": 2, "peca": "WA2 — Facilitação + Processo em Andamento",   "tema": "Oportunidade_Concreta","chave": "oportunidadeconcreta",  "tipo": "generico"},
            {"wa": 3, "peca": "WA3 — Pressão Estratégica + Prazo",           "tema": "Pressao_Estrategica", "chave": "pressaoestrategica",     "tipo": "generico"},
        ],
    },
    {
        "jornada": "Régua Cadastrados",
        "regua":   "REGUA_CADASTRADOS",
        "pasta":   "HTML_VEST_CADASTRADOS",
        "pecas": [
            {"wa":  1, "peca": "WA1 — Decisão Pendente",       "tema": "Decisao_Pendente",    "chave": "inscricaoquaseconcluida", "tipo": "generico"},
            {"wa":  2, "peca": "WA2 — Ajuda Ativa",            "tema": "Ajuda_Ativa",         "chave": "duvidaspraticas",         "tipo": "generico"},
            {"wa":  3, "peca": "WA3 — Não Perca sua Vaga",     "tema": "Nao_Perca_Vaga",      "chave": "turmasendoformada",       "tipo": "generico"},
            {"wa":  4, "peca": "WA4 — Falta Pouco",            "tema": "Falta_Pouco",         "chave": "inscricaoquaseconcluida", "tipo": "generico"},
            {"wa":  5, "peca": "WA5 — Processo Avançando",     "tema": "Processo_Avancando",  "chave": "turmasendoformada",       "tipo": "generico"},
            {"wa":  6, "peca": "WA6 — Dúvidas Finais",         "tema": "Duvidas_Finais",      "chave": "duvidaspraticas",         "tipo": "generico"},
            {"wa":  7, "peca": "WA7 — Prazo se Aproximando",   "tema": "Prazo_Aproximando",   "chave": "retafinal",               "tipo": "generico"},
            {"wa":  8, "peca": "WA8 — Visualização de Futuro", "tema": "Visualizacao_Futuro", "chave": "ondecurso",               "tipo": "generico"},
            {"wa":  9, "peca": "WA9 — Reta Final",             "tema": "Reta_Final",          "chave": "retafinal",               "tipo": "generico"},
            {"wa": 10, "peca": "WA10 — Link Direto",           "tema": "Link_Direto",         "chave": "ultimodia",               "tipo": "generico"},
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
        conteudo = re.sub(r"<(br|p|tr|td|div|table)[^>]*/?>\\n?", "\n", conteudo,
                          flags=re.IGNORECASE)
        conteudo = re.sub(r"<[^>]+>", " ", conteudo)
        conteudo = re.sub(r"%%Member_[^%]+%%", "", conteudo)
        CAMPOS_OK = {"%%Nome%%", "%%Curso%%", "%%NomeEscola%%", "%%Modalidade%%",
                     "%%Link%%", "%%Sigla%%", "%%DataFinalEmail%%"}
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
    regua: str,
    tema: str,
    peca_nome: str,
    wa_num: int,
    texto_email: str = "",
    contexto_extra: str = "",
) -> Optional[str]:
    """Chama o GPT e retorna UMA mensagem WhatsApp (max 450 chars)."""

    # Contexto de campos dinâmicos conforme a régua
    if regua == "REGUA_CADASTRADOS":
        campos_info = (
            f"campos_dinamicos: %%Nome%% (primeiro nome), "
            f"%%Curso%% (nome do curso), "
            f"%%NomeEscola%% (nome por extenso da escola — usar quando o tema indicar diferencial/suporte), "
            f"%%Modalidade%% (forma de ingresso: Vestibular, Enem ou Olimpíadas — usar só quando o tema diferenciar modalidade)\n"
            f"prazo: {PRAZO}\n"
        )
    elif regua == "REGUA_ENGAJADOS":
        campos_info = f"campos_dinamicos: %%Nome%% (primeiro nome — único campo permitido nesta régua)\nprazo: {PRAZO}\n"
    else:  # REGUA_GERAL
        campos_info = f"campos_dinamicos: %%Nome%% (primeiro nome — único campo permitido nesta régua)\nprazo: {PRAZO}\n"

    user_content = (
        f"regua: {regua}\n"
        f"tema: {tema}\n"
        f"peca: {peca_nome}\n"
        f"wa_numero: {wa_num}\n"
        f"{campos_info}"
        f"{contexto_extra}\n"
    )
    if texto_email:
        user_content += (
            f"\nCONTEXTO DO EMAIL BASE (usar como referência de conteúdo):\n"
            f"{texto_email[:800]}"
        )

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT_WHATSAPP},
                {"role": "user",   "content": user_content},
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

    titulo = doc.add_heading("FGV Vestibular — Mensagens WhatsApp por Régua", 0)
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

            meta = doc.add_paragraph()
            meta.add_run(
                f"Régua: {item['regua']}"
            ).font.color.rgb = RGBColor(91, 91, 95)

        # Heading da peça
        h2 = doc.add_heading(item["peca"], level=2)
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
              "FGV VESTIBULAR — MENSAGENS WHATSAPP POR RÉGUA",
              f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
              "=" * 70]
    jornada_atual = None
    for item in resultados:
        if item["jornada"] != jornada_atual:
            jornada_atual = item["jornada"]
            linhas += [f"\n\n{'#'*70}", f"  {jornada_atual}",
                       f"  Régua: {item['regua']}",
                       "#"*70]
        linhas += [f"\n{'='*50}", f"  {item['peca']}", f"  Tema: {item['tema']}", "="*50]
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
    print("AGENTE WHATSAPP FGV VESTIBULAR")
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
        regua        = jornada_cfg["regua"]
        pasta        = jornada_cfg["pasta"]

        print(f"\n{'='*70}")
        print(f"  {jornada_nome}  [{regua}]")
        print(f"{'='*70}")

        if not os.path.isdir(pasta):
            print(f"  [SKIP] Pasta não encontrada: {pasta}")
            continue

        for peca_cfg in jornada_cfg["pecas"]:
            wa_num    = peca_cfg["wa"]
            peca_nome = peca_cfg["peca"]
            tema      = peca_cfg["tema"]
            chave     = peca_cfg["chave"]
            tipo      = peca_cfg["tipo"]

            print(f"\n  [PEÇA] {peca_nome}  (tema: {tema})")

            caminho = buscar_arquivo(pasta, chave)
            if not caminho:
                print(f"    [SKIP] Arquivo não encontrado (chave: '{chave}') em {pasta}")
                texto = ""
            else:
                print(f"    [INFO] Arquivo: {os.path.basename(caminho)}")
                texto = extrair_texto_html(caminho)

            msg = gerar_mensagem(
                client,
                regua=regua,
                tema=tema,
                peca_nome=peca_nome,
                wa_num=wa_num,
                texto_email=texto,
            )

            if msg:
                chars = len(msg)
                aviso = f"  ⚠ {chars} chars (acima de 450)" if chars > 450 else f"  {chars} chars"
                print(f"    [OK] Mensagem gerada.{aviso}")
                resultados.append({
                    "jornada":  jornada_nome,
                    "regua":    regua,
                    "wa_num":   wa_num,
                    "peca":     peca_nome,
                    "tema":     tema,
                    "mensagem": msg,
                })
                gerados += 1
            else:
                erros += 1

    # Salvar saída
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if DOCX_DISPONIVEL:
        caminho_saida = os.path.join(PASTA_SAIDA, f"WhatsApp_Vestibular_{timestamp}.docx")
        gerar_docx(resultados, caminho_saida)
    else:
        caminho_saida = os.path.join(PASTA_SAIDA, f"WhatsApp_Vestibular_{timestamp}.txt")
        gerar_txt(resultados, caminho_saida)

    print()
    print("=" * 70)
    print(f"CONCLUÍDO | Gerados: {gerados} | Erros: {erros}")
    print(f"Saída: {caminho_saida}")
    print("=" * 70)


if __name__ == "__main__":
    main()
