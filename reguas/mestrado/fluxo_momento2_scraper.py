#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fluxo Momento 2 — Nivel 2 (Engajados) e Nivel 3 (Cadastrados)
================================================================

Este script foi inteiramente reescrito e otimizado para não utilizar
nenhum HTML pré-existente (base de cache).
Cada processamento usa Web Scraping para analisar a página oficial do
programa, cruza os dados extraídos das páginas e monta HTMLs nativos
do zero com rodapés SFMC, Quadros estendidos para MPGC e 
imagens do header específicos do respectivo curso.
"""

import os
import re
import sys
import time
import unicodedata
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests
from bs4 import BeautifulSoup
import openai
import ssl
import urllib3
from requests.adapters import HTTPAdapter
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class _TLSAdapter(HTTPAdapter):
    """Adapter que contorna SSL handshake failure dos sites FGV."""
    def init_poolmanager(self, *args, **kwargs):
        ctx = ssl.create_default_context()
        ctx.set_ciphers("DEFAULT")
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.options |= 0x4  # OP_LEGACY_SERVER_CONNECT
        kwargs["ssl_context"] = ctx
        super().init_poolmanager(*args, **kwargs)

_http_session = requests.Session()
_http_session.mount("https://", _TLSAdapter())

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

# ============================================================================
# CONSTANTS & CONFIGURATIONS
# ============================================================================

PLANILHA = "Banco_de_videos_e_thumbs_Mestradao.xlsx"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"
PASTA_N2 = "N2_MOMENTO2"
PASTA_N3 = "N3_MOMENTO2"

HEADER_BASE = "https://www18.fgv.br/mailing/_EXT/2026/Header"
WHATSAPP_URL = "https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0"

CABECALHO_SMS = "FGV: "
RODAPE_SMS = " (p/ sair envie ENCERRAR)"
LINK_MOCK_SMS = "go.fgv.br/5XOk95s79Do"

SFMC_TRACKING_FOOTER = """<custom name="opencounter" type="tracking"/>
<p>
      &nbsp;
    </p>

  <table cellpadding="2" cellspacing="0" ID="Table5" Border=0 width="100%">
    <tr><td align="center"><font face="Arial, sans-serif" color="#444444" size="1">Este e-mail foi enviado por: <b>%%Member_Busname%%</b><br>%%Member_Addr%% %%Member_City%%, %%Member_State%%, %%Member_PostalCode%%, %%Member_Country%%<br><br>

 Para visualizar este e-mail como página da web, acesse <a href="%%view_email_url%%"> aqui</a>.<br><br>
 Acesse <a href="%%profile_center_url%%">aqui</a> para atualizar seus dados conosco.<br><br>

  Caso não queira mais receber nossos e-mails, clique <a href="%%unsub_center_url%%" alias="Unsubscribe">aqui</a>.
      </font>
      </td></tr>
  </table>
    <p>
      &nbsp;
    </p>"""

QUADRO_MPGC = """<table width="500" border="0" cellpadding="0" cellspacing="0" align="center" style="border: 1px solid #E0E0E0; margin-top:20px; margin-bottom:20px;">
  <tr>
    <td colspan="3" style="font-family: Arial, sans-serif; font-size: 16px; color: #003A78; font-weight: bold; padding: 15px 10px; background-color: #F5F5F5;">
      CONHEÇA AS OITO LINHAS DE ATUAÇÃO:
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#002D4D"></td></tr>

  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/saude.png" width="30" height="30" alt="Gestão da Saúde" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      Gestão da Saúde
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="https://mestrado-doutorado.fgv.br/gestao-da-saude?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_SAUDE">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/supply.png" width="30" height="30" alt="Gestão de Supply Chain" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      Gestão de Supply Chain
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="https://mestrado-doutorado.fgv.br/gestao-de-supply-chain?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_SUPPLY">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/pessoas.png" width="30" height="30" alt="Gestão de Pessoas" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      Gestão de Pessoas
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="https://mestrado-doutorado.fgv.br/gestao-de-pessoas?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_PESSOAS">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/mkt.png" width="30" height="30" alt="Gestão de Marketing, Crescimento e Experiência do Consumidor" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      Gestão de Marketing, Crescimento e Experiência do Consumidor
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="https://mestrado-doutorado.fgv.br/gestao-de-marketing?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_MARKETING">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/ti.png" width="30" height="30" alt="Tecnologia da Informação" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      Tecnologia da Informação
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="https://mestrado-doutorado.fgv.br/tecnologia-da-informacao?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_TI">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/financas.png" width="30" height="30" alt="Finanças e Controladoria" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      Finanças e Controladoria
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="https://mestrado-doutorado.fgv.br/financas-e-controladoria?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_FINANCAS">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/sustentabilidade.png" width="30" height="30" alt="Sustentabilidade" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      Sustentabilidade
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="https://mestrado-doutorado.fgv.br/sustentabilidade?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_SUSTENTABILIDADE">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_dif/images/inovacao.png" width="30" height="30" alt="Inovação Corporativa" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      Inovação Corporativa
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="https://mestrado-doutorado.fgv.br/inovacao-corporativa?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_INOVACAO">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
</table>"""

CURSOS = [
    {
        "sigla": "MPD",
        "nome": "Mestrado Profissional em Direito e Empreendimento",
        "escola": "FGV Direito SP",
        "tipo": "profissional",
    },
    {
        "sigla": "DPD",
        "nome": "Doutorado Profissional em Direito e Empreendimento",
        "escola": "FGV Direito SP",
        "tipo": "profissional",
    },
    {
        "sigla": "MGEI",
        "nome": "Mestrado Profissional em Gestão Empresarial - Intensivo",
        "escola": "FGV EBAPE",
        "tipo": "profissional",
    },
    {
        "sigla": "MPAPN",
        "nome": "Mestrado Profissional em Administração Pública - Intensivo",
        "escola": "FGV EBAPE",
        "tipo": "profissional",
    },
    {
        "sigla": "MARJ",
        "nome": "Mestrado Acadêmico em Administração",
        "escola": "FGV EBAPE",
        "tipo": "academico",
    },
    {
        "sigla": "DARJ",
        "nome": "Doutorado Acadêmico em Administração",
        "escola": "FGV EBAPE",
        "tipo": "academico",
    },
    {
        "sigla": "DPAP",
        "nome": "Doutorado Profissional em Administração Pública",
        "escola": "FGV EBAPE",
        "tipo": "profissional",
    },
    {
        "sigla": "MPE",
        "nome": "Mestrado Profissional em Finanças e Economia",
        "escola": "FGV EESP",
        "tipo": "profissional",
    },
    {
        "sigla": "MPGC",
        "nome": "Mestrado Profissional em Gestão para a Competitividade",
        "escola": "FGV EAESP",
        "tipo": "profissional",
    },
    {
        "sigla": "MPA",
        "nome": "Mestrado Profissional em Administração",
        "escola": "FGV EAESP",
        "tipo": "profissional",
    },
    {
        "sigla": "MPGI",
        "nome": "Mestrado Profissional em Gestão Internacional",
        "escola": "FGV EAESP",
        "tipo": "profissional",
    },
    {
        "sigla": "MPGPP",
        "nome": "Mestrado Profissional em Gestão e Políticas Públicas",
        "escola": "FGV EAESP",
        "tipo": "profissional",
    },
    {
        "sigla": "MPDNA",
        "nome": "Mestrado Profissional em Direito dos Negócios e Arbitragem",
        "escola": "FGV Direito Rio",
        "tipo": "profissional",
    },
    {
        "sigla": "DADR",
        "nome": "Doutorado Acadêmico em Direito da Regulação",
        "escola": "FGV Direito Rio",
        "tipo": "academico",
    },
    {
        "sigla": "MADR",
        "nome": "Mestrado Acadêmico em Direito da Regulação",
        "escola": "FGV Direito Rio",
        "tipo": "academico",
    },
]

TEMAS_PROFISSIONAL = [
    {"tema": "diferenciais", "display": "Diferenciais"},
    {"tema": "flexibilidade", "display": "Flexibilidade"},
    {"tema": "grade-curricular", "display": "Grade Curricular"},
    {"tema": "encantamento", "display": "Encantamento"},
    {"tema": "internacionalizacao", "display": "Internacionalização"},
    {"tema": "corpo-docente", "display": "Corpo Docente"},
    {"tema": "video", "display": "Vídeo"},
]

TEMAS_ACADEMICO = [
    {"tema": "diferenciais", "display": "Diferenciais"},
    {"tema": "grade-curricular", "display": "Grade Curricular"},
    {"tema": "encantamento", "display": "Encantamento"},
    {"tema": "internacionalizacao", "display": "Internacionalização"},
    {"tema": "corpo-docente", "display": "Corpo Docente"},
    {"tema": "linhas-pesquisa", "display": "Linhas de Pesquisa"},
    {"tema": "video", "display": "Vídeo"},
]

# ============================================================================
# SCRAPER & EXCEL MANAGER
# ============================================================================
cache_sites = {}
cache_excel = {}
cursos_from_excel = []  # Carregado dinamicamente do Excel — fonte unica de verdade

def _norm(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ASCII", "ignore").decode("ASCII").lower()

def load_excel_db():
    global cache_excel, cursos_from_excel
    if cache_excel:
        return
    print(f"[INFO] Carregando a planilha: {PLANILHA}")
    try:
        df = pd.read_excel(PLANILHA, sheet_name="Programas")
    except Exception as e:
        print(f"[ERROR] Falha ao ler a planilha: {e}")
        return

    col_sigla  = next((c for c in df.columns if _norm(c) == "sigla" or "sigla" in _norm(c)), None)
    col_nome   = next((c for c in df.columns if "nome do programa" in _norm(c)), None)
    col_escola = next((c for c in df.columns if _norm(c) == "escola"), None)
    col_link   = next((c for c in df.columns if "link da pagina" in _norm(c)), None)
    col_insc   = next((c for c in df.columns if "inscri" in _norm(c) and "link" in _norm(c)), None)
    col_video  = next((c for c in df.columns if "video" in _norm(c)), None)
    col_thumb  = next((c for c in df.columns if "thumb" in _norm(c)), None)
    print(f"[INFO] Colunas → sigla={col_sigla!r}, nome={col_nome!r}, escola={col_escola!r}, link={col_link!r}, insc={col_insc!r}, video={col_video!r}, thumb={col_thumb!r}")

    seen_siglas = set()
    for _, row in df.iterrows():
        sigla_raw = str(row[col_sigla] if col_sigla else "").strip().upper()
        if not sigla_raw or sigla_raw == "NAN" or sigla_raw in seen_siglas:
            continue
        seen_siglas.add(sigla_raw)

        nome   = str(row[col_nome]   if col_nome   else "").strip()
        if nome   == "nan": nome   = ""
        escola = str(row[col_escola] if col_escola else "").strip()
        if escola == "nan": escola = ""
        tipo   = "academico" if "acad" in nome.lower() else "profissional"

        link = str(row[col_link] if col_link else "")
        if link == "nan": link = ""

        link_inscricao = str(row[col_insc] if col_insc else "")
        if link_inscricao == "nan": link_inscricao = ""
        if link_inscricao and not link_inscricao.startswith("http"):
            link_inscricao = "https://" + link_inscricao

        vid   = str(row[col_video] if col_video else "")
        if vid   == "nan": vid   = ""
        thumb = str(row[col_thumb] if col_thumb else "")
        if thumb == "nan": thumb = ""

        cache_excel[sigla_raw] = {
            "nome": nome, "escola": escola, "tipo": tipo,
            "link_curso": link, "link_inscricao": link_inscricao,
            "url_video": vid, "url_thumb": thumb,
        }
        if nome:  # ignora linhas sem nome de programa
            cursos_from_excel.append({"sigla": sigla_raw, "nome": nome, "escola": escola, "tipo": tipo})

    print(f"[OK] Planilha carregada: {len(cursos_from_excel)} cursos prontos para processamento.")

def fetch_course_page(url: str) -> str:
    """Acessa a pagina e le o texto. Realiza cache local em memoria."""
    if not url or url.lower() == "nan" or "http" not in url:
        return ""
    if url in cache_sites:
        return cache_sites[url]

    print(f"    [SCRAPER] Baixando: {url} ...")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8",
    }
    for attempt in range(3):
        try:
            resp = _http_session.get(url, headers=headers, timeout=20)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.content, "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form", "button"]):
                    tag.extract()
                text = soup.get_text(separator="\n", strip=True)
                lines = [line.strip() for line in text.splitlines() if len(line.strip()) > 30]
                clean_text = "\n".join(lines[:300])
                print(f"    [SCRAPER OK] {len(clean_text)} chars extraidos de {url}.")
                cache_sites[url] = clean_text
                return clean_text
            else:
                print(f"    [SCRAPER] Status {resp.status_code} para {url}")
        except Exception as e:
            print(f"    [SCRAPER tentativa {attempt+1}/3] {e}")
            if attempt < 2:
                time.sleep(3)
    cache_sites[url] = ""
    return ""

def _remover_acentos(texto: str) -> str:
    return unicodedata.normalize("NFKD", str(texto)).encode("ASCII", "ignore").decode("ASCII")

# ============================================================================
# TEMPLATES HTML (Layout Core)
# ============================================================================

def get_barra_dicom() :
    return """<!--Barra DICOM 2026 Portugues-->
