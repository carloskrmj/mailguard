#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fluxo Unificado - Geração de HTMLs Mestrado Unificado
=====================================================
Gera todas as peças em uma única execução:
- Avise-me (1)
- Áreas de Conhecimento (6)
- Engajados M1 (1), M2 (1), M3 (1)
- Cadastrados M1 (1), M3 (1)
"""

import os
import re
from typing import Optional
import openai
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================
PASTA_SAIDA = "HTML_AVISEME_ENGAJ_CADAST"
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"
EMAIL_CONTATO = "faleconosco@fgv.br"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"
WHATSAPP_URL = "https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0"

# Campos SFMC
CAMPO_NOME = "%%Nome%%"
CAMPO_PROGRAMA = "%%Programa%%"
CAMPO_CURSO = "%%Curso%%"
CAMPO_NOME_CURSO = "%%Programa%% em %%Curso%%"
CAMPO_ESCOLA = "%%Escola%%"
CAMPO_NOME_ESCOLA = "%%NomeEscola%%"
CAMPO_SIGLA = "%%Sigla%%"
CAMPO_HASH_ENGAJADOS = "%%HashEngajados%%"
CAMPO_DATA_FINAL = "%%DataFinalEmail%%"

# Header SFMC dinâmico: %%Sigla%% é substituído pelo SFMC em tempo de envio
HEADER_URL_DINAMICO = f"https://www18.fgv.br/mailing/_EXT/2026/Header/{CAMPO_SIGLA}.png"


def _carregar_headers_excel() -> dict:
    """Carrega mapeamento sigla → URL do header a partir do Excel."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(
            "Banco_de_videos_e_thumbs_Mestradao.xlsx",
            read_only=True,
            data_only=True,
        )
        if "Programas" not in wb.sheetnames:
            return {}
        ws = wb["Programas"]
        rows = list(ws.iter_rows(values_only=True))
        col_sigla = next(
            (i for i, c in enumerate(rows[0]) if c == "SIGLA"), None
        )
        col_header = next(
            (i for i, c in enumerate(rows[0]) if c == "HEADERS DOS CURSOS"), None
        )
        if col_sigla is None or col_header is None:
            return {}
        return {
            str(row[col_sigla]): str(row[col_header])
            for row in rows[1:]
            if len(row) > max(col_sigla, col_header)
            and row[col_sigla]
            and row[col_header]
        }
    except Exception:
        return {}


# Mapa sigla → URL do header (carregado do Excel)
HEADERS_CURSOS = _carregar_headers_excel()


