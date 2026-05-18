#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - NÍVEL 1: ÁREA DE CONHECIMENTO (HUB) - DESCOBERTA
====================================================================

Este script gera emails HTML para leads interessados por ÁREA DE CONHECIMENTO.
São 6 áreas x 5 templates = 30 arquivos HTML gerados.
Usa campos dinâmicos do Salesforce Marketing Cloud (%%campo%%).

Áreas de Conhecimento:
1. Administração de Empresas
2. Administração Pública
3. Economia e Finanças
4. Direito
5. História
6. Matemática

Templates por área:
1. Próximo Passo
2. Diferencial FGV
3. Excelência e Reconhecimento
4. Oportunidades
5. Parcerias Globais

Autor: Agente de Email Marketing - Nível 1 Hub
Data: 2026
"""

import os
from datetime import datetime
from typing import Dict, List, Optional
import openai
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_NIVEL1_HUB"

# Nova URL da imagem header
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"

# Email de contato
EMAIL_CONTATO = "faleconosco@fgv.br"

# Caminho do arquivo de chave OpenAI
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# Campos dinâmicos do Salesforce Marketing Cloud
CAMPO_NOME = "%%Nome%%"
CAMPO_AREA = "%%AreaConhecimento%%"


def _carregar_headers_areas() -> dict:
    """Carrega mapeamento nome_area (uppercase) → URL do header da aba 'Áreas de Conhecimento'."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(
            "Banco_de_videos_e_thumbs_Mestradao.xlsx",
            read_only=True,
            data_only=True,
        )
        aba = None
        for name in wb.sheetnames:
            if "rea" in name.lower() and "conhecimento" in name.lower():
                aba = name
                break
        if aba is None:
            return {}
        ws = wb[aba]
        rows = list(ws.iter_rows(values_only=True))
        header_row = rows[0]
        col_area = next(
            (i for i, c in enumerate(header_row) if c and "REA DE CONHECIMENTO" in str(c).upper()),
            None,
        )
        col_header = next(
            (i for i, c in enumerate(header_row) if c and "HEADER PARA AJUSTAR" in str(c).upper()),
            None,
        )
        if col_area is None or col_header is None:
            return {}
        return {
            str(row[col_area]).strip().upper(): str(row[col_header]).strip()
            for row in rows[1:]
            if len(row) > max(col_area, col_header)
            and row[col_area]
            and row[col_header]
        }
    except Exception:
        return {}


# Mapa nome_area (uppercase) → URL do header de área (carregado do Excel)
HEADERS_AREAS = _carregar_headers_areas()