<table width="600" height="53" border="0" cellpadding="0" cellspacing="0" align="center" bgcolor="#ffffff">
  <tr>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://portal.fgv.br/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_01.png" width="363" height="53" alt="DICOM" style="display:block; border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.linkedin.com/company/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_02.png" width="42" height="53" alt="LinkedIn" style="display:block; border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.facebook.com/FGV/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_03.png" width="26" height="53" alt="Facebook" style="display:block; border:0px"></a></td>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://www.instagram.com/FGV.OFICIAL/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_04.png" width="27" height="53" alt="Instagram" style="display:block; border:0px"></a></td>
    <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://twitter.com/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_05.png" width="26" height="53" alt="Twitter" style="display:block; border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.tiktok.com/@fgv.oficial" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_06.png" width="26" height="53" alt="TikTok" style="display:block; border:0px"></a></td>
    <td bgcolor="#ffffff"><a href="https://www.youtube.com/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_07.png" width="27" height="53" alt="YouTube" style="display:block; border:0px"></a></td>
    <td width="30"></td>
  </tr>
</table>
<!--Barra DICOM 2026 Portugues-->"""

def get_footer_contato() :
    return f"""<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">
<tr><td width="50" height="20"></td><td width="320"></td><td width="30"></td><td width="150"></td><td width="50"></td></tr>
<tr>
  <td width="50"></td>
  <td width="300" align="left"><p style="font-family: Arial, sans-serif; color: #003a78; font-size: 16px; line-height: 23px; margin: 0;">Caso haja d&uacute;vidas, voc&ecirc; poder&aacute; entrar em contato com a FGV pelo e-mail <a href="mailto:faleconosco@fgv.br" style="color: #002d4b;"><strong>faleconosco@fgv.br</strong></a> ou pelo telefone <strong style="color: #002d4b;">0800-334-4444</strong></p></td>
  <td width="50"></td>
  <td width="150"><a href="{WHATSAPP_URL}" target="_blank"><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png" width="150" height="auto" style="display: block; border: 0;"/></a></td>
  <td width="50"></td>