def _carregar_headers_areas() -> dict:
    """Carrega mapeamento nome_area (uppercase) → URL do header da aba 'Áreas de Conhecimento'."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(
            "Banco_de_videos_e_thumbs_Mestradao.xlsx",
            read_only=True,
            data_only=True,
        )
        # Encontrar aba (pode ter encoding diferente)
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

# Links parametrizados
LINK_ENGAJADOS = f"https://mestrado-doutorado.fgv.br/curso/{CAMPO_HASH_ENGAJADOS}?utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_{CAMPO_SIGLA}&utm_content={{desc}}"
LINK_CADASTRADOS = f"https://processoseletivo.fgv.br/ACOMPANHAMENTO/{CAMPO_SIGLA}?utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_{CAMPO_SIGLA}&utm_content={{desc}}"
LINK_AVISEME = "https://mestrado-doutorado.fgv.br/?utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_TODOS&utm_content={desc}"

# Áreas de conhecimento (6 áreas)
AREAS_CONHECIMENTO = {
    "Adm-Emp": {
        "nome": "Administração de Empresas",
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
    "Adm-Pub": {
        "nome": "Administração Pública",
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
            ],
        }
    },
    "Eco-Fin": {
        "nome": "Economia e Finanças",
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
    "Direito": {
        "nome": "Direito",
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
            ],
        }
    },
    "Matematica": {
        "nome": "Matemática",
        "cursos": {
            "Rio de Janeiro": [
                {"nome": "Mestrado Acadêmico em Matemática Aplicada e Ciência de Dados", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/matematica-aplicada-e-ciencia-de-dados", "sigla": "CMMMI"},
                {"nome": "Doutorado Acadêmico em Matemática Aplicada e Ciência de Dados", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/matematica-aplicada-e-ciencia-de-dados", "sigla": "DMM"},
            ],
        }
    },
    "Historia": {
        "nome": "História",
        "cursos": {
            "Rio de Janeiro": [
                {"nome": "Mestrado Profissional em Bens Culturais e Projetos Sociais", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/bens-culturais-e-projetos-sociais", "sigla": "MPB"},
                {"nome": "Doutorado Profissional em Bens Culturais e Projetos Sociais", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/rio-de-janeiro/bens-culturais-e-projetos-sociais", "sigla": "DPBCP"},
                {"nome": "Mestrado Acadêmico em História, Política e Bens Culturais", "url": "https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/historia-politica-e-bens-culturais", "sigla": "CMH"},
                {"nome": "Doutorado Acadêmico em História, Política e Bens Culturais", "url": "https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/historia-politica-e-bens-culturais", "sigla": "CDH"},
            ],
        }
    },
}


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def configurar_cliente_openai() -> Optional[openai.OpenAI]:
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[ERRO] Arquivo {CAMINHO_CHAVE_OPENAI} não encontrado.")
            return None
        with open(CAMINHO_CHAVE_OPENAI, 'r') as f:
            api_key = f.read().strip()
        client = openai.OpenAI(api_key=api_key)
        client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": "Teste"}], max_tokens=10)
        print("[OK] Cliente OpenAI configurado!")
        return client
    except Exception as e:
        print(f"[ERRO] OpenAI: {e}")
        return None


def garantir_paragrafos(texto: str) -> str:
    """Garante 2 parágrafos separados por <br><br>."""
    if not texto:
        return texto
    texto = re.sub(r'<br\s*/?>\s*<br\s*/?>', '\n\n', texto)
    texto = texto.replace('<br>', '\n').replace('<br/>', '\n')
    blocos = [b.strip() for b in texto.split('\n\n') if b.strip()]
    if len(blocos) < 2:
        blocos = [b.strip() for b in texto.split('\n') if b.strip()]
    if len(blocos) < 2:
        texto_limpo = ' '.join(blocos)
        frases = texto_limpo.replace('. ', '.|').split('|')
        frases = [f.strip() for f in frases if f.strip()]
        if len(frases) >= 2:
            t = max(1, len(frases) // 2)
            blocos = [' '.join(frases[:t]), ' '.join(frases[t:])]
    if len(blocos) > 2:
        meio = len(blocos) // 2
        blocos = [' '.join(blocos[:meio]), ' '.join(blocos[meio:])]
    return '<br><br>'.join([b.strip() for b in blocos[:2] if b.strip()])


def gerar_conteudo_ia(client, system_prompt: str, user_prompt: str) -> Optional[str]:
    """Gera conteúdo via OpenAI e limpa a saída."""
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            temperature=0.4, max_tokens=1500
        )
        conteudo = resp.choices[0].message.content.strip()
        if '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].replace('html', '').strip()
        conteudo = conteudo.replace(' – ', '. ').replace(' — ', '. ')
        # Remover saudações duplicadas que a IA possa gerar
        import re as _re
        conteudo = _re.sub(r'(?i)^\s*(Olá|Caro|Prezado|Prezada|Querido|Querida)[^,]*,?\s*(<br\s*/?>)*\s*', '', conteudo).strip()
        # Remover %%Nome%% solto no início (com ou sem vírgula/quebra)
        conteudo = _re.sub(r'^\s*%%Nome%%\s*,?\s*(<br\s*/?>)*\s*', '', conteudo).strip()
        conteudo = conteudo.lstrip(',').strip()
        conteudo = garantir_paragrafos(conteudo)
        return conteudo
    except Exception as e:
        print(f"[ERRO] IA: {e}")
        return None


def construir_url_utm(url_base: str, sigla: str, utm_content: str) -> str:
    """Adiciona UTM params a uma URL."""
    utm = f"utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_{sigla}&utm_content={utm_content}"
    sep = '&' if '?' in url_base else '?'
    return f"{url_base}{sep}{utm}"


# ============================================================================
# TEMPLATES HTML
# ============================================================================

BARRA_DICOM = """<!--Barra DICOM 2026 Portugues-->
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

