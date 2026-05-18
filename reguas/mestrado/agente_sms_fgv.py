#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente SMS FGV
====================

Gera mensagens institucionais curtas de SMS para campanhas de Mestrado e
Doutorado da FGV, a partir dos HTMLs das jornadas de email.

Cada peça gera UMA mensagem final. Limites rígidos de 160 caracteres totais.

Formato final:
FGV: {texto_gerado_sem_acentos} (p/ sair envie ENCERRAR)

160 - 30 = 130 caracteres úteis.
LinkSMS ocupa 21 caracteres. -> Restam 109 caracteres úteis de texto.

Saída: DOCX e TXT.
"""

import os
import re
import sys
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
PASTA_SAIDA = "SMS_FGV"

# Subpastas de saída para Engajados (Nivel 2)
PASTA_N2_M1 = "N2_MOMENTO1"
PASTA_N2_M3 = "N2_MOMENTO3"

# Constantes de Formatação do SMS
CABECALHO_SMS = "FGV: "
RODAPE_SMS = " (p/ sair envie ENCERRAR)"
# Mock de link para contabilização de 21 caracteres reais
LINK_MOCK = "go.fgv.br/5XOk95s79Do"

# ============================================================================
# SYSTEM PROMPT — INSTITUCIONAL FGV SMS
# ============================================================================

SYSTEM_PROMPT_SMS = f"""Voce e um redator de performance responsavel por gerar mensagens de SMS ultracurtas e precisas para campanhas de Mestrado e Doutorado da FGV, baseadas nos contextos informados.

OBJETIVO DA TAREFA:
Converter ou resumir a mensagem de email fornecida em um UNICO bloco de texto de SMS (o "miolo" da mensagem), indo direto ao call-to-action ou alerta principal.

!!! REGRAS DE OURO (TOLERANCIA ZERO): !!!
1. COMPRIMENTO EXTREMO:
   - O cabecalho "FGV: " (5 chars) e o rodape " (p/ sair envie ENCERRAR)" (25 chars) ja consomem 30 chars dos 160 totais. Sobram 130 chars p/ o miolo.
   - A tag %%LinkSMS%% CONTA COMO 21 CARACTERES na contagem (ela sera substituida por um link encurtado de 21 chars).
   - Portanto, se voce usar %%LinkSMS%%, sobram no maximo 109 caracteres de texto livre (130 - 21 = 109).
   - NUNCA ultrapasse esse limite. Conte cuidadosamente.
2. SEM VARIAVEIS EXTERNAS: NAO utilize variaveis como %%Programa%%, %%Curso%%, %%Escola%% ou %%DataFinalEmail%%. Apenas fale de forma generica (ex: "seu mestrado", "as inscricoes").
3. USE APENAS: A unica tag dinamica permitida (e quase sempre mandatoria) e `%%LinkSMS%%`.
4. ABREVIACOES PERMITIDAS: Use abreviacoes padrao como "p/" = para, "vc" = voce, "18h" = 18 horas para poupar caracteres.
5. SEM ACENTOS: Voce nao precisa gerar acentos, o script removera cedilha "c", "ao" em vez de "ao", etc.
6. RETORNO LIMPO: NUNCA crie introducoes como 'Aqui esta seu SMS:'. Devolva SOMENTE o texto contendo a call-to-action. NAO adicione o cabecalho 'FGV: ' nem o rodape '(p/ sair envie ENCERRAR)', nos faremos isso!

Exemplo de saida de sucesso 1:
Inscricoes p/ Mestrado FGV na reta final! Garanta sua vaga em: %%LinkSMS%%

Exemplo de saida de sucesso 2:
Ultima semana de inscricoes p/ Doutorado FGV. Venha preparar seu futuro conosco: %%LinkSMS%%