</tr>
<tr><td width="50" height="20"></td><td width="320"></td><td width="30"></td><td width="150"></td><td width="50"></td></tr>
</table>"""

# ============================================================================
# OPENAI
# ============================================================================
def configurar_openai() -> Optional[openai.OpenAI]:
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[ERRO] Chave OpenAI nao encontrada: {CAMINHO_CHAVE_OPENAI}")
            return None
        with open(CAMINHO_CHAVE_OPENAI, "r") as f:
            api_key = f.read().strip()
        client = openai.OpenAI(api_key=api_key)
        # Teste basico
        client.chat.completions.create(model="gpt-4o", messages=[{"role":"user", "content":"teste"}], max_tokens=1)
        print("[OK] Cliente OpenAI configurado!")
        return client
    except Exception as e:
        print(f"[ERRO] Falha OpenAI: {e}")
        return None

# ============================================================================
# GENERATION PIPELINE 
# ============================================================================
def montar_email_html(sigla: str, tema_display: str, conteudo_ia: str, url_botao: str, texto_botao: str, alias: str, is_mpgc: bool, url_video: str = "", url_thumb: str = "") -> str:
    """Combina o texto gerado pela I.A no layout final com todos os blocos exigidos."""
    # Header Obrigatorio
    header_url = f"{HEADER_BASE}/{sigla}.png"
    titulo = f"Saiba mais sobre: {tema_display}" if tema_display != "Vídeo" else "Confira nosso novo vídeo"
    
    html = f'''<!doctype html>
<html>
<head><meta charset="utf-8"><title>FGV - {titulo}</title></head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td><img src="{header_url}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="50"></td>
    <td width="500"><p style="font-family: Arial, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;">
    <strong style="color: #002D4B; font-size: 18px;">{titulo}</strong><br><br>
    Ol&aacute;, %%Nome%%,<br><br>{conteudo_ia}</p></td>
    <td width="50"></td>
  </tr>
  <tr><td width="50" height="20"></td><td width="500"></td><td width="50"></td></tr>
</table>'''

    # Bloco extra de Vídeo
    if tema_display == "Vídeo" and url_thumb:
        html += f'''
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
    <tr><td width="50"></td><td width="500" align="center"><a href="{url_video}" target="_blank"><img src="{url_thumb}" width="500" height="auto" alt="Assista ao Vídeo" style="display:block; border:0; margin: 15px 0;" /></a></td><td width="50"></td></tr>
</table>'''

    # Quadro de linhas de atuacao para todos os cursos MPG*
    if is_mpgc:
        html += QUADRO_MPGC

    # Bloco de Botao CTA e RodaPe
    html += f'''
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="150"></td>
    <td width="300" height="45" bgcolor="#002D4D"><p style="font-family: Arial, sans-serif; font-size: 16px; line-height: 45px; margin: 0; text-align: center;">
    <strong><a href="{url_botao}" target="_blank" style="text-decoration: none; color: #FFFFFF;" alias="{alias}">{texto_botao}</a></strong></p></td>
    <td width="150"></td>
  </tr>
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50"></td><td width="500" height="1" bgcolor="#002D4D"></td><td width="50"></td></tr>
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
</table>
{get_footer_contato()}
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td height="30"></td></tr>
  <tr><td><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/10268_mestrado/DPE/inscricao/images/footer.png" width="600" height="auto" style="display: block; border: 0;"/></td></tr>
</table>
{get_barra_dicom()}
{SFMC_TRACKING_FOOTER}
</body>
</html>'''
    return html

def url_engajados(link_curso: str, sigla: str, tema: str) -> str:
    sep = "&" if "?" in link_curso else "?"
    return f"{link_curso}{sep}utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_{sigla}&utm_content={tema}"

def url_cadastrados(sigla: str, tema: str) -> str:
    return f"https://processoseletivo.fgv.br/ACOMPANHAMENTO/{sigla}?utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_{sigla}&utm_content={tema}"

def gerar_texto_email_ia(client, curso, tema_str, texto_site):
    nome_curso = curso["nome"]
    escola = curso["escola"]

    system = f"""Você é um redator de e-mail marketing da FGV.