FOOTER_CONTATO = """<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">
<tr><td width="50" height="20"></td><td width="320"></td><td width="30"></td><td width="150"></td><td width="50"></td></tr>
<tr>
  <td width="50"></td>
  <td width="300" align="left"><p style="font-family: Arial, sans-serif; color: #003a78; font-size: 16px; line-height: 23px; margin: 0;">Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail <a href="mailto:faleconosco@fgv.br" style="color: #002d4b;"><strong>faleconosco@fgv.br</strong></a> ou pelo telefone <strong style="color: #002d4b;">0800-334-4444</strong></p></td>
  <td width="50"></td>
  <td width="150"><a href="https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0" target="_blank"><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png" width="150" height="auto" style="display: block; border: 0;"/></a></td>
  <td width="50"></td>
</tr>
<tr><td width="50" height="20"></td><td width="320"></td><td width="30"></td><td width="150"></td><td width="50"></td></tr>
</table>"""

FOOTER_IMG = """<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td height="30"></td></tr>
  <tr><td><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/10268_mestrado/DPE/inscricao/images/footer.png" width="600" height="auto" style="display: block; border: 0;"/></td></tr>
</table>"""


def html_engajados(titulo: str, conteudo: str, url_botao: str, texto_botao: str = "INSCREVA-SE", header_url: str = None) -> str:
    _h = header_url or NOVA_URL_HEADER
    return f'''<!doctype html>
<html>
<head><meta charset="utf-8"><title>FGV - {titulo}</title></head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td><img src="{_h}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="50"></td>
    <td width="500"><p style="font-family: Arial, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;"><strong style="color: #002D4B; font-size: 18px;">{titulo}</strong><br><br>
    Olá, {CAMPO_NOME},<br><br>{conteudo}</p></td>
    <td width="50"></td>
  </tr>
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50"></td><td width="500" height="40"></td><td width="50"></td></tr>
  <tr>
    <td width="200"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, sans-serif; font-size: 18px; line-height: 21px; margin: 0; text-align: center; color: #FFFFFF;"><strong><a href="{url_botao}" target="_blank" style="text-decoration: none; color: #FFFFFF;">{texto_botao}</a></strong></p></td>
    <td width="200"></td>
  </tr>
  <tr><td width="50"></td><td width="500" height="30"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50"></td><td width="500" height="1" bgcolor="#002D4D"></td><td width="50"></td></tr>
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
</table>
{FOOTER_CONTATO}
{FOOTER_IMG}
{BARRA_DICOM}
</body>
</html>'''


def html_cadastrados(titulo: str, conteudo: str, url_botao: str, header_url: str = None) -> str:
    _h = header_url or NOVA_URL_HEADER
    return f'''<!doctype html>
<html>
<head><meta charset="utf-8"><title>FGV - {titulo}</title></head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td><img src="{_h}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="50"></td>
    <td width="500"><p style="font-family: Arial, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;">
    <strong style="color: #002D4B; font-size: 18px;">{titulo}</strong><br><br>
    Olá, {CAMPO_NOME},<br><br>{conteudo}</p></td>
    <td width="50"></td>
  </tr>
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="150"></td>
    <td width="300" height="45" bgcolor="#002D4D"><p style="font-family: Arial, sans-serif; font-size: 16px; line-height: 45px; margin: 0; text-align: center;">
    <strong><a href="{url_botao}" target="_blank" style="text-decoration: none; color: #FFFFFF;" alias="Clique_{CAMPO_SIGLA}">FINALIZE SUA INSCRIÇÃO</a></strong></p></td>
    <td width="150"></td>
  </tr>
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50"></td><td width="500" height="1" bgcolor="#002D4D"></td><td width="50"></td></tr>
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
</table>
{FOOTER_CONTATO}
{FOOTER_IMG}
{BARRA_DICOM}
</body>
</html>'''