(Seja breve! Lembre-se: texto livre = 109 chars no maximo quando usar o link)"""

# ============================================================================
# FUNÇÕES DE TEXTO E HIGIENIZAÇÃO
# ============================================================================

def remover_acentos(texto: str) -> str:
    """
    Remove acentos, cedilhas e caracteres especiais convertendo para ASCII.
    """
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ASCII", "ignore").decode("ASCII")
    return texto


def processar_sms_final(mensagem_bruta: str) -> Tuple[str, int, str]:
    """
    Aplica as regras de sufixos, formatação, remoção de acentos.
    Retorna o texto renderizado, seu tamanho final calculando o LINK genérico, 
    e o aviso se ultrapassou as regras de SMS.
    """
    # 1) Remoção de acentos e limpezas
    msg = remover_acentos(mensagem_bruta).strip()
    
    # Vamos garantir que a IA não retornou acidentalmente com o Cabecalho/Rodape
    msg = re.sub(r"^FGV:\s*", "", msg, flags=re.IGNORECASE)
    msg = msg.replace("(p/ sair envie ENCERRAR)", "").strip()
    
    # 2) Montagem da mensagem inteira
    sms_completo = f"{CABECALHO_SMS}{msg}{RODAPE_SMS}"
    
    # 3) Cálculo de tamanho projetado
    sms_simulado = sms_completo.replace("%%LinkSMS%%", LINK_MOCK)
    tamanho = len(sms_simulado)
    
    aviso = ""
    if tamanho > 160:
        aviso = f"[⚠ {tamanho}/160 chars! ESTOUROU O LIMITE]"
    else:
        aviso = f"[{tamanho}/160 chars]"
        
    return sms_completo, tamanho, aviso

# ============================================================================
# MAPEAMENTO DE JORNADAS (herdado da régua, adequando taxonomia de saída)
# ============================================================================

JORNADAS: List[Dict] = [
    {
        "jornada": "Nível 2 — Engajados — Momento 1",
        "nivel": "N2_ENGAJADO",
        "momento": "M1",
        "pasta": "HTML_MOMENTO1_ENGAJADOS",
        "pasta_sms": PASTA_N2_M1,
        "pecas": [
            {"peca": "Abertura",          "tema": "Abertura",          "chave": "abertura",      "tax_s": "MU_M1-Todos_2026_26331_ABERTURA_Engajados_SMS", "tipo": "generico"},
            {"peca": "Reforço de Marca",  "tema": "Reforco_Marca",     "chave": "reforco-marca", "tax_s": "MU_M1-Todos_2026_26331_REFORCO-MARCA_Engajados_SMS", "tipo": "generico"},
            {"peca": "Excelência FGV",    "tema": "Excelencia",        "chave": "excelencia",    "tax_s": "MU_M1-Todos_2026_26331_EXCELENCIA_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial EAESP",           "tema": "Diferencial_Escola", "chave": "diferencial-eaesp",          "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-EAESP_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial EESP",            "tema": "Diferencial_Escola", "chave": "diferencial-eesp",           "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-EESP_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial Direito SP",      "tema": "Diferencial_Escola", "chave": "diferencial-direito-sp",     "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-DIREITO-SP_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial RI",              "tema": "Diferencial_Escola", "chave": "diferencial-ri",             "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-RI_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial EPPGE",           "tema": "Diferencial_Escola", "chave": "diferencial-eppge",          "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-EPPGE_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial EBAPE",           "tema": "Diferencial_Escola", "chave": "diferencial-ebape",          "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-EBAPE_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial EPGE",            "tema": "Diferencial_Escola", "chave": "diferencial-epge",           "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-EPGE_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial Direito Rio",     "tema": "Diferencial_Escola", "chave": "diferencial-direito-rio",    "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-DIREITO-RIO_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial EMAP",            "tema": "Diferencial_Escola", "chave": "diferencial-emap",           "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-EMAP_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial CPDOC",           "tema": "Diferencial_Escola", "chave": "diferencial-cpdoc",          "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-CPDOC_Engajados_SMS", "tipo": "generico"},
            {"peca": "Diferencial Comunicação Rio", "tema": "Diferencial_Escola", "chave": "diferencial-comunicacao-rio", "tax_s": "MU_M1-Todos_2026_26331_DIFERENCIAL-COMUNICACAO-RIO_Engajados_SMS", "tipo": "generico"},
            {"peca": "Encantamento",      "tema": "Encantamento",      "chave": "encantamento",  "tax_s": "MU_M1-Todos_2026_26331_ENCANTAMENTO_Engajados_SMS", "tipo": "generico"},
        ],
    },
    {
        "jornada": "Nível 2 — Engajados — Momento 3",
        "nivel": "N2_ENGAJADO",
        "momento": "M3",
        "pasta": "HTML_MOMENTO3_ENGAJADOS",
        "pasta_sms": PASTA_N2_M3,
        "pecas": [
            {"peca": "Últimas Semanas",   "tema": "Ultimas_Semanas",   "chave": "ultimas-semanas","tax_s": "MU_M3-Todos_2026_26331_ULTIMAS-SEMANAS_Engajados_SMS","tipo": "generico"},
            {"peca": "Seu Futuro na FGV", "tema": "Seu_Futuro_na_FGV", "chave": "seu-futuro",    "tax_s": "MU_M3-Todos_2026_26331_SEU-FUTURO_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola EAESP",            "tema": "Escola_FGV", "chave": "escola-eaesp",          "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-EAESP_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola EESP",             "tema": "Escola_FGV", "chave": "escola-eesp",           "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-EESP_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola Direito SP",       "tema": "Escola_FGV", "chave": "escola-direito-sp",     "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-DIREITO-SP_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola RI",               "tema": "Escola_FGV", "chave": "escola-ri",             "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-RI_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola EPPGE",            "tema": "Escola_FGV", "chave": "escola-eppge",          "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-EPPGE_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola EBAPE",            "tema": "Escola_FGV", "chave": "escola-ebape",          "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-EBAPE_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola EPGE",             "tema": "Escola_FGV", "chave": "escola-epge",           "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-EPGE_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola EMAP",             "tema": "Escola_FGV", "chave": "escola-emap",           "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-EMAP_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola Direito Rio",      "tema": "Escola_FGV", "chave": "escola-direito-rio",    "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-DIREITO-RIO_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola Comunicação Rio",  "tema": "Escola_FGV", "chave": "escola-comunicacao-rio", "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-COMUNICACAO-RIO_Engajados_SMS", "tipo": "generico"},
            {"peca": "Escola CPDOC",            "tema": "Escola_FGV", "chave": "escola-cpdoc",          "tax_s": "MU_M3-Todos_2026_26331_ESCOLA-CPDOC_Engajados_SMS", "tipo": "generico"},
            {"peca": "Sua Chance",        "tema": "Sua_Chance",        "chave": "sua-chance",    "tax_s": "MU_M3-Todos_2026_26331_SUA-CHANCE_Engajados_SMS", "tipo": "generico"},
            {"peca": "Última Semana",     "tema": "Ultima_Semana",     "chave": "ultima-semana", "tax_s": "MU_M3-Todos_2026_26331_ULTIMA-SEMANA_Engajados_SMS", "tipo": "generico"},
            {"peca": "Últimos Dias",      "tema": "Ultimos_Dias",      "chave": "ultimos-dias",  "tax_s": "MU_M3-Todos_2026_26331_ULTIMOS-DIAS_Engajados_SMS",  "tipo": "generico"},
            {"peca": "Último Dia",        "tema": "Ultimo_Dia",        "chave": "ultimo-dia",    "tax_s": "MU_M3-Todos_2026_26331_ULTIMO-DIA_Engajados_SMS",    "tipo": "generico"},
        ],
    },
    {
        "jornada": "Nível 3 — Cadastrados — Momento 1",
        "nivel": "N3_CADASTRADO",
        "momento": "M1",
        "pasta": "HTML_MOMENTO1_CADASTRADOS",
        "pasta_sms": PASTA_SAIDA,
        "pecas": [
            {"peca": "Conclua sua Inscrição",    "tema": "Conclua_Inscricao", "chave": "conclua",      "tax_s": "MU_M1-Todos_2026_26331_CONCLUA-INSCRICAO_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Reforço de Marca",         "tema": "Diferenciais",      "chave": "reforco",      "tax_s": "MU_M1-Todos_2026_26331_REFORCO-MARCA_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Excelência FGV",           "tema": "Encantamento",      "chave": "excelencia",   "tax_s": "MU_M1-Todos_2026_26331_EXCELENCIA_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Encantamento",             "tema": "Encantamento",      "chave": "encantamento", "tax_s": "MU_M1-Todos_2026_26331_ENCANTAMENTO_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Approach de Vendas",       "tema": "Conclua_Inscricao", "chave": "approach",     "tax_s": "MU_M1-Todos_2026_26331_APPROACH_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Chamada para Atendimento", "tema": "Conclua_Inscricao", "chave": "chamada",      "tax_s": "MU_M1-Todos_2026_26331_CHAMADA-ATENDIMENTO_Cadastrados_SMS", "tipo": "generico"},
        ],
    },
    {
        "jornada": "Nível 3 — Cadastrados — Momento 3",
        "nivel": "N3_CADASTRADO",
        "momento": "M3",
        "pasta": "HTML_MOMENTO3_CADASTRADOS",
        "pasta_sms": PASTA_SAIDA,
        "pecas": [
            {"peca": "Últimas Semanas",          "tema": "Ultimas_Semanas",   "chave": "ultimas-semanas","tax_s": "MU_M3-Todos_2026_26331_ULTIMAS-SEMANAS_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Seu Futuro na FGV",        "tema": "Seu_Futuro_na_FGV", "chave": "seu-futuro",    "tax_s": "MU_M3-Todos_2026_26331_SEU-FUTURO_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Sua Chance",               "tema": "Ultimas_Semanas",   "chave": "sua-chance",    "tax_s": "MU_M3-Todos_2026_26331_SUA-CHANCE_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Última Semana",            "tema": "Ultima_Semana",     "chave": "ultima-semana", "tax_s": "MU_M3-Todos_2026_26331_ULTIMA-SEMANA_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Últimos Dias",             "tema": "Ultimos_Dias",      "chave": "ultimos-dias",  "tax_s": "MU_M3-Todos_2026_26331_ULTIMOS-DIAS_Cadastrados_SMS", "tipo": "generico"},
            {"peca": "Último Dia",               "tema": "Ultimo_Dia",        "chave": "ultimo-dia",    "tax_s": "MU_M3-Todos_2026_26331_ULTIMO-DIA_Cadastrados_SMS", "tipo": "generico"},
        ],
    },
]


# ============================================================================
# UTILITÁRIOS HTML → TEXTO
# ============================================================================

def extrair_texto_html(caminho: str) -> str:
    """Extrai texto do HTML via regex."""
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
        # Nenhuma variavel além do aceitavel será filtrada pois nao prevemos uso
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
# GERAÇÃO VIA OPENAI
# ============================================================================

def gerar_mensagem_sms(
    client: openai.OpenAI,
    nivel: str,
    momento: str,
    tema: str,
    peca_nome: str,
    taxonomia: str,
    texto_email: str = "",
) -> Optional[str]:
    """Chama o GPT e retorna o MIOLO bruto da mensagem SMS."""

    user_content = (
        f"nivel: {nivel}\n"
        f"momento: {momento}\n"
        f"tema: {tema}\n"
        f"peca: {peca_nome}\n"
        f"taxonomia_campanha: {taxonomia}\n"
    )
    if texto_email:
        user_content += f"\nCONTEXTO DO EMAIL (usar para basear seu curtíssimo SMS):\n{texto_email[:800]}"

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT_SMS},
                {"role": "user", "content": user_content},
            ],
            temperature=0.3,
            max_tokens=200,
        )
        mensagem = resp.choices[0].message.content.strip()
        # Retirar aspas caso o GPT decida colocá-las
        mensagem = mensagem.strip('"').strip("'")
        return mensagem
    except Exception as e:
        print(f"  [ERRO] OpenAI: {e}")
        return None


# ============================================================================
# DOCX
# ============================================================================

def gerar_docx(resultados: List[Dict], caminho_saida: str):
    doc = Document()

    titulo = doc.add_heading("FGV — SMS por Jornada", 0)
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("Lembre-se do máximo absoluto de 160 caracteres totais do SMS!")

    jornada_atual = None
    for item in resultados:
        if item["jornada"] != jornada_atual:
            jornada_atual = item["jornada"]
            doc.add_page_break()
            h = doc.add_heading(jornada_atual, level=1)
            h.runs[0].font.color.rgb = RGBColor(0, 45, 75)

            meta = doc.add_paragraph()
            meta.add_run(f"Nível: {item['nivel']}   |   Momento: {item['momento']}"
                         ).font.color.rgb = RGBColor(91, 91, 95)

        titulo_peca = item["peca"]
        if item.get("subtitulo"):
            titulo_peca += f"  —  {item['subtitulo']}"
        h2 = doc.add_heading(titulo_peca, level=2)
        h2.runs[0].font.color.rgb = RGBColor(0, 45, 77)

        tax_p = doc.add_paragraph()
        tax_p.add_run(f"Taxonomia: {item['taxonomia']}").bold = True 
        
        tema_p = doc.add_paragraph()
        tema_p.add_run(f"Tema Base: {item['tema']}")

        # Mensagem gerada
        mensagem = item.get("mensagem_sms", "[não gerada]")
        tamanho = item.get("tamanho_projetado", 0)
        
        msg_p = doc.add_paragraph()
        run = msg_p.add_run(mensagem)
        run.font.size = Pt(11)
        
        # Colorir em vermelho se ultrapassar 160 chars totais
        if tamanho > 160:
            run.font.color.rgb = RGBColor(180, 0, 0)
        else:
            run.font.color.rgb = RGBColor(0, 100, 0) # Verde escuro para OK

        # Contador
        c_p = doc.add_paragraph()
        aviso_texto = f"Revisão ({tamanho} char): {item['aviso']}"
        c_run = c_p.add_run(aviso_texto)
        c_run.font.size = Pt(9)
        if tamanho > 160:
            c_run.font.color.rgb = RGBColor(180, 0, 0)
            c_run.bold = True
        else:
            c_run.font.color.rgb = RGBColor(91, 91, 95)

        doc.add_paragraph("─" * 55)

    doc.save(caminho_saida)
    print(f"\n[OK] DOCX salvo: {caminho_saida}")


def gerar_txt(resultados: List[Dict], caminho_saida: str):
    linhas = ["=" * 70,
              "FGV — SMS POR JORNADA",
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
        linhas += [f"\n{'='*50}", f"  {titulo_peca}"]
        linhas += [f"  Taxonomia: {item['taxonomia']}"]
        linhas += [f"  Tema: {item['tema']}", "="*50]
        
        mensagem = item.get("mensagem_sms", "[não gerada]")
        linhas.append(mensagem)
        linhas.append(f"\n[{item['tamanho_projetado']} caracteres] {item['aviso']}\n" + "-"*50)
        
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
# SFMC UPLOAD
# ============================================================================

def upload_sms_para_sfmc(resultados: List[Dict]) -> Dict:
    """Faz o upload dos assets SMS gerados para o Content Builder da SFMC.
    Retorna um dict com listas de sucesso e erro para o relatorio final."""
    log = {"enviados": [], "erros_upload": []}
    try:
        from sfmc_service import SalesforceMarketingCloudService
        sfmc = SalesforceMarketingCloudService()
        test_result = sfmc.test_connection()
        if not test_result.get('success'):
            msg = test_result.get('message', 'Erro de conexao')
            print(f"[ERRO SFMC] {msg}")
            log["erros_upload"].append({"nome": "CONEXAO", "motivo": msg})
            return log
            
        print("\n[OK] Conectado ao SFMC. Iniciando upload de SMS e HTML Proxy...")
        
        # Mapear e criar as pastas de destino com base nas constantes
        pastas_sfmc = {}
        for nome_pasta_local in JORNADAS:
            psms = nome_pasta_local.get("pasta_sms")
            if psms and psms not in pastas_sfmc:
                # Exemplo: N2_MOMENTO1 -> MU > MU 2026 > Nivel 2 > SMS > MOMENTO 1
                if psms == PASTA_N2_M1:
                    caminho_sfmc = ["MU", "MU 2026", "Nivel 2", "SMS", "MOMENTO 1"]
                elif psms == PASTA_N2_M3:
                    caminho_sfmc = ["MU", "MU 2026", "Nivel 2", "SMS", "MOMENTO 3"]
                else:
                    caminho_sfmc = ["MU", "MU 2026", "SMS"] # Default antigo
                
                f_id = sfmc.get_or_create_folder_path(caminho_sfmc)
                if f_id:
                    pastas_sfmc[psms] = f_id
                else:
                    print(f"[ERRO SFMC] Nao foi possivel encontrar/criar a pasta {caminho_sfmc}")

        for item in resultados:
            if "mensagem_sms" not in item or item.get("mensagem_sms") == "[não gerada]":
                continue
                
            nome_asset = item["taxonomia"]
            texto_sms = item["mensagem_sms"]
            pasta_sms = item.get("pasta_sms", PASTA_SAIDA)
            folder_id = pastas_sfmc.get(pasta_sms)
            
            if not folder_id:
                print(f"  [ERRO] Sem folder_id para pasta {pasta_sms}")
                continue

            # 1. Upload do Asset nativo de SMS jsonmessage
            print(f"  Subindo SMS : {nome_asset}...", end=" ")
            res_sms = sfmc.upload_sms(
                nome=nome_asset,
                message_content=texto_sms,
                folder_id=folder_id,
                description=f"SMS Gerado - Momento: {item.get('momento', '')} - {item.get('nivel', '')}"
            )
            if res_sms.get('success'):
                asset_id = res_sms.get('asset_id')
                print(f"OK (ID: {asset_id})")
                log["enviados"].append({"nome": nome_asset, "asset_id": asset_id})
            else:
                motivo = res_sms.get('error', 'Erro desconhecido')
                print(f"ERRO: {motivo}")
                log["erros_upload"].append({"nome": nome_asset, "motivo": motivo})

    except ImportError:
        log["erros_upload"].append({"nome": "IMPORT", "motivo": "sfmc_service.py nao encontrado"})
        print("[ERRO SFMC] Nao foi possivel importar sfmc_service.py")
    except Exception as e:
        log["erros_upload"].append({"nome": "EXCEPTION", "motivo": str(e)})
        print(f"[ERRO SFMC] Exception: {e}")
    
    return log

# ============================================================================
# FLUXO PRINCIPAL
# ============================================================================

def main():
    print("=" * 70)
    print("AGENTE SMS FGV")
    print("=" * 70)

    client = configurar_openai()
    if not client:
        return

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    os.makedirs(PASTA_N2_M1, exist_ok=True)
    os.makedirs(PASTA_N2_M3, exist_ok=True)
    resultados: List[Dict] = []
    gerados = 0
    erros = 0

    for jornada_cfg in JORNADAS:
        jornada_nome = jornada_cfg["jornada"]
        nivel        = jornada_cfg["nivel"]
        momento      = jornada_cfg["momento"]
        pasta        = jornada_cfg["pasta"]
        pasta_sms    = jornada_cfg.get("pasta_sms", PASTA_SAIDA)

        print(f"\n{'='*70}")
        print(f"  {jornada_nome}  [{nivel} / {momento}]")
        print(f"{'='*70}")

        if not os.path.isdir(pasta):
            print(f"  [SKIP] Pasta não encontrada: {pasta}")
            continue

        for peca_cfg in jornada_cfg["pecas"]:
            peca_nome = peca_cfg["peca"]
            tema      = peca_cfg["tema"]
            chave     = peca_cfg["chave"]
            tipo      = peca_cfg["tipo"]
            taxonomia = peca_cfg.get("tax_s", "SEM_TAXONOMIA_DEFINIDA")

            print(f"\n  [PEÇA] {peca_nome}  (tema: {tema})")
            
            # Vamos unificar múltiplos como no Whatsapp se existir
            arquivos: List[Tuple[str, str]] = []
            if tipo == "multiplo":
                arquivos = buscar_arquivos_multiplos(pasta, chave)
            else:
                camingos = buscar_arquivo(pasta, chave)
                if camingos:
                    arquivos = [(camingos, "")]

            if not arquivos:
                print(f"    [SKIP] Nenhum arquivo com chave '{chave}' em {pasta}")
                continue
                
            caminho, _ = arquivos[0]
            print(f"    [INFO] Arquivo analisado: {os.path.basename(caminho)}")
            texto = extrair_texto_html(caminho)
            
            msg_bruta = gerar_mensagem_sms(client, nivel, momento, tema, peca_nome, taxonomia, texto_email=texto)

            if msg_bruta:
                msg_final, tamanho, aviso = processar_sms_final(msg_bruta)
                print(f"    [OK] SMS: {aviso}")
                resultados.append({
                    "jornada":  jornada_nome,
                    "nivel":    nivel,
                    "momento":  momento,
                    "peca":     peca_nome,
                    "taxonomia":taxonomia,
                    "tema":     tema,
                    "subtitulo":"",
                    "mensagem_sms": msg_final,
                    "tamanho_projetado": tamanho,
                    "aviso": aviso,
                    "pasta_sms": pasta_sms,
                })
                gerados += 1
            else:
                erros += 1

    # Salvar saída (1 arquivo por SMS, em pasta específica da jornada)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    for item in resultados:
        if item.get("mensagem_sms"):
            # Para evitar erros de caracteres no nome do arquivo
            nome_arq = re.sub(r'[^A-Za-z0-9_\-\.]', '_', item["taxonomia"])
            pasta_destino = item.get("pasta_sms", PASTA_SAIDA)
            caminho_ind = os.path.join(pasta_destino, f"{nome_arq}.txt")
            with open(caminho_ind, "w", encoding="utf-8") as f:
                f.write(item["mensagem_sms"])
    
    # Define saida apenas como indicativo visual pro final
    caminho_saida = f"{PASTA_N2_M1}, {PASTA_N2_M3}, {PASTA_SAIDA} (multiplos arquivos .txt criados)"

    print()
    print("=" * 70)
    print(f"CONCLUIDO | Gerados: {gerados} | Erros geracao: {erros}")
    print(f"Saida: {caminho_saida}")
    print("=" * 70)

    # ---- Upload SFMC (opcional) ----
    log_upload = None
    fazer_upload = "--upload" in sys.argv
    if fazer_upload:
        print("\n" + "=" * 70)
        print("MODO DE UPLOAD ATIVADO")
        print("=" * 70)
        log_upload = upload_sms_para_sfmc(resultados)

    # ================================================================
    # RELATORIO FINAL CONSOLIDADO
    # ================================================================
    print("\n")
    print("#" * 70)
    print("#  RELATORIO FINAL")
    print("#" * 70)

    # --- Bloco 1: Geracao ---
    print("\n" + "-" * 70)
    print("  GERACAO DE SMS")
    print("-" * 70)
    print(f"  Total de pecas geradas com sucesso: {gerados}")
    print(f"  Total de erros na geracao (OpenAI): {erros}")
    print(f"  Arquivo de saida: {caminho_saida}")

    if resultados:
        print("\n  Pecas geradas:")
        for i, item in enumerate(resultados, 1):
            flag = "ESTOURO" if item["tamanho_projetado"] > 160 else "OK"
            print(f"    {i:2d}. [{flag:7s}] {item['taxonomia']}")
            print(f"        {item['aviso']}")
            print(f"        Texto: {item['mensagem_sms'][:80]}..." if len(item.get('mensagem_sms','')) > 80 else f"        Texto: {item.get('mensagem_sms','')}")
    else:
        print("\n  (Nenhuma peca foi gerada)")

    # --- Bloco 2: Upload SFMC ---
    if fazer_upload and log_upload:
        print("\n" + "-" * 70)
        print("  UPLOAD SFMC (Content Builder > MU > MU 2026 > SMS)")
        print("-" * 70)

        enviados = log_upload.get("enviados", [])
        erros_up = log_upload.get("erros_upload", [])

        print(f"  SMS Enviados : {len(enviados)}")
        print(f"  SMS Erros    : {len(erros_up)}")

        if enviados:
            print("\n  Enviados:")
            for i, e in enumerate(enviados, 1):
                print(f"    {i:2d}. {e['nome']}  (Asset SMS ID: {e['asset_id']})")

        if erros_up:
            print("\n  Erros SMS:")
            for i, e in enumerate(erros_up, 1):
                print(f"    {i:2d}. {e['nome']} - Motivo: {e['motivo']}")
    elif fazer_upload:
        print("\n  (Upload solicitado mas nenhum log foi retornado)")

    print("\n" + "#" * 70)
    print("#  FIM")
    print("#" * 70)


if __name__ == "__main__":
    main()