REGRAS OBRIGATÓRIAS:
1. SEM SAUDAÇÃO INICIAL. O template já possui "Olá, Fulano,". Comece direto no conteúdo.
2. ESTRUTURA: De 2 a 3 parágrafos bem construídos (3-4 sentenças cada), separados por "<br><br>". Texto corrido, sem listas ou bullets.
3. ANCORAGEM FACTUAL: Use EXCLUSIVAMENTE dados reais extraídos do TEXTO OFICIAL DO SITE fornecido. Nunca invente informações, turnos, valores ou benefícios não mencionados.
4. NOMES REAIS: Utilize o nome exato "{nome_curso}" e "{escola}" quando referenciar o programa e a escola. PROIBIDO usar as tags %%Programa%%, %%Escola%% ou %%Curso%% no corpo do e-mail.
5. NEGRITO ESTRATÉGICO: Use <strong>negrito</strong> nas palavras-chave mais impactantes (disciplinas, competências, diferenciais concretos). Máximo 5 termos por e-mail.
6. DESTAQUE COLORIDO: Para dados excepcionais (rankings, parcerias internacionais, dados numéricos relevantes), use: <font style="color:#002D4B;"><strong>dado em destaque</strong></font>. Máximo 2 destaques coloridos.
7. SEM DESPEDIDA, ASSINATURA OU CHAMADA PARA BOTÃO."""

    if "Flexibilidade" in tema_str:
        system += "\n>>> FOCO: Mostre (apenas se presente no site) como a estrutura do programa permite flexibilidade (híbrido, intensivo ou online)."
    elif "Internacional" in tema_str:
        system += "\n>>> FOCO: Apresente parcerias internacionais, certificações duplas ou imersões, estritamente com base no documento."
    elif "Linha" in tema_str:
        system += "\n>>> FOCO: Valorize a diversidade e abrangência das linhas de pesquisa extraídas da página."
    else:
        system += f"\n>>> FOCO: Reforce os diferenciais do tema: {tema_str}, com base exclusiva no conteúdo do site."

    prompt = f"""Tema para desenvolvimento: {tema_str}