def gerar_secao_praca_area(nome_praca: str, cursos: list, utm_content: str) -> str:
    """Gera seção de praça com botões de cursos em grid 2 colunas."""
    if not cursos:
        return ""
    html = f'''<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
<tr><td width="50"></td><td width="500"><p style="font-family: Arial, sans-serif; font-size: 18px; line-height: 1.2; margin: 0; color: #002d4b;"><strong>{nome_praca}</strong></p></td><td width="50"></td></tr>
<tr><td width="50"></td><td width="500" height="15"></td><td width="50"></td></tr>
<tr><td width="50"></td><td width="500" height="1" bgcolor="#002d4b"></td><td width="50"></td></tr>
<tr><td width="50" height="15"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
'''
    # Grid 2 colunas
    for i in range(0, len(cursos), 2):
        c1 = cursos[i]
        url1 = construir_url_utm(c1['url'], c1['sigla'], utm_content)
        if i + 1 < len(cursos):
            c2 = cursos[i + 1]
            url2 = construir_url_utm(c2['url'], c2['sigla'], utm_content)
            html += f'''<tr>
<td width="50"></td>
<td width="245" height="60" bgcolor="#002d4d" style="padding: 8px 10px;"><p style="font-family: Arial, sans-serif; font-size: 12px; line-height: 1.3; margin: 0; color: #ffffff;"><a href="{url1}" target="_blank" alias="{c1['sigla']}" style="text-decoration: none; text-transform: uppercase; color:#ffffff;"><strong>{c1['nome'].upper()}</strong></a></p></td>
<td width="10"></td>
<td width="245" height="60" bgcolor="#002d4d" style="padding: 8px 10px;"><p style="font-family: Arial, sans-serif; font-size: 12px; line-height: 1.3; margin: 0; color: #ffffff;"><a href="{url2}" target="_blank" alias="{c2['sigla']}" style="text-decoration: none; text-transform: uppercase; color:#ffffff;"><strong>{c2['nome'].upper()}</strong></a></p></td>
<td width="50"></td>
</tr>
<tr><td colspan="5" height="5"></td></tr>
'''
        else:
            # Curso ímpar sozinho na última linha - mesmo tamanho de meia coluna
            html += f'''<tr>
<td width="50"></td>
<td width="245" height="60" bgcolor="#002d4d" style="padding: 8px 10px;"><p style="font-family: Arial, sans-serif; font-size: 12px; line-height: 1.3; margin: 0; color: #ffffff;"><a href="{url1}" target="_blank" alias="{c1['sigla']}" style="text-decoration: none; text-transform: uppercase; color:#ffffff;"><strong>{c1['nome'].upper()}</strong></a></p></td>
<td width="10"></td>
<td width="245"></td>
<td width="50"></td>
</tr>
<tr><td colspan="5" height="5"></td></tr>
'''
    html += '</table>\n'
    return html


# ============================================================================
# GERADORES DE PEÇAS
# ============================================================================

SYSTEM_BASE = """Especialista em email marketing para FGV (Fundação Getulio Vargas).
REGRAS CRÍTICAS:
- PROIBIDO iniciar com saudação (sem "Olá", "Caro", "Prezado" etc.) - a saudação JÁ EXISTE no template HTML
- PROIBIDO incluir botões, links ou CTAs no texto (já existe botão separado)
- PROIBIDO incluir despedidas ou assinaturas
- O texto deve ser CURTO e DIRETO, sem enrolação
- Escreva EXATAMENTE 2 parágrafos CURTOS (2-3 frases cada), separados por <br><br>
- Formato obrigatório: Parágrafo1<br><br>Parágrafo2
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques
- NÃO use travessões (–, —). Use pontos finais
- Tom profissional, motivador e elegante"""


def gerar_aviseme(client) -> int:
    """Gera 1 peça Avise-me."""
    print("\n" + "=" * 60)
    print("NÍVEL 0: AVISE-ME")
    print("=" * 60)
    
    desc = "aviseme"
    url = LINK_AVISEME.format(desc=desc)
    
    system = SYSTEM_BASE + f"""
CONTEXTO: Email para leads que se cadastraram no Avise-me (sem processo seletivo aberto).
O objetivo é nutrir o lead até a abertura das inscrições.
Campos: {CAMPO_NOME}. NÃO mencione curso específico, fale da FGV de forma geral."""

    prompt = "Crie email de boas-vindas para lead que se inscreveu no Avise-me da FGV. Destacar a tradição FGV, benefícios de um Mestrado/Doutorado, e que será avisado sobre abertura de inscrições."
    
    conteudo = gerar_conteudo_ia(client, system, prompt)
    if not conteudo:
        print("[ERRO] Falha ao gerar conteúdo Avise-me")
        return 0
    
    titulo = "A FGV está de olho no seu futuro"
    html = html_engajados(titulo, conteudo, url, "QUERO SABER MAIS")
    html, assunto = processar_html_completo(html, client, tema="Avise-me")
    
    nome_arquivo = f"MU_TODOS_2026-AVISEME_26331_{desc}_Avise-me_V0_Regular.html"
    caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"[OK] {nome_arquivo} | Assunto: {assunto}")
    return 1