# Áreas de Conhecimento
AREAS_CONHECIMENTO = [
    {
        "id": "adm_empresas",
        "nome": "Administração de Empresas",
        "sigla": "AE",
        "arquivo": "Adm-Emp",
        "descricao": "gestão, estratégia, finanças corporativas e liderança empresarial",
        "escolas": ["EAESP", "EBAPE"],
        "diferenciais": "estratégia empresarial, governança corporativa, liderança e inovação",
        "cursos": {
            "São Paulo": [
                {"nome": "Mestrado Profissional em Administração", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/administracao", "sigla": "MPA"},
                {"nome": "Mestrado Profissional em Gestão Internacional", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-internacional", "sigla": "MPGI"},
                {"nome": "Mestrado Profissional em Gestão para a Competitividade", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade", "sigla": "MPGC"},
                {"nome": "Mestrado Acadêmico em Administração de Empresas", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/sao-paulo/administracao-de-empresas", "sigla": "CMAE"},
                {"nome": "Doutorado Acadêmico em Administração de Empresas", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/sao-paulo/administracao-de-empresas", "sigla": "CDAE"},
                {"nome": "Doutorado Profissional em Administração", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/sao-paulo/administracao", "sigla": "DPA"},
            ],
            "Rio de Janeiro": [
                {"nome": "Mestrado Acadêmico em Administração", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/administracao", "sigla": "MARJ"},
                {"nome": "Doutorado Acadêmico em Administração", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/administracao", "sigla": "DARJ"},
                {"nome": "Master in Management", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/master-management", "sigla": "MIM"},
                {"nome": "Mestrado Profissional em Gestão Empresarial - Regular", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/gestao-empresarial", "sigla": "MGE"},
                {"nome": "Mestrado Profissional em Gestão Empresarial - Intensivo", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/gestao-empresarial-intensiva", "sigla": "MGEI"},
            ],
        }
    },
    {
        "id": "adm_publica",
        "nome": "Administração Pública",
        "sigla": "AP",
        "arquivo": "Adm-Pub",
        "descricao": "políticas públicas, gestão governamental e desenvolvimento social",
        "escolas": ["EAESP", "EBAPE"],
        "diferenciais": "gestão pública, políticas públicas, governança e transformação do Estado",
        "cursos": {
            "São Paulo": [
                {"nome": "Mestrado Profissional em Gestão e Políticas Públicas", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-e-politicas-publicas", "sigla": "MPGPP"},
                {"nome": "Doutorado Profissional em Gestão e Políticas Públicas", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/sao-paulo/gestao-e-politicas-publicas", "sigla": "DPGPP"},
                {"nome": "Mestrado Acadêmico em Administração Pública e Governo", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/sao-paulo/administracao-publica-e-governo", "sigla": "CMAPG"},
                {"nome": "Doutorado Acadêmico em Administração Pública e Governo", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/sao-paulo/administracao-publica-e-governo", "sigla": "CDAPG"},
            ],
            "Rio de Janeiro": [
                {"nome": "Mestrado Profissional em Administração Pública - Regular", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/administracao-publica-turma-regular", "sigla": "MPAP"},
                {"nome": "Mestrado Profissional em Administração Pública - Intensivo", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/administracao-publica-intensiva", "sigla": "MPAPI"},
                {"nome": "Doutorado Profissional em Administração Pública", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/rio-de-janeiro/administracao-publica", "sigla": "DPAP"},
            ],
            "Brasília": [
                {"nome": "Mestrado Acadêmico em Políticas Públicas e Governo", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/brasilia/politicas-publica-e-governo", "sigla": "MPPG"},
            ]
        }
    },
    {
        "id": "economia_financas",
        "nome": "Economia e Finanças",
        "sigla": "EF",
        "arquivo": "Eco-Fin",
        "descricao": "economia, finanças, mercados e análise econômica",
        "escolas": ["EESP", "EPGE"],
        "diferenciais": "análise econômica, mercados financeiros, macroeconomia e microeconomia",
        "cursos": {
            "São Paulo": [
                {"nome": "Mestrado Profissional em Finanças e Economia", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/financas-e-economia", "sigla": "MPE"},
                {"nome": "Doutorado Profissional em Economia", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/sao-paulo/economia", "sigla": "DPE"},
                {"nome": "Mestrado Acadêmico em Economia", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/sao-paulo/economia", "sigla": "CMEE"},
                {"nome": "Doutorado Acadêmico em Economia", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/sao-paulo/economia", "sigla": "CDEE"},
            ],
            "Rio de Janeiro": [
                {"nome": "Mestrado Profissional em Economia e Finanças", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/economia-e-financas", "sigla": "MFEEM"},
                {"nome": "Doutorado Profissional em Economia e Finanças", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/rio-de-janeiro/economia-e-financas", "sigla": "DPEF"},
                {"nome": "Mestrado Acadêmico em Economia", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/economia", "sigla": "CMEAN"},
                {"nome": "Doutorado Acadêmico em Economia", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/economia", "sigla": "CDE"},
            ],
            "Brasília": [
                {"nome": "Mestrado Profissional em Economia e Finanças", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/brasilia/economia-e-financas", "sigla": "MPEB"},
                {"nome": "Doutorado Profissional em Economia", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/brasilia/economia", "sigla": "CDEB"},
            ],
        }
    },
    {
        "id": "direito",
        "nome": "Direito",
        "sigla": "DIR",
        "arquivo": "Dir",
        "descricao": "direito empresarial, tributário, regulatório e público",
        "escolas": ["Direito SP", "Direito Rio"],
        "diferenciais": "direito empresarial, regulação, compliance e advocacy",
        "cursos": {
            "São Paulo": [
                {"nome": "Mestrado Profissional em Direito e Empreendimento", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/direito-e-empreendimento-0", "sigla": "MPD"},
                {"nome": "Doutorado Profissional em Direito e Empreendimento", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/sao-paulo/direito-e-empreendimento", "sigla": "DPD"},
                {"nome": "Mestrado Acadêmico em Direito e Desenvolvimento", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/sao-paulo/direito-e-desenvolvimento", "sigla": "MD"},
                {"nome": "Doutorado Acadêmico em Direito e Desenvolvimento", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/sao-paulo/direito-e-desenvolvimento", "sigla": "DAD"},
            ],
            "Rio de Janeiro": [
                {"nome": "Mestrado Acadêmico em Direito da Regulação", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/direito-da-regulacao", "sigla": "MADR"},
                {"nome": "Doutorado Acadêmico em Direito da Regulação", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/direito-da-regulacao", "sigla": "DADR"},
                {"nome": "Mestrado Profissional em Direito dos Negócios e Arbitragem", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/direito-dos-negocios-e-arbitragem", "sigla": "MPDNA"},
            ]
        }
    },
    {
        "id": "historia",
        "nome": "História",
        "sigla": "HIS",
        "arquivo": "His",
        "descricao": "história contemporânea, política e social do Brasil",
        "escolas": ["CPDOC"],
        "diferenciais": "história política, memória, documentação e pesquisa histórica",
        "cursos": {
            "Rio de Janeiro": [
                {"nome": "Mestrado Profissional em Bens Culturais e Projetos Sociais", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/bens-culturais-e-projetos-sociais", "sigla": "MPB"},
                {"nome": "Doutorado Profissional em Bens Culturais e Projetos Sociais", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/rio-de-janeiro/bens-culturais-e-projetos-sociais", "sigla": "DPBCP"},
                {"nome": "Mestrado Acadêmico em História, Política e Bens Culturais", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/historia-politica-e-bens-culturais", "sigla": "CMH"},
                {"nome": "Doutorado Acadêmico em História, Política e Bens Culturais", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/historia-politica-e-bens-culturais", "sigla": "CDH"},
            ]
        }
    },
    {
        "id": "matematica",
        "nome": "Matemática",
        "sigla": "MAT",
        "arquivo": "Mat",
        "descricao": "matemática aplicada, modelagem e ciência de dados",
        "escolas": ["EMAP"],
        "diferenciais": "matemática aplicada, modelagem computacional e ciência de dados",
        "cursos": {
            "Rio de Janeiro": [
                {"nome": "Mestrado Acadêmico em Matemática Aplicada e Ciência de Dados", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/matematica-aplicada-e-ciencia-de-dados", "sigla": "CMMMI"},
                {"nome": "Doutorado Acadêmico em Matemática Aplicada e Ciência de Dados", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/matematica-aplicada-e-ciencia-de-dados", "sigla": "DMM"},
            ]
        }
    },
]

# Templates por área
TEMPLATES_NIVEL1 = [
    {"id": "proximo_passo", "nome": "Próximo Passo", "arquivo": "Proximo-Passo"},
    {"id": "diferencial_fgv", "nome": "Diferencial FGV", "arquivo": "Diferencial-FGV"},
    {"id": "excelencia", "nome": "Excelência e Reconhecimento", "arquivo": "Excelencia-Rec"},
    {"id": "oportunidades", "nome": "Oportunidades", "arquivo": "Oportunidades"},
    {"id": "parcerias_globais", "nome": "Parcerias Globais", "arquivo": "Parcerias-Globais"},
]


# ============================================================================
# HTML TEMPLATE BASE
# ============================================================================

def construir_url_utm(url_base: str, sigla: str, utm_content: str) -> str:
    """Adiciona UTM params a uma URL."""
    utm = f"utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_{sigla}&utm_content={utm_content}"
    sep = '&' if '?' in url_base else '?'
    return f"{url_base}{sep}{utm}"


def gerar_secao_praca(nome_praca: str, cursos: List[Dict]) -> str:
    """Gera a seção de uma praça (cidade) com seus cursos."""
    if not cursos:
        return ""

    html = f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="50" height="auto"></td>
<td width="500" height="auto">
<p style="font-family: Arial, verdana, sans-serif; font-size: 18px; line-height: 1.2; margin: 0; color: #002d4b;"><strong>{nome_praca}</strong></p>
</td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="15"></td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="1" bgcolor="#002d4b"></td>
<td width="50" height="auto"></td>
</tr>
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="50" height="20"></td>
<td width="10" height="auto"></td>
<td width="230" height="auto"></td>
<td width="20" height="auto"></td>
<td width="10" height="auto"></td>
<td width="230" height="auto"></td>
<td width="50" height="auto"></td>
</tr>
"""

    # Processar cursos em pares (2 por linha)
    for i in range(0, len(cursos), 2):
        curso1 = cursos[i]
        curso2 = cursos[i + 1] if i + 1 < len(cursos) else None

        # Determinar altura da linha baseado no tamanho do texto
        altura_linha = 50
        if len(curso1['nome']) > 35 or (curso2 and len(curso2['nome']) > 35):
            altura_linha = 70

        alias1 = curso1.get('sigla', '')
        url1 = construir_url_utm(curso1['url'], alias1, "area-conhecimento")
        html += f"""<tr height="{altura_linha}">
<td></td>
<td bgcolor="#002d4d"></td>
<td bgcolor="#002d4d">
<p style="font-family: Arial, verdana, sans-serif; font-size: 14px; line-height: 1.2; margin: 0; color: #ffffff;"><a href="{url1}" alias="{alias1}" target="_blank" style=" text-decoration: none; text-transform: uppercase; color:#ffffff;"><strong>{curso1['nome'].upper()}</strong></a></p>
</td>
<td></td>
"""

        if curso2:
            alias2 = curso2.get('sigla', '')
            url2 = construir_url_utm(curso2['url'], alias2, "area-conhecimento")
            html += f"""<td bgcolor="#002d4d"></td>
<td bgcolor="#002d4d">
<p style="font-family: Arial, verdana, sans-serif; font-size: 14px; line-height: 1.2; margin: 0; color: #ffffff;"><a href="{url2}" alias="{alias2}" target="_blank" style=" text-decoration: none; text-transform: uppercase; color:#ffffff;"><strong>{curso2['nome'].upper()}</strong></a></p>
</td>
<td></td>
"""
        else:
            html += """<td></td>
<td></td>
<td></td>
"""

        html += "</tr>\n"

        # Espaçamento entre linhas
        html += """<tr>
<td width="50" height="5"></td>
<td width="10" height="auto"></td>
<td width="230" height="auto"></td>
<td width="20" height="auto"></td>
<td width="10" height="auto"></td>
<td width="230" height="auto"></td>
<td width="50" height="auto"></td>
</tr>
"""

    html += "</table>\n"
    return html


def gerar_secao_cursos(cursos_por_praca: Dict) -> str:
    """Gera o HTML completo com todas as praças e seus cursos."""
    if not cursos_por_praca:
        return ""
    
    html = """<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="50" height="auto"></td>
<td width="500" height="20"></td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="auto">
<p style="font-family: Arial, verdana, sans-serif; font-size: 14px; line-height: 21px; margin: 0; color: #5c5b5f;">Conheça nossos programas:</p>
</td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="20"></td>
<td width="50" height="auto"></td>
</tr>
</table>
"""
    
    for praca, cursos in cursos_por_praca.items():
        if cursos:
            html += gerar_secao_praca(praca, cursos)
    
    return html


def gerar_html_template(titulo: str, conteudo: str, secao_cursos: str = "", header_url: str = None) -> str:
    """Gera o template HTML base com campos dinâmicos do SFMC."""
    _h = header_url or NOVA_URL_HEADER
    return f'''<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV - {titulo}</title>
</head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td><img src="{_h}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td>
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
    <td width="500" height="auto"><p style="font-family: Arial, verdana, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;"><strong style="color: #002D4B; font-size: 18px;">{titulo}</strong><br><br>
    Olá, {CAMPO_NOME},
    <br><br>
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
{secao_cursos}
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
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
  <p style="font-family: Arial, verdana, sans-serif; color: #003a78; font-size: 16px; line-height: 23px; margin: 0px; letter-spacing: 0.3px">Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail <a href="mailto:{EMAIL_CONTATO}" target="_blank" style="color: #002d4b; text-decoration: none;"><strong>{EMAIL_CONTATO}</strong></a> ou pelo telefone <strong style="color: #002d4b;">0800-334-4444</strong></p>
</td>
<td width="50"></td>
<td width="150">
<a href="https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0" target="_blank" style="border: 0;"><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png" style="display: block; border: 0;" alt="Graduação FGV" width="150" height="auto"/></a>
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
<img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/10268_mestrado/DPE/inscricao/images/footer.png" width="600" height="auto" alt="Além de tudo, FGV" style="display: block; border: 0;"/>
</td>
</tr>
</table>
<!--Barra DICOM 2024 Portugues-->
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
<!--Barra DICOM 2024 Portugues-->
</body>
</html>'''


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def configurar_cliente_openai() -> Optional[openai.OpenAI]:
    """Configura o cliente OpenAI."""
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[AVISO] Arquivo de chave OpenAI não encontrado: {CAMINHO_CHAVE_OPENAI}")
            print("[INFO] O script continuará sem LLM.")
            return None
        
        with open(CAMINHO_CHAVE_OPENAI, 'r') as f:
            api_key = f.read().strip()
        
        client = openai.OpenAI(api_key=api_key)
        
        test_resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": "Teste"}],
            max_tokens=10
        )
        print("[OK] Cliente OpenAI configurado com sucesso!")
        return client
    except Exception as e:
        print(f"[AVISO] Erro ao configurar OpenAI: {e}")
        print("[INFO] O script continuará sem LLM.")
        return None


# ============================================================================
# PROMPTS POR TIPO DE TEMPLATE
# ============================================================================

def gerar_prompt_proximo_passo(area: Dict) -> Dict:
    """Gera o prompt para o template Próximo Passo."""
    return {
        "titulo": f"Dê o Próximo Passo em {area['nome']}",
        "prompt": f"""
Crie o conteúdo de um email de PRÓXIMO PASSO para a área de {area['nome']}.

CONTEXTO IMPORTANTE:
- Este é um email de ENCANTAMENTO para leads do HUB da FGV
- A pessoa NÃO demonstrou interesse específico em mestrado/doutorado
- Ela apenas entrou no HUB da FGV e deixou seu contato, OU é ex-aluno, OU fez um curso gratuito
- Nossa análise indica que ela tem PERFIL adequado para os programas de mestrado/doutorado
- O objetivo é DESPERTAR o interesse e apresentar a oportunidade

IMPORTANTE:
- NÃO inicie com "Olá" pois a saudação já está no template HTML
- Comece diretamente com o conteúdo do primeiro parágrafo
- NÃO diga que a pessoa "demonstrou interesse" ou "está buscando" - ela ainda não fez isso
- Use tom de APRESENTAÇÃO e DESPERTAR DE INTERESSE

ESTRUTURA DO CONTEÚDO - EXATAMENTE 3 PARÁGRAFOS CURTOS (máximo 50 palavras cada):

Parágrafo 1 - Apresentação da Oportunidade:
- Apresentar {area['nome']} como oportunidade de crescimento profissional
- Destacar a relevância dessa área no mercado atual

Parágrafo 2 - O que a FGV Oferece:
- Mencionar programas de mestrado e doutorado disponíveis
- Diferenciais: {area['diferenciais']}

Parágrafo 3 - Convite para Conhecer:
- Convidar a conhecer os cursos disponíveis
- Tom encorajador sobre a transformação profissional

REGRAS CRÍTICAS:
- Cada parágrafo: MÁXIMO 3 frases curtas, MÁXIMO 50 palavras
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar palavras-chave
- NÃO use travessões (–)
- NÃO diga "percebemos seu interesse" ou similar
- Separe OBRIGATORIAMENTE cada parágrafo com <br><br>
"""  
    }


def gerar_prompt_diferencial_fgv(area: Dict) -> Dict:
    """Gera o prompt para o template Diferencial FGV."""
    return {
        "titulo": f"O Diferencial FGV em {area['nome']}",
        "prompt": f"""
Crie o conteúdo de um email de DIFERENCIAL FGV para a área de {area['nome']}.

CONTEXTO:
- O lead está conhecendo a FGV na área de {area['nome']}
- Foco em {area['descricao']}
- Escolas FGV relacionadas: {', '.join(area['escolas'])}
- O objetivo é destacar por que a FGV é referência

IMPORTANTE:
- NÃO inicie com "Olá" pois a saudação já está no template HTML
- Comece diretamente com o conteúdo do primeiro parágrafo

ESTRUTURA DO CONTEÚDO - EXATAMENTE 3 PARÁGRAFOS CURTOS (máximo 50 palavras cada):

Parágrafo 1 - FGV como Referência:
- Posição da FGV em {area['nome']} e reconhecimento nacional/internacional
- Rankings e tradição de excelência

Parágrafo 2 - Diferenciais Específicos:
- Corpo docente em {area['diferenciais']}
- Metodologia que conecta teoria e prática

Parágrafo 3 - Convite para Conhecer:
- Reforçar o valor de escolher a FGV
- CTA suave para conhecer os programas

REGRAS CRÍTICAS:
- Cada parágrafo: MÁXIMO 3 frases curtas, MÁXIMO 50 palavras
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar palavras-chave
- NÃO use travessões (–)
- Tom institucional mas envolvente
- Separe OBRIGATORIAMENTE cada parágrafo com <br><br>
"""
    }


def gerar_prompt_excelencia(area: Dict) -> Dict:
    """Gera o prompt para o template Excelência e Reconhecimento."""
    return {
        "titulo": f"Excelência e Reconhecimento em {area['nome']}",
        "prompt": f"""
Crie o conteúdo de um email de EXCELÊNCIA E RECONHECIMENTO para a área de {area['nome']}.

CONTEXTO:
- O lead está avaliando a FGV na área de {area['nome']}
- Foco em {area['descricao']}
- Escolas FGV relacionadas: {', '.join(area['escolas'])}
- O objetivo é mostrar o padrão de qualidade

IMPORTANTE:
- NÃO inicie com "Olá" pois a saudação já está no template HTML
- Comece diretamente com o conteúdo do primeiro parágrafo

ESTRUTURA DO CONTEÚDO - EXATAMENTE 3 PARÁGRAFOS CURTOS (máximo 50 palavras cada):

Parágrafo 1 - Padrão de Excelência:
- Qualidade acadêmica em {area['nome']} e rigor metodológico da FGV
- Reconhecimento do mercado e comunidade acadêmica

Parágrafo 2 - Conquistas e Certificações:
- Acreditações internacionais e rankings de destaque
- Produção acadêmica de alto impacto

Parágrafo 3 - Transformação Profissional:
- Resultados concretos para a carreira
- Convite para fazer parte dessa tradição de excelência

REGRAS CRÍTICAS:
- Cada parágrafo: MÁXIMO 3 frases curtas, MÁXIMO 50 palavras
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar palavras-chave
- NÃO use travessões (–)
- Tom acadêmico mas acessível
- Separe OBRIGATORIAMENTE cada parágrafo com <br><br>
"""
    }


def gerar_prompt_oportunidades(area: Dict) -> Dict:
    """Gera o prompt para o template Oportunidades."""
    return {
        "titulo": f"Oportunidades em {area['nome']} na FGV",
        "prompt": f"""
Crie o conteúdo de um email de OPORTUNIDADES para a área de {area['nome']}.

CONTEXTO:
- O lead está explorando oportunidades em {area['nome']}
- Foco em {area['descricao']}
- Escolas FGV relacionadas: {', '.join(area['escolas'])}
- O objetivo é mostrar as possibilidades

IMPORTANTE:
- NÃO inicie com "Olá" pois a saudação já está no template HTML
- Comece diretamente com o conteúdo do primeiro parágrafo

ESTRUTURA DO CONTEÚDO - EXATAMENTE 3 PARÁGRAFOS CURTOS (máximo 50 palavras cada):

Parágrafo 1 - O Mercado de {area['nome']}:
- Perspectivas do mercado e demanda por profissionais qualificados
- Valorização de mestres e doutores

Parágrafo 2 - O que a FGV Oferece:
- Programas disponíveis e especialização em {area['diferenciais']}
- Conexão com o mercado de trabalho

Parágrafo 3 - Construa seu Futuro:
- Benefícios concretos para a carreira com formação FGV
- Convite para conhecer os cursos

REGRAS CRÍTICAS:
- Cada parágrafo: MÁXIMO 3 frases curtas, MÁXIMO 50 palavras
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar palavras-chave
- NÃO use travessões (–)
- Tom otimista sobre oportunidades
- Separe OBRIGATORIAMENTE cada parágrafo com <br><br>
"""
    }


def gerar_prompt_parcerias_globais(area: Dict) -> Dict:
    """Gera o prompt para o template Parcerias Globais."""
    return {
        "titulo": f"Parcerias Globais em {area['nome']}",
        "prompt": f"""
Crie o conteúdo de um email de PARCERIAS GLOBAIS para a área de {area['nome']}.

CONTEXTO:
- O lead está interessado na dimensão internacional
- Área de foco: {area['nome']}
- Foco em {area['descricao']}
- O objetivo é destacar conexões internacionais

IMPORTANTE:
- NÃO inicie com "Olá" pois a saudação já está no template HTML
- Comece diretamente com o conteúdo do primeiro parágrafo

ESTRUTURA DO CONTEÚDO - EXATAMENTE 3 PARÁGRAFOS CURTOS (máximo 50 palavras cada):

Parágrafo 1 - FGV no Mundo:
- Parcerias internacionais da FGV em {area['nome']}
- Reconhecimento internacional e visão global

Parágrafo 2 - Benefícios da Internacionalização:
- Intercâmbios e oportunidades de vivência internacional
- Professores visitantes e metodologia global

Parágrafo 3 - Carreira sem Fronteiras:
- Perspectivas globais para egressos
- Convite para explorar formação com visão internacional

REGRAS CRÍTICAS:
- Cada parágrafo: MÁXIMO 3 frases curtas, MÁXIMO 50 palavras
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar palavras-chave
- NÃO use travessões (–)
- Tom global e aspiracional
- Separe OBRIGATORIAMENTE cada parágrafo com <br><br>
"""
    }


# Mapeamento de geradores de prompt
GERADORES_PROMPT = {
    "proximo_passo": gerar_prompt_proximo_passo,
    "diferencial_fgv": gerar_prompt_diferencial_fgv,
    "excelencia": gerar_prompt_excelencia,
    "oportunidades": gerar_prompt_oportunidades,
    "parcerias_globais": gerar_prompt_parcerias_globais,
}


def gerar_conteudo_template(client, template_id: str, area: Dict) -> Optional[str]:
    """Gera o conteúdo de um template usando a IA."""
    if template_id not in GERADORES_PROMPT:
        print(f"[ERRO] Template '{template_id}' não encontrado")
        return None
    
    gerador = GERADORES_PROMPT[template_id]
    config = gerador(area)
    
    system_prompt = f"""
## PERSONA ##
Você é um especialista em email marketing para instituições de ensino superior premium.

## TAREFA ##
{config['prompt']}

## FORMATO DE SAÍDA ##
Retorne APENAS o conteúdo HTML do corpo do email (os 3 parágrafos).
NÃO inclua o template HTML completo, apenas o conteúdo interno.
Use <br><br> entre os parágrafos.

## LIMITE DE TAMANHO — REGRA ABSOLUTA ##
- EXATAMENTE 3 parágrafos separados por <br><br>
- Cada parágrafo: NO MÁXIMO 3 frases curtas (máximo 20 palavras por frase)
- Uma linha no email equivale a ~65 caracteres. 4 linhas = ~260 caracteres de texto puro (sem tags HTML)
- Se um parágrafo ultrapassar 260 caracteres de texto puro, CORTE até caber
- Brevidade é essencial: comunique a ideia principal e pare — não elabore além do necessário

## VALIDAÇÕES ##
- Verifique se há exatamente 3 parágrafos
- Verifique se cada parágrafo tem no máximo 3 frases
- Verifique se não há travessões (–)
- Verifique se usou as tags de destaque corretamente
- Mantenha o foco na área de {area['nome']}
- NÃO comece com "Olá" - a saudação já está no template
- OBRIGATÓRIO: Separe cada parágrafo com <br><br>
"""
    
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Gere o conteúdo do email de {config['titulo']}"}
            ],
            temperature=0.4,
            max_tokens=900
        )
        
        conteudo = resp.choices[0].message.content.strip()
        
        # Limpar possíveis marcadores de código
        if '```html' in conteudo:
            conteudo = conteudo.split('```html')[1].split('```')[0].strip()
        elif '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].strip()
        
        # Remover travessões
        conteudo = conteudo.replace(' – ', '. ')
        conteudo = conteudo.replace(' — ', '. ')
        
        # Forçar divisão em parágrafos
        conteudo = garantir_paragrafos(conteudo)
        
        return conteudo
        
    except Exception as e:
        print(f"[ERRO] Erro ao gerar conteúdo: {e}")
        return None


def garantir_paragrafos(texto: str) -> str:
    """
    Garante que o texto esteja dividido em parágrafos separados por <br><br>.
    Esta função força a divisão mesmo que a IA não tenha feito corretamente.
    """
    if not texto:
        return texto
    
    # Se já tem <br><br> corretamente, apenas normalizar
    if '<br><br>' in texto or '<br/><br/>' in texto:
        # Normalizar variações de <br>
        texto = texto.replace('<br/><br/>', '<br><br>')
        texto = texto.replace('<br /><br />', '<br><br>')
        texto = texto.replace('<br><br><br>', '<br><br>')
        texto = texto.replace('<br><br><br><br>', '<br><br>')
        return texto
    
    # Se tem apenas <br> simples, converter para <br><br>
    if '<br>' in texto or '<br/>' in texto:
        texto = texto.replace('<br/>', '<br>')
        texto = texto.replace('<br><br>', '|||BREAK|||')
        texto = texto.replace('<br>', '<br><br>')
        texto = texto.replace('|||BREAK|||', '<br><br>')
        texto = texto.replace('<br><br><br><br>', '<br><br>')
        return texto
    
    # Se não tem nenhum <br>, tentar dividir por pontos finais em frases longas
    # Dividir em aproximadamente 3 parágrafos
    frases = texto.replace('. ', '.|').split('|')
    
    if len(frases) < 3:
        return texto
    
    # Agrupar frases em 3 parágrafos
    total_frases = len(frases)
    tamanho_paragrafo = total_frases // 3
    
    paragrafo1 = ' '.join(frases[:tamanho_paragrafo]).strip()
    paragrafo2 = ' '.join(frases[tamanho_paragrafo:tamanho_paragrafo*2]).strip()
    paragrafo3 = ' '.join(frases[tamanho_paragrafo*2:]).strip()
    
    # Juntar com <br><br>
    paragrafos = [p for p in [paragrafo1, paragrafo2, paragrafo3] if p]
    
    return '<br><br>'.join(paragrafos)


def salvar_html(nome_arquivo: str, conteudo_html: str) -> bool:
    """Salva o conteúdo HTML em um arquivo."""
    try:
        caminho_completo = os.path.join(PASTA_SAIDA, nome_arquivo)
        with open(caminho_completo, 'w', encoding='utf-8') as f:
            f.write(conteudo_html)
        print(f"[OK] Arquivo salvo: {nome_arquivo}")
        return True
    except Exception as e:
        print(f"[ERRO] Erro ao salvar arquivo {nome_arquivo}: {e}")
        return False


def main():
    """Função principal do script."""
    print("=" * 80)
    print("AGENTE EMAIL HTML - NÍVEL 1: HUB ÁREAS DE CONHECIMENTO")
    print("=" * 80)
    print()
    
    # Configurar cliente OpenAI
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return
    
    # Criar pasta de saída
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída criada/verificada: {PASTA_SAIDA}")
    print()
    
    total_templates = len(AREAS_CONHECIMENTO) * len(TEMPLATES_NIVEL1)
    templates_gerados = 0
    templates_com_erro = 0
    
    print(f"[INFO] Total de templates a gerar: {total_templates}")
    print(f"[INFO] Áreas de Conhecimento: {len(AREAS_CONHECIMENTO)}")
    print(f"[INFO] Templates por área: {len(TEMPLATES_NIVEL1)}")
    print()
    
    # Iterar sobre cada área de conhecimento
    for area in AREAS_CONHECIMENTO:
        area_nome = area['nome']

        # Header específico da área (do Excel) ou genérico
        header_area = HEADERS_AREAS.get(area_nome.upper(), NOVA_URL_HEADER)

        print("=" * 80)
        print(f"GERANDO TEMPLATES PARA: {area_nome.upper()}")
        print("=" * 80)
        print()

        # Gerar cada template para esta área
        for template in TEMPLATES_NIVEL1:
            template_id = template['id']
            template_nome = template['nome']

            print(f"[INFO] Gerando: {template_nome} - {area_nome}")

            gerador = GERADORES_PROMPT.get(template_id)
            if gerador:
                config = gerador(area)
                titulo = config.get('titulo', template_nome)
            else:
                titulo = f"{template_nome} - {area_nome}"

            conteudo = gerar_conteudo_template(client, template_id, area)

            if conteudo:
                # Gerar seção de cursos da área
                cursos_por_praca = area.get('cursos', {})
                secao_cursos = gerar_secao_cursos(cursos_por_praca)

                html_completo = gerar_html_template(titulo, conteudo, secao_cursos, header_url=header_area)
                # Processar HTML: gerar assunto, injetar meta e anexar rodapé
                html_completo, _assunto = processar_html_completo(html_completo, client, tema=f"{area_nome} - {template_nome}")
                print(f"[OK] Assunto: {_assunto}")
                nome_arquivo = f"MU_{area['arquivo']}_2026_26331_{template['arquivo']}_HUB_V0_Regular.html"

                if salvar_html(nome_arquivo, html_completo):
                    templates_gerados += 1
                else:
                    templates_com_erro += 1
            else:
                print(f"[ERRO] Não foi possível gerar conteúdo para {template_nome} - {area_nome}")
                templates_com_erro += 1
            
            print()
    
    # Resumo final
    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de templates: {total_templates}")
    print(f"Templates gerados com sucesso: {templates_gerados}")
    print(f"Templates com erro: {templates_com_erro}")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()
    
    if templates_gerados > 0:
        print("[INFO] Arquivos HTML gerados por área:")
        for area in AREAS_CONHECIMENTO:
            print(f"\n  {area['nome']}:")
            for arquivo in sorted(os.listdir(PASTA_SAIDA)):
                if arquivo.startswith(f"MU_{area['arquivo']}_") and arquivo.endswith('.html'):
                    print(f"    - {arquivo}")


if __name__ == "__main__":
    main()