Programa: {nome_curso} ({escola})

=== CONTEÚDO OFICIAL DO SITE (BASE OBRIGATÓRIA) ===
{texto_site}"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=1000
        )
        conteudo = resp.choices[0].message.content.strip()
        conteudo = re.sub(r'(?i)^\s*(Olá|Caro|Prezado|Querido|Prezada)[^,]*,?\s*(<br\s*/?>)*\s*', '', conteudo).strip()
        conteudo = re.sub(r'^\s*%%Nome%%\s*,?\s*(<br\s*/?>)*\s*', '', conteudo).strip().lstrip(',').strip()
        if "```" in conteudo:
            conteudo = conteudo.replace("```html", "").replace("```", "").strip()
        return conteudo
    except Exception as e:
        print(f"    [ERRO IA] {e}")
        return ""

def gerar_wa_sms(client, curso, tema, eng_cad_txt):
    sms_sys = "Resuma para 120 caracteres um alert direto para Mestrado/Doutorado FGV. Nao use acentos. Sem ola/nome. A tag %%LinkSMS%% (21chars) eh obriga."
    wa_sys = "Redija msg de WhatsApp (300 caracteres max), direta e formal. Sem cumprimentos de 'ola_nome'. Usar a palavra '%Programa% em %Curso% na FGV %Escola%'. Sem emoji e sem link explicito."

    try:
        sms = client.chat.completions.create(model="gpt-4o", messages=[{"role":"system", "content": sms_sys}, {"role":"user", "content":f"Tema: {tema}"}], temperature=0.2, max_tokens=100).choices[0].message.content.strip()
        wa = client.chat.completions.create(model="gpt-4o", messages=[{"role":"system", "content": wa_sys}, {"role":"user", "content":f"Tema: {tema} - Nível: {eng_cad_txt}"}], temperature=0.3, max_tokens=300).choices[0].message.content.strip()
        
        # Formatar SMS final
        sms = _remover_acentos(sms).replace('(p/ sair envie ENCERRAR)', '').replace('FGV: ','').strip()
        sms = f"{CABECALHO_SMS}{sms}{RODAPE_SMS}"
        return wa, sms
    except:
        return "", ""