def gerar_areas_conhecimento(client) -> int:
    """Gera 1 peça por área de conhecimento (6 total)."""
    print("\n" + "=" * 60)
    print("NÍVEL 1: ÁREAS DE CONHECIMENTO")
    print("=" * 60)
    
    gerados = 0
    desc = "area-conhecimento"
    
    for sigla_area, dados in AREAS_CONHECIMENTO.items():
        nome_area = dados["nome"]
        print(f"\n[INFO] Gerando: {nome_area} ({sigla_area})")
        
        system = SYSTEM_BASE + f"""
CONTEXTO: Email sobre a área de {nome_area} na FGV.
Apresentar a área, seus diferenciais e convidar a conhecer os cursos.
Campos: {CAMPO_NOME}. A área é {nome_area}."""

        prompt = f"Crie email apresentando a área de {nome_area} da FGV. Destacar relevância da área, diferenciais dos programas FGV nesta área, e convidar a conhecer os cursos disponíveis."
        
        conteudo = gerar_conteudo_ia(client, system, prompt)
        if not conteudo:
            print(f"[ERRO] Falha: {nome_area}")
            continue
        
        # Montar seções de cursos por praça
        secao_cursos = ""
        for praca, cursos in dados["cursos"].items():
            secao_cursos += gerar_secao_praca_area(praca, cursos, desc)
        
        titulo = f"Descubra os programas de {nome_area} na FGV"

        # Header: busca na aba "Áreas de Conhecimento" pelo nome da área (uppercase)
        header_area = HEADERS_AREAS.get(nome_area.upper(), NOVA_URL_HEADER)

        # Template especial para áreas (com seção de cursos)
        html = f'''<!doctype html>
<html>
<head><meta charset="utf-8"><title>FGV - {titulo}</title></head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td><img src="{header_area}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="50"></td>
    <td width="500"><p style="font-family: Arial, sans-serif; font-size: 20px; line-height: 25px; margin: 0; color: #003a79;"><strong>{titulo}</strong></p></td>
    <td width="50"></td>
  </tr>
  <tr><td width="50"></td><td width="500" height="20"></td><td width="50"></td></tr>
  <tr>
    <td width="50"></td>
    <td width="500"><p style="font-family: Arial, sans-serif; font-size: 14px; line-height: 21px; margin: 0; color: #5c5b5f;">Olá, {CAMPO_NOME},<br><br>{conteudo}</p></td>
    <td width="50"></td>
  </tr>
  <tr><td width="50"></td><td width="500" height="30"></td><td width="50"></td></tr>
</table>
{secao_cursos}
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
</table>
{FOOTER_CONTATO}
{FOOTER_IMG}
{BARRA_DICOM}
</body>
</html>'''
        
        html, assunto = processar_html_completo(html, client, tema=nome_area)
        
        nome_arquivo = f"MU_{sigla_area}_2026_26331_{desc}_HUB_V0_Regular.html"
        caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
        with open(caminho, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"[OK] {nome_arquivo} | Assunto: {assunto}")
        gerados += 1
    
    return gerados


def gerar_engajados_m1(client) -> int:
    """Gera 1 peça genérica Engajados M1 (abertura de inscrições)."""
    print("\n" + "=" * 60)
    print("NÍVEL 2 - MOMENTO 1: ENGAJADOS (Abertura)")
    print("=" * 60)
    
    desc = "abertura-inscricoes"
    url = LINK_ENGAJADOS.format(desc=desc)
    
    system = SYSTEM_BASE + f"""
CONTEXTO: Email de ABERTURA DE INSCRIÇÕES para leads engajados (primeiros 20 dias).
O lead demonstrou interesse. As inscrições acabaram de abrir.
Campos: {CAMPO_NOME}, {CAMPO_NOME_CURSO}, FGV {CAMPO_ESCOLA}.
Tom: Entusiasmado, acolhedor. Destacar que as inscrições estão abertas."""

    prompt = f"Crie email anunciando ABERTURA DE INSCRIÇÕES para {CAMPO_NOME_CURSO} na FGV {CAMPO_ESCOLA}. Reconhecer o interesse, apresentar o programa e convidar para se inscrever."
    
    conteudo = gerar_conteudo_ia(client, system, prompt)
    if not conteudo:
        print("[ERRO] Falha ao gerar Engajados M1")
        return 0
    
    titulo = f"Inscrições abertas: {CAMPO_NOME_CURSO}"
    html = html_engajados(titulo, conteudo, url, header_url=NOVA_URL_HEADER)
    html, assunto = processar_html_completo(html, client, tema="Abertura Inscrições Engajados")
    
    nome_arquivo = f"MU_M1-Todos_2026_26331_{desc}_Engajados_V0_Regular.html"
    caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"[OK] {nome_arquivo} | Assunto: {assunto}")
    return 1


def gerar_engajados_m2(client) -> int:
    """Gera 1 peça genérica Engajados M2 (meio de processo)."""
    print("\n" + "=" * 60)
    print("NÍVEL 2 - MOMENTO 2: ENGAJADOS (Meio de Processo)")
    print("=" * 60)
    
    desc = "meio-processo"
    url = LINK_ENGAJADOS.format(desc=desc)
    
    system = SYSTEM_BASE + f"""
CONTEXTO: Email de MEIO DE PROCESSO para leads engajados.
O lead já sabe das inscrições mas ainda não se inscreveu.
Campos: {CAMPO_NOME}, {CAMPO_NOME_CURSO}, FGV {CAMPO_ESCOLA}.
Tom: Motivador, destacar diferenciais e benefícios concretos."""

    prompt = f"Crie email de reforço para {CAMPO_NOME_CURSO} na FGV {CAMPO_ESCOLA}. Destacar diferenciais do programa, corpo docente, networking e impacto na carreira. Incentivar inscrição."
    
    conteudo = gerar_conteudo_ia(client, system, prompt)
    if not conteudo:
        print("[ERRO] Falha ao gerar Engajados M2")
        return 0
    
    titulo = f"Conheça os diferenciais do {CAMPO_NOME_CURSO}"
    html = html_engajados(titulo, conteudo, url, header_url=NOVA_URL_HEADER)
    html, assunto = processar_html_completo(html, client, tema="Meio Processo Engajados")
    
    nome_arquivo = f"MU_M2-GENERICO_262_26331_{desc}_Engajados_V0_Regular.html"
    caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"[OK] {nome_arquivo} | Assunto: {assunto}")
    return 1


def gerar_engajados_m3(client) -> int:
    """Gera 1 peça genérica Engajados M3 (últimas semanas)."""
    print("\n" + "=" * 60)
    print("NÍVEL 2 - MOMENTO 3: ENGAJADOS (Últimas Semanas)")
    print("=" * 60)
    
    desc = "ultimas-semanas"
    url = LINK_ENGAJADOS.format(desc=desc)
    
    system = SYSTEM_BASE + f"""
CONTEXTO: Email de ÚLTIMAS SEMANAS para leads engajados (20 dias finais).
O prazo de inscrição está acabando. Criar urgência elegante.
Campos: {CAMPO_NOME}, {CAMPO_NOME_CURSO}, FGV {CAMPO_ESCOLA}, {CAMPO_DATA_FINAL}.
Tom: Urgente mas elegante. Sem desespero."""

    prompt = f"Crie email de ÚLTIMAS SEMANAS para inscrição no {CAMPO_NOME_CURSO} na FGV {CAMPO_ESCOLA}. Prazo até {CAMPO_DATA_FINAL}. Urgência elegante. Destacar que oportunidade está se encerrando."
    
    conteudo = gerar_conteudo_ia(client, system, prompt)
    if not conteudo:
        print("[ERRO] Falha ao gerar Engajados M3")
        return 0
    
    titulo = f"Últimas semanas: {CAMPO_NOME_CURSO}"
    html = html_engajados(titulo, conteudo, url, header_url=NOVA_URL_HEADER)
    html, assunto = processar_html_completo(html, client, tema="Últimas Semanas Engajados")
    
    nome_arquivo = f"MU_M3-Todos_2026_26331_{desc}_Engajados_V0_Regular.html"
    caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"[OK] {nome_arquivo} | Assunto: {assunto}")
    return 1