# ============================================================================
# EXECUTION
# ============================================================================
def run_all():
    start = time.perf_counter()
    print("Iniciando Fluxo Momento 2 - Scraper Edition...")

    client = configurar_openai()
    if not client: return
    load_excel_db()

    for p in [PASTA_N2, PASTA_N3]:
        for c in ["EMAIL", "WHATSAPP", "SMS"]:
            os.makedirs(os.path.join(p, c), exist_ok=True)

    relatorio = []
    
    for c in cursos_from_excel:
        sigla = c["sigla"].upper()
        print(f"\n>> Processando Curso: {sigla}")
        db_info = cache_excel.get(sigla, {})
        link_oficial = db_info.get("link_curso", "")
        if not link_oficial:
            link_oficial = c.get("link_curso", "")

        link_inscricao_base = db_info.get("link_inscricao", "")
        if not link_inscricao_base:
            link_inscricao_base = c.get("link_inscricao", "https://mestrado-doutorado.fgv.br/")

        vid_url = db_info.get("url_video", "")
        vid_thumb = db_info.get("url_thumb", "")
        
        # Scrape Site (1 chamada por curso armazenada em cache)
        texto_site = fetch_course_page(link_oficial)
        if len(texto_site) < 100:
            print(f"      [AVISO N/A] Sigla {sigla}: site com pouco conteudo ou bloqueado. Textos marcados como N/A.")
            texto_site = None

        temas = TEMAS_PROFISSIONAL if c["tipo"] == "profissional" else TEMAS_ACADEMICO

        for t in temas:
            tema_display = t["display"]
            tema_slug = t["tema"]
            print(f"  -- {tema_display}")

            conteudo_final_ia = ""
            if tema_display != "Vídeo":
                if texto_site:
                    conteudo_final_ia = gerar_texto_email_ia(client, c, tema_display, texto_site)
                else:
                    conteudo_final_ia = f"<em>[N/A — conteudo do site de {sigla} nao pode ser extraido. Revisar manualmente.]</em>"
            else:
                conteudo_final_ia = "Assista ao vídeo abaixo para ter detalhes da jornada através da lente dos nossos coordenadores."
            
            # --- Gerar 2 Variações (Nivel 2 Engajado e Nivel 3 Cadastrado) ---
            for is_n3, env_folder, nivel_nome in [(False, PASTA_N2, "Engajados"), (True, PASTA_N3, "Cadastrados")]:
                url_btn = url_cadastrados(sigla, tema_slug) if is_n3 else url_engajados(link_inscricao_base, sigla, tema_slug)
                txt_btn = "FINALIZE SUA INSCRIÇÃO" if is_n3 else "INSCREVA-SE"
                alias_btn = f"{txt_btn.upper().replace(' ','_')}_{tema_slug.replace('-','')}"
                
                # Renderizar Blueprint Final HTML
                email_html = montar_email_html(sigla, tema_display, conteudo_final_ia, url_btn, txt_btn, alias_btn, sigla.startswith("MPG"), vid_url, vid_thumb)

                # Nomes arquivo
                base_name = f"MU_M2-{sigla}_262_26331_{tema_slug}_{nivel_nome}_V0_Regular"
                
                # Salvar email
                with open(os.path.join(env_folder, "EMAIL", f"{base_name}.html"), "w", encoding="utf-8") as f:
                    f.write(email_html)
                
                # Gerar WhatsApp e SMS
                wa_txt, sms_txt = gerar_wa_sms(client, c, tema_display, nivel_nome)
                with open(os.path.join(env_folder, "WHATSAPP", f"{base_name}.txt"), "w", encoding="utf-8") as fw:
                    fw.write(wa_txt)
                with open(os.path.join(env_folder, "SMS", f"{base_name}.txt"), "w", encoding="utf-8") as fs:
                    fs.write(sms_txt)
                    
        relatorio.append(f"{sigla} -> Processado com Sucesso")

    with open("relatorio_momento2_novo.txt", "w", encoding="utf-8") as rf:
        rf.write("\n".join(relatorio))
    print(f"\nFinalizado em {time.perf_counter()-start:.1f}s.")

if __name__ == "__main__":
    run_all()