def gerar_cadastrados_m1(client) -> int:
    """Gera 1 peça genérica Cadastrados M1 (abertura de inscrições)."""
    print("\n" + "=" * 60)
    print("NÍVEL 3 - MOMENTO 1: CADASTRADOS (Abertura)")
    print("=" * 60)
    
    desc = "abertura-inscricoes"
    url = LINK_CADASTRADOS.format(desc=desc)
    
    system = SYSTEM_BASE + f"""
CONTEXTO: Email para leads CADASTRADOS (já iniciaram inscrição mas não finalizaram).
CTA: FINALIZE SUA INSCRIÇÃO.
Campos: {CAMPO_NOME}, {CAMPO_NOME_CURSO}, FGV {CAMPO_ESCOLA}.
Tom: Motivador, lembrar que já deu o primeiro passo."""

    prompt = f"Crie email para lead que JÁ INICIOU cadastro no {CAMPO_NOME_CURSO} na FGV {CAMPO_ESCOLA} mas não finalizou. Reconhecer o interesse, motivar a finalização, destacar benefícios."
    
    conteudo = gerar_conteudo_ia(client, system, prompt)
    if not conteudo:
        print("[ERRO] Falha ao gerar Cadastrados M1")
        return 0
    
    titulo = f"Complete sua inscrição no {CAMPO_NOME_CURSO}"
    html = html_cadastrados(titulo, conteudo, url, header_url=NOVA_URL_HEADER)
    html, assunto = processar_html_completo(html, client, tema="Abertura Cadastrados")
    
    nome_arquivo = f"MU_M1-Todos_2026_26331_{desc}_Cadastrados_V0_Regular.html"
    caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"[OK] {nome_arquivo} | Assunto: {assunto}")
    return 1


def gerar_cadastrados_m3(client) -> int:
    """Gera 1 peça genérica Cadastrados M3 (últimas semanas)."""
    print("\n" + "=" * 60)
    print("NÍVEL 3 - MOMENTO 3: CADASTRADOS (Últimas Semanas)")
    print("=" * 60)
    
    desc = "ultimas-semanas"
    url = LINK_CADASTRADOS.format(desc=desc)
    
    system = SYSTEM_BASE + f"""
CONTEXTO: Email de ÚLTIMAS SEMANAS para leads CADASTRADOS (não finalizaram).
CTA: FINALIZE SUA INSCRIÇÃO. Urgência elegante.
Campos: {CAMPO_NOME}, {CAMPO_NOME_CURSO}, FGV {CAMPO_ESCOLA}, {CAMPO_DATA_FINAL}.
Tom: Urgente mas elegante. Lembrar que já iniciou o processo."""

    prompt = f"Crie email de ÚLTIMAS SEMANAS para lead que JÁ INICIOU cadastro no {CAMPO_NOME_CURSO} mas não finalizou. Prazo até {CAMPO_DATA_FINAL}. Urgência elegante. Incentivar finalização."
    
    conteudo = gerar_conteudo_ia(client, system, prompt)
    if not conteudo:
        print("[ERRO] Falha ao gerar Cadastrados M3")
        return 0
    
    titulo = f"Últimas semanas para finalizar: {CAMPO_NOME_CURSO}"
    html = html_cadastrados(titulo, conteudo, url, header_url=NOVA_URL_HEADER)
    html, assunto = processar_html_completo(html, client, tema="Últimas Semanas Cadastrados")
    
    nome_arquivo = f"MU_M3-Todos_2026_26331_{desc}_Cadastrados_V0_Regular.html"
    caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"[OK] {nome_arquivo} | Assunto: {assunto}")
    return 1


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("=" * 60)
    print("FLUXO UNIFICADO - GERAÇÃO DE HTMLs MESTRADO UNIFICADO")
    print("=" * 60)
    print()
    
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] OpenAI não configurado. Abortando.")
        return
    
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída: {PASTA_SAIDA}")
    
    total = 0
    
    # 1. Avise-me
    total += gerar_aviseme(client)
    
    # 2. Áreas de Conhecimento
    total += gerar_areas_conhecimento(client)
    
    # 3. Engajados M1
    total += gerar_engajados_m1(client)
    
    # 4. Engajados M2
    total += gerar_engajados_m2(client)
    
    # 5. Engajados M3
    total += gerar_engajados_m3(client)
    
    # 6. Cadastrados M1
    total += gerar_cadastrados_m1(client)
    
    # 7. Cadastrados M3
    total += gerar_cadastrados_m3(client)
    
    # Resumo
    print("\n" + "=" * 60)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 60)
    print(f"Total de peças geradas: {total}")
    print(f"Pasta de saída: {PASTA_SAIDA}")
    print()
    
    if total > 0:
        print("[INFO] Arquivos gerados:")
        for arq in sorted(os.listdir(PASTA_SAIDA)):
            if arq.endswith('.html'):
                print(f"  - {arq}")


if __name__ == "__main__":
    main()
