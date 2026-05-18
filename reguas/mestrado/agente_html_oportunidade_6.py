#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - Oportunidade de Inscrição
==============================================

Este script:
1. Lê o arquivo Excel com dados dos cursos
2. Extrai informações sobre prazos de inscrição
3. Gera emails HTML focados na oportunidade de inscrição
4. Enfatiza decisão estratégica de carreira
5. Destaca desenvolvimento intelectual e profissional

Autor: Agente de Email Marketing - Oportunidade de Inscrição
Data: 2025
"""

import os
from datetime import datetime
from typing import Dict, List, Optional
import openai
import pandas as pd
import unicodedata
import re

# Importar módulo MPGC
from mpgc_module import gerar_quadro_mpgc_linhas, is_mpgc_principal, get_url_mpgc_linha
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_OPORTUNIDADE_INSCRICAO"

# Nova URL da imagem header
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"

# Email de contato
EMAIL_CONTATO = "faleconosco@fgv.br"

# Caminho do arquivo Excel com dados dos cursos
CAMINHO_EXCEL_CURSOS = "Banco_de_videos_e_thumbs_Mestradao.xlsx"

# Caminho do arquivo Excel com URLs dos cursos
CAMINHO_EXCEL_VIDEOS = r"C:\Users\sicri\OneDrive\Documentos\PTK\FGV\PROJETOS\HTML\Banco_de_videos_e_thumbs_Mestradao.xlsx"

# Caminho do arquivo de chave OpenAI
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# HTML template completo
HTML_TEMPLATE = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV - Inscrições Abertas</title>
</head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td><img src="{NOVA_URL_HEADER}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td>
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
    <td width="500" height="auto"><p style="font-family: Arial, verdana, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;"><strong style="color: #002D4B; font-size: 18px;">{{{{TITULO_CURSO}}}}</strong><br><br>
    Olá, #NOME,
    <br><br>
    {{{{CONTEUDO_INSCRICAO}}}}
    </p></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="30"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
{{{{SECAO_BOTOES}}}}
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
</html>"""

# ========== QUADRO MPGC - LINHAS DE ATUAÇÃO ==========
# Este quadro substitui o botão INSCREVA-SE apenas para o curso principal MPGC
# (Mestrado Profissional em Gestão para a Competitividade)

MPGC_LINHAS_ATUACAO = [
    {"nome": "Gestão da Saúde", "url": "https://mestrado-doutorado.fgv.br/gestao-da-saude", "icone": "{ICON_GESTAO_SAUDE}"},
    {"nome": "Gestão de Supply Chain", "url": "https://mestrado-doutorado.fgv.br/gestao-de-supply-chain", "icone": "{ICON_SUPPLY_CHAIN}"},
    {"nome": "Gestão de Pessoas", "url": "https://mestrado-doutorado.fgv.br/gestao-de-pessoas", "icone": "{ICON_GESTAO_PESSOAS}"},
    {"nome": "Gestão de Marketing, Crescimento e Experiência do Consumidor", "url": "https://mestrado-doutorado.fgv.br/gestao-de-marketing", "icone": "{ICON_MARKETING}"},
    {"nome": "Tecnologia da Informação", "url": "https://mestrado-doutorado.fgv.br/tecnologia-da-informacao", "icone": "{ICON_TI}"},
    {"nome": "Finanças e Controladoria", "url": "https://mestrado-doutorado.fgv.br/financas-e-controladoria", "icone": "{ICON_FINANCAS}"},
    {"nome": "Sustentabilidade", "url": "https://mestrado-doutorado.fgv.br/sustentabilidade", "icone": "{ICON_SUSTENTABILIDADE}"},
    {"nome": "Inovação Corporativa", "url": "https://mestrado-doutorado.fgv.br/inovacao-corporativa", "icone": "{ICON_INOVACAO}"},
]

def gerar_quadro_mpgc_linhas() -> str:
    """Gera o HTML do quadro com as 8 linhas de atuação do MPGC."""
    linhas_html = ""
    for linha in MPGC_LINHAS_ATUACAO:
        linhas_html += f"""
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="{linha['icone']}" width="30" height="30" alt="{linha['nome']}" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      {linha['nome']}
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="{linha['url']}" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>"""
    
    return f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<table width="500" border="0" cellpadding="0" cellspacing="0" align="center" style="border: 1px solid #E0E0E0;">
  <tr>
    <td colspan="3" style="font-family: Arial, sans-serif; font-size: 16px; color: #003A78; font-weight: bold; padding: 15px 10px; background-color: #F5F5F5;">
      CONHEÇA AS OITO LINHAS DE ATUAÇÃO:
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#002D4D"></td></tr>
{linhas_html}
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>"""

def is_mpgc_principal(nome_curso: str) -> bool:
    """
    Verifica se o curso é exatamente MPGC principal (sem sub-linha).
    Retorna True apenas para "Mestrado Profissional em Gestão para a Competitividade"
    e NÃO para as sub-linhas como "MPGC - Gestão de Pessoas".
    """
    if not nome_curso or pd.isna(nome_curso):
        return False
    nome_normalizado = str(nome_curso).strip().lower()
    # Deve conter "gestão para a competitividade" mas NÃO deve ter " - " (indicador de sub-linha)
    return "gestão para a competitividade" in nome_normalizado and " - " not in str(nome_curso)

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


def ler_excel_cursos() -> Optional[pd.DataFrame]:
    """Lê o arquivo Excel com dados dos cursos."""
    try:
        if not os.path.exists(CAMINHO_EXCEL_CURSOS):
            print(f"[ERRO] Arquivo Excel de cursos não encontrado: {CAMINHO_EXCEL_CURSOS}")
            return None
        
        print(f"[INFO] Lendo arquivo Excel de cursos: {CAMINHO_EXCEL_CURSOS}")
        df_cursos = pd.read_excel(CAMINHO_EXCEL_CURSOS, sheet_name='Programas', engine='openpyxl')


        # Criar chave composta (nome do curso + praça) como guardrail
        df_cursos['chave_composta'] = df_cursos['Nome do Programa'].astype(str) + ' - ' + df_cursos['PRAÇA'].astype(str)
        print(f"[OK] {len(df_cursos)} cursos carregados")
        return df_cursos
    except Exception as e:
        print(f"[ERRO] Erro ao ler arquivo Excel de cursos: {e}")
        return None


def ler_excel_urls() -> Optional[pd.DataFrame]:
    """Lê o arquivo Excel com URLs dos cursos."""
    try:
        if not os.path.exists(CAMINHO_EXCEL_VIDEOS):
            print(f"[AVISO] Arquivo Excel de URLs não encontrado: {CAMINHO_EXCEL_VIDEOS}")
            return None
        
        print(f"[INFO] Lendo arquivo Excel de URLs: {os.path.basename(CAMINHO_EXCEL_VIDEOS)}")
        df_urls = pd.read_excel(CAMINHO_EXCEL_VIDEOS, engine='openpyxl')
        print(f"[OK] Arquivo de URLs lido com sucesso!")
        return df_urls
    except Exception as e:
        print(f"[AVISO] Erro ao ler arquivo Excel de URLs: {e}")
        return None


def limpar_nome_curso(nome_curso: str) -> str:
    """Limpa o nome do curso removendo prefixos de cidade e sufixos entre parênteses."""
    nome_limpo = str(nome_curso).strip()
    
    if '_' in nome_limpo:
        nome_limpo = nome_limpo.split('_', 1)[1]
    
    nome_limpo = re.sub(r'\s*\([^)]*\)\s*$', '', nome_limpo)
    
    return nome_limpo.lower().strip()


def extrair_data_limite(texto_curso: str) -> Optional[str]:
    """
    Extrai a data limite de inscrição do texto do curso.
    Procura por padrões como: "até 15/03/2025", "prazo: 20/04/2025", etc.
    """
    # Padrões de data: dd/mm/yyyy, dd/mm/yy
    padroes_data = [
        r'até\s+(\d{1,2}/\d{1,2}/\d{4})',
        r'prazo[:\s]+(\d{1,2}/\d{1,2}/\d{4})',
        r'inscrições até[:\s]+(\d{1,2}/\d{1,2}/\d{4})',
        r'limite[:\s]+(\d{1,2}/\d{1,2}/\d{4})',
        r'encerram[:\s]+(\d{1,2}/\d{1,2}/\d{4})',
        r'(\d{1,2}/\d{1,2}/\d{4})',  # Qualquer data no formato dd/mm/yyyy
    ]
    
    texto_lower = texto_curso.lower()
    
    for padrao in padroes_data:
        match = re.search(padrao, texto_lower)
        if match:
            data_encontrada = match.group(1) if match.lastindex else match.group(0)
            print(f"[DEBUG] Data limite encontrada: {data_encontrada}")
            return data_encontrada
    
    print("[AVISO] Data limite de inscrição não encontrada no texto")
    return None


def buscar_urls_curso(df_urls: pd.DataFrame, nome_curso: str) -> Dict[str, Optional[str]]:
    """Busca as URLs do curso (Mestrado e/ou Doutorado) no Excel."""
    resultado = {
        'url_mestrado': None, 
        'url_doutorado': None,
        'url_inscricao': None
    }
    
    if df_urls is None or df_urls.empty:
        return resultado
    
    colunas = df_urls.columns.tolist()
    
    coluna_programa = None
    for col in colunas:
        col_lower = col.lower()
        if 'programa' in col_lower or 'curso' in col_lower or 'nome' in col_lower:
            coluna_programa = col
            break
    
    if not coluna_programa:
        return resultado
    
    coluna_url_mestrado = None
    coluna_url_doutorado = None
    
    for col in colunas:
        col_lower = col.lower()
        if 'url' in col_lower and 'curso' in col_lower and 'mestrado' in col_lower:
            coluna_url_mestrado = col
        elif 'url' in col_lower and 'curso' in col_lower and 'doutorado' in col_lower:
            coluna_url_doutorado = col
    
    nome_curso_limpo = limpar_nome_curso(nome_curso)
    
    match = df_urls[df_urls[coluna_programa].astype(str).str.lower().str.strip() == nome_curso_limpo]
    
    if match.empty:
        match = df_urls[df_urls[coluna_programa].astype(str).str.lower().str.contains(nome_curso_limpo, na=False, regex=False)]
    
    if match.empty:
        for idx, row in df_urls.iterrows():
            programa_valor = str(row[coluna_programa]).lower().strip()
            if nome_curso_limpo in programa_valor or programa_valor in nome_curso_limpo:
                match = df_urls.iloc[[idx]]
                break
    
    if not match.empty:
        if coluna_url_mestrado:
            url_mestrado = match.iloc[0][coluna_url_mestrado]
            if pd.notna(url_mestrado) and str(url_mestrado).strip() and str(url_mestrado).strip().lower() != 'nan':
                url_final = str(url_mestrado).strip()
                if url_final.lower().startswith(('http://', 'https://')):
                    resultado['url_mestrado'] = url_final
        
        if coluna_url_doutorado:
            url_doutorado = match.iloc[0][coluna_url_doutorado]
            if pd.notna(url_doutorado) and str(url_doutorado).strip() and str(url_doutorado).strip().lower() != 'nan':
                url_final = str(url_doutorado).strip()
                if url_final.lower().startswith(('http://', 'https://')):
                    resultado['url_doutorado'] = url_final
    
    return resultado


def gerar_secao_botoes(urls_curso: Dict[str, Optional[str]], nome_curso: str) -> str:
    """Gera a seção de botões com apenas o botão INSCREVA-SE centralizado.
    Para MPGC principal, retorna o quadro com as 8 linhas de atuação."""
    # Converter nome_curso para string de forma segura (evita erro com NaN/float)
    nome_curso_str = str(nome_curso) if pd.notna(nome_curso) else ""
    
    # ========== VERIFICAÇÃO MPGC ==========
    # Se for MPGC principal, retorna o quadro de linhas de atuação
    if is_mpgc_principal(nome_curso_str):
        print(f"[INFO MPGC] Curso identificado como MPGC principal. Gerando quadro de linhas de atuação...")
        return gerar_quadro_mpgc_linhas()

    # ========== VERIFICAÇÃO MPGC SUB-LINHA ==========
    # Se for uma linha do MPGC, usar URL específica da linha
    url_mpgc_linha = get_url_mpgc_linha(nome_curso_str)
    if url_mpgc_linha:
        print(f"[INFO MPGC] Curso identificado como linha MPGC. Usando URL específica: {url_mpgc_linha}")
        return f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_mpgc_linha}" target="_blank" style="text-decoration: none; color: #FFFFFF;">INSCREVA-SE</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>"""

    # ========== BOTÃO INSCREVA-SE PADRÃO ==========
    nome_normalizado = unicodedata.normalize('NFKD', nome_curso_str.lower()).encode('ASCII', 'ignore').decode('ASCII')
    
    tem_mestrado_nome = ('mestrado' in nome_normalizado or 'master' in nome_normalizado)
    tem_doutorado_nome = ('doutorado' in nome_normalizado)
    
    tem_url_mestrado = urls_curso.get('url_mestrado') is not None
    tem_url_doutorado = urls_curso.get('url_doutorado') is not None
    
    print(f"[DEBUG BOTÕES] Nome: {nome_curso}")
    print(f"[DEBUG BOTÕES] Mestrado no nome: {tem_mestrado_nome}, Doutorado no nome: {tem_doutorado_nome}")
    print(f"[DEBUG BOTÕES] URL Mestrado: {tem_url_mestrado}, URL Doutorado: {tem_url_doutorado}")
    
    # Determinar a URL do curso para o botão INSCREVA-SE
    if tem_doutorado_nome or tem_url_doutorado:
        url_inscricao = urls_curso.get('url_doutorado') or "https://mestrado-doutorado.fgv.br/"
    elif tem_mestrado_nome or tem_url_mestrado:
        url_inscricao = urls_curso.get('url_mestrado') or "https://mestrado-doutorado.fgv.br/"
    else:
        url_inscricao = urls_curso.get('url_mestrado') or urls_curso.get('url_doutorado') or "https://mestrado-doutorado.fgv.br/"
    
    print(f"[DEBUG BOTÕES] URL de inscrição: {url_inscricao}")
    
    # Retornar botão INSCREVA-SE centralizado (largura fixa 200px)
    return f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_inscricao}" target="_blank" style="text-decoration: none; color: #FFFFFF;">INSCREVA-SE</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>"""


def obter_sigla_escola(praca, escola_planilha):
    """
    Mapeia a escola correta usando chave composta (praça + escola da planilha).
    Corrige o problema de cursos de Brasília que estavam sendo gerados com FGV EESP.

    Args:
        praca: Praça/localização do curso
        escola_planilha: Escola que vem da planilha

    Returns:
        Sigla correta da escola
    """
    # Normalizar praça
    praca_norm = str(praca).strip().upper()

    # Mapeamento baseado em chave composta (praça + escola)
    # Correção específica para cursos de Brasília com FGV EPPGE
    if 'BRASÍLIA' in praca_norm or 'BRASILIA' in praca_norm:
        if 'FGV EPPGE' in str(escola_planilha).upper() or 'EPPGE' in str(escola_planilha).upper():
            return 'FGV EPPG'

    # Retornar a sigla da planilha para outros casos
    return escola_planilha

def validar_html_gerado(html_content, nome_curso):
    """
    Valida se o HTML gerado tem conteúdo suficiente e estrutura correta.

    Args:
        html_content: Conteúdo HTML gerado
        nome_curso: Nome do curso para referência

    Returns:
        tuple: (is_valid, error_message)
    """
    if not html_content or len(html_content) < 500:
        return False, "HTML muito curto (menos de 500 caracteres)"

    if "<!doctype html>" not in html_content.lower():
        return False, "Falta declaração DOCTYPE"

    if nome_curso.lower() not in html_content.lower():
        return False, f"Nome do curso '{nome_curso}' não encontrado no HTML"

    if "Olá" not in html_content and "#NOME" not in html_content:
        return False, "Falta saudação no HTML"

    return True, "OK"


def remover_travessoes(texto: str) -> str:
    """
    Remove travessões (em-dash e en-dash) do texto, substituindo por alternativas.
    Isso evita que o texto pareça gerado por IA.
    """
    # Substituir padrões comuns com travessão por alternativas naturais
    # Padrão: "X – Y" onde há um travessão entre duas partes
    texto = re.sub(r'\s*[–—]\s*', '. ', texto)  # Substitui por ponto e espaço
    
    # Remover travessões duplos que possam ter sido criados
    texto = texto.replace('. . ', '. ')
    texto = texto.replace('..', '.')
    
    # Corrigir casos onde o ponto ficou antes de letra minúscula (deveria ser vírgula)
    texto = re.sub(r'\. ([a-záéíóúàèìòùâêîôûãõç])', r', \1', texto)
    
    return texto


def criar_prompt_oportunidade_inscricao(client, txt_curso: str, data_limite: Optional[str], urls_curso: Dict[str, Optional[str]] = None) -> str:
    """
    Cria o prompt para o GPT gerar conteúdo focado em oportunidade de inscrição.
    
    Args:
        client: Cliente OpenAI
        txt_curso: Texto do curso
        data_limite: Data limite de inscrição
        urls_curso: Dicionário com URLs do curso
    
    Returns:
        HTML completo do email gerado
    """
    info_urls = ""
    if urls_curso:
        if urls_curso.get('url_mestrado'):
            info_urls += f"\nURL DO CURSO MESTRADO: {urls_curso['url_mestrado']}"
        if urls_curso.get('url_doutorado'):
            info_urls += f"\nURL DO CURSO DOUTORADO: {urls_curso['url_doutorado']}"
    
    info_data = f"\nDATA LIMITE DE INSCRIÇÃO: {data_limite}" if data_limite else "\nDATA LIMITE: Não especificada no texto"
    
    SYSTEM_PROMPT = f"""
## PERSONA ##
Você é um especialista em comunicação inspiracional focado em motivar profissionais a investirem em seu crescimento pessoal e profissional através da educação.

## CONTEXTUALIZAÇÃO ##
Você receberá informações sobre um curso (Mestrado/Doutorado).
Seu objetivo é criar um email HTML curto e INSPIRADOR que motive o candidato a dar o próximo passo em sua jornada de crescimento.
O foco NÃO é em diferenciais técnicos do curso, mas sim no IMPACTO TRANSFORMADOR na vida do candidato.

## TOM DO EMAIL ##
- INSPIRADOR e MOTIVACIONAL
- Focado no CRESCIMENTO PESSOAL e PROFISSIONAL do candidato
- Linguagem que conecta com os SONHOS e ASPIRAÇÕES do leitor
- NÃO mencionar diferenciais técnicos do curso (metodologia, carga horária, etc.)
- NÃO usar linguagem corporativa fria
- Usar linguagem que toque o emocional e inspire ação

## TAREFA ##
Criar um email HTML focado em:

1. **SONHOS E ASPIRAÇÕES**: Conectar com o que o candidato deseja alcançar
2. **CRESCIMENTO PESSOAL**: Como essa decisão impacta sua vida além do profissional
3. **MOMENTO DE AÇÃO**: Inspirar o candidato a agir agora
4. **TRANSFORMAÇÃO**: A mudança positiva que virá dessa decisão

## TEMPLATE HTML ##
{HTML_TEMPLATE}

## ESTRUTURA DO CONTEÚDO INSPIRADOR ##

O conteúdo DEVE seguir esta estrutura com 3 parágrafos separados por <br><br>:

**Parágrafo 1 - Conexão com Sonhos** (2-4 linhas):
- Começar conectando com os sonhos e aspirações do candidato
- Usar linguagem inspiradora que fale diretamente ao coração
- Mencionar o curso como caminho para realizar esses sonhos
- Exemplo: "Você já imaginou onde quer estar daqui a alguns anos? O <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> pode ser o passo que faltava para transformar suas aspirações em realidade. Esta é sua oportunidade de investir em você mesmo e construir o futuro que sempre sonhou."

<br><br>

**Parágrafo 2 - Crescimento e Transformação** (2-4 linhas):
- Falar sobre o crescimento pessoal e profissional
- Enfatizar a transformação interior que vem com o conhecimento
- Inspirar confiança na capacidade do candidato
- Se houver data limite, mencionar de forma suave
- Exemplo: "Crescer é uma escolha que fazemos todos os dias. Ao dar este passo, você não está apenas buscando um título – está investindo na melhor versão de si mesmo. O conhecimento adquirido vai além da sala de aula: ele transforma a forma como você pensa, lidera e impacta o mundo ao seu redor{'. As inscrições estão abertas até [DATA]' if data_limite else ''}."

<br><br>

**Parágrafo 3 - Convite à Ação Inspirador** (2-4 linhas):
- CTA inspirador e motivacional
- Reforçar que o momento é agora
- Encorajar o candidato a acreditar em si mesmo
- Se houver data limite, mencionar como oportunidade
- Exemplo: "O momento de agir é agora. Não deixe para depois, comece hoje. Inscreva-se{' até [DATA]' if data_limite else ''} e dê o primeiro passo rumo à transformação que você merece. Sua jornada de crescimento começa com uma decisão: escolher investir em você."

## FORMATO EXATO DO CONTEÚDO ##

```
Você já imaginou onde quer estar daqui a alguns anos? O <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> pode ser o passo que faltava para transformar suas aspirações em realidade. [Continuar com texto inspirador sobre sonhos e oportunidade]
<br><br>
Crescer é uma escolha que fazemos todos os dias. [Texto sobre crescimento pessoal e transformação, destacando informações importantes com <font style="color:#002D4B;"><strong>texto</strong></font>]
<br><br>
O momento de agir é agora. [CTA inspirador encorajando a inscrição{' mencionando prazo [DATA] se disponível' if data_limite else ''}]
```

## REGRAS CRÍTICAS ##

1. **OBRIGATÓRIO**: Tom INSPIRADOR e MOTIVACIONAL em todo o email
2. **OBRIGATÓRIO**: Foco no CANDIDATO e seu CRESCIMENTO (não no curso)
3. **OBRIGATÓRIO**: Usar <br><br> entre CADA parágrafo
4. **OBRIGATÓRIO**: Cada parágrafo deve ter 2-4 linhas
5. **OBRIGATÓRIO**: Destacar nome do curso com <font style="color:#002D4B;"><strong>texto</strong></font>
6. **OBRIGATÓRIO**: Mencionar data limite se disponível (de forma inspiradora)
7. **PROIBIDO**: Mencionar diferenciais técnicos (carga horária, metodologia, corpo docente)
8. **PROIBIDO**: Tom corporativo ou frio
9. **PROIBIDO**: Mais de 3 parágrafos
10. **PROIBIDO**: Linguagem de pressão ou urgência agressiva
11. **PROIBIDO**: Usar travessões (– ou —) no texto. NUNCA use construções como "é mais do que X – é Y" ou "não espere – faça". Reescreva usando ponto final, vírgula ou conectivos.

## REGRAS PARA TÍTULO ##

O título deve ser INSPIRADOR e seguir este padrão:

**Se houver data limite:**
- "Transforme seu Futuro: Inscrições Abertas até [Data]"
- "Seu Próximo Passo Começa Aqui - Até [Data]"
- "Invista em Você: [Curso] - Inscrições até [Data]"

**Se não houver data limite:**
- "Transforme seu Futuro com o [Curso]"
- "Seu Próximo Passo Começa Aqui"
- "Invista em Você: Inscrições Abertas"
- "O Futuro que Você Merece Está a um Passo"

O título DEVE:
- Ser INSPIRADOR e MOTIVACIONAL
- Ter no máximo 10 palavras
- Focar no candidato, não no curso
- Incluir data limite se disponível

## EXEMPLO DE CONTEÚDO CORRETO (COM DATA) ##

```
Você já imaginou onde quer estar daqui a alguns anos? O <font style="color:#002D4B;"><strong>Mestrado em Finanças e Economia</strong></font> pode ser o passo que faltava para transformar suas aspirações em realidade. Esta é sua oportunidade de investir em você mesmo e construir o futuro que sempre sonhou.
<br><br>
Crescer é uma escolha que fazemos todos os dias. Ao dar este passo, você não está apenas buscando um título. Você está <font style="color:#002D4B;"><strong>investindo na melhor versão de si mesmo</strong></font>. O conhecimento adquirido transforma a forma como você pensa, lidera e impacta o mundo ao seu redor. As inscrições estão abertas até 15/03/2025.
<br><br>
O momento de agir é agora. Não deixe para depois, comece hoje. <font style="color:#002D4B;"><strong>Inscreva-se até 15/03/2025</strong></font> e dê o primeiro passo rumo à transformação que você merece. Sua jornada de crescimento começa com uma decisão: escolher investir em você.
```

## EXEMPLO DE CONTEÚDO CORRETO (SEM DATA) ##

```
Você já parou para pensar no profissional que deseja se tornar? O <font style="color:#002D4B;"><strong>Doutorado em Administração Pública</strong></font> representa muito mais do que um curso. É uma porta para realizar seu potencial pleno. Esta é sua chance de dar um passo decisivo rumo aos seus sonhos.
<br><br>
A verdadeira transformação começa quando decidimos <font style="color:#002D4B;"><strong>investir em nós mesmos</strong></font>. Cada conhecimento adquirido, cada conexão feita, cada desafio superado constrói não apenas sua carreira, mas quem você é. O crescimento pessoal e profissional caminham juntos nessa jornada.
<br><br>
O futuro que você merece está a um passo de distância. Não deixe para amanhã a decisão que pode transformar sua vida hoje. <font style="color:#002D4B;"><strong>Inscreva-se agora</strong></font> e comece a escrever o próximo capítulo da sua história. Você está pronto para essa transformação?
```

## VALIDAÇÕES FINAIS ##

Antes de retornar o HTML, verifique:
✓ O tom é INSPIRADOR e MOTIVACIONAL
✓ O foco está no CANDIDATO e seu CRESCIMENTO
✓ NÃO há menção a diferenciais técnicos do curso
✓ O conteúdo tem 3 parágrafos separados por <br><br>
✓ Cada parágrafo tem 2-4 linhas
✓ Data limite mencionada de forma inspiradora (se disponível)
✓ CTA claro e motivador no último parágrafo
✓ NÃO há seção de "Encontros com a Coordenação"

## IMPORTANTE SOBRE O RETORNO ##

Você deve retornar o HTML COMPLETO, substituindo:
- {{{{TITULO_CURSO}}}}: Título INSPIRADOR sobre a oportunidade
- {{{{CONTEUDO_INSCRICAO}}}}: 3 parágrafos inspiradores separados por <br><br>
- {{{{SECAO_BOTOES}}}}: Será substituído automaticamente pelo sistema

## AGORA É A SUA VEZ ##
Analise o texto do curso e crie o conteúdo do email focado em CRESCIMENTO PESSOAL e PROFISSIONAL.
Use tom INSPIRADOR. NÃO mencione diferenciais técnicos.
Retorne o HTML completo com {{{{TITULO_CURSO}}}} e {{{{CONTEUDO_INSCRICAO}}}} preenchidos.
Data limite disponível: {info_data}
"""
    
    user_message = f"Texto do curso para análise:\n\n{txt_curso}"
    if info_urls:
        user_message += f"\n\n## URLS DE REFERÊNCIA ##{info_urls}"
    user_message += info_data
    
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            temperature=0.3,
            max_tokens=16000
        )
        
        response_text = resp.choices[0].message.content.strip()
        print(f"[DEBUG] Resposta do GPT recebida ({len(response_text)} caracteres)")
        
        if not response_text.startswith('<!doctype html>'):
            print("[AVISO] Resposta não parece ser HTML completo, tentando extrair...")
            if '```html' in response_text:
                response_text = response_text.split('```html')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()
        
        # Pós-processamento: remover travessões do texto gerado
        response_text = remover_travessoes(response_text)
        print("[OK] Travessões removidos do texto (pós-processamento)")
        
        return response_text
    
    except Exception as e:
        print(f"[ERRO] Erro ao gerar conteúdo com GPT: {e}")
        return None


def processar_curso(client, nome_curso: str, dados_curso, df_urls: Optional[pd.DataFrame]) -> Optional[str]:
    """Processa um curso específico e gera o email HTML."""
    print(f"[INFO] Buscando URLs para: {nome_curso}")
    
    urls_curso = buscar_urls_curso(df_urls, nome_curso) if df_urls is not None else {}
    
    if urls_curso.get('url_mestrado'):
        print(f"[OK] URL Mestrado encontrada")
    if urls_curso.get('url_doutorado'):
        print(f"[OK] URL Doutorado encontrada")
    
    if not urls_curso.get('url_mestrado') and not urls_curso.get('url_doutorado'):
        print(f"[AVISO] Nenhuma URL específica encontrada, usando URLs genéricas")
    
    texto_curso = ' '.join(str(val) for val in dados_curso.values if pd.notna(val))
    
    # Extrair data limite de inscrição
    print("[INFO] Buscando data limite de inscrição...")
    data_limite = extrair_data_limite(texto_curso)
    
    if data_limite:
        print(f"[OK] Data limite: {data_limite}")
    else:
        print("[AVISO] Data limite não encontrada")
    
    print("[INFO] Gerando conteúdo com foco em oportunidade de inscrição...")
    email_html = criar_prompt_oportunidade_inscricao(client, texto_curso, data_limite, urls_curso)
    
    if not email_html:
        return None
    
    print("[INFO] Gerando seção de botões...")
    secao_botoes = gerar_secao_botoes(urls_curso, nome_curso)
    
    if '{{SECAO_BOTOES}}' in email_html:
        email_html_final = email_html.replace('{{SECAO_BOTOES}}', secao_botoes)
        print("[OK] Variável {{SECAO_BOTOES}} substituída com sucesso")
    else:
        print("[AVISO] Variável {{SECAO_BOTOES}} não encontrada. Inserindo botões manualmente...")
        
        marcador_linha_separacao = '<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">\n  <tr>\n    <td width="50" height="auto"></td>\n    <td width="500" height="1" bgcolor="#002D4D"></td>'
        
        if marcador_linha_separacao in email_html:
            email_html_final = email_html.replace(marcador_linha_separacao, secao_botoes + '\n' + marcador_linha_separacao)
            print("[OK] Botões inseridos antes da linha de separação")
        else:
            marcador_rodape = '<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">'
            
            if marcador_rodape in email_html:
                email_html_final = email_html.replace(marcador_rodape, secao_botoes + '\n' + marcador_rodape)
                print("[OK] Botões inseridos antes do rodapé")
            else:
                email_html_final = email_html.replace('</body>', secao_botoes + '\n</body>')
                print("[AVISO] Botões inseridos antes do fechamento do body")
    
    if '{{' in email_html_final and '}}' in email_html_final:
        print("[AVISO] Ainda existem variáveis não substituídas no HTML")
        variaveis_nao_substituidas = re.findall(r'\{\{([^}]+)\}\}', email_html_final)
        if variaveis_nao_substituidas:
            print(f"[AVISO] Variáveis pendentes: {', '.join(set(variaveis_nao_substituidas))}")
    
    return email_html_final


def main():
    """Função principal do script."""
    print("=" * 80)
    print("AGENTE EMAIL HTML - OPORTUNIDADE DE INSCRIÇÃO")
    print("=" * 80)
    print()
    
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return
    
    df_cursos = ler_excel_cursos()
    if df_cursos is None or df_cursos.empty:
        print("[ERRO] Não foi possível carregar os dados dos cursos. Abortando.")
        return
    
    print()
    print("[INFO] Carregando base de URLs dos cursos...")
    df_urls = ler_excel_urls()
    
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída criada/verificada: {PASTA_SAIDA}")
    print()
    
    total_cursos = len(df_cursos)
    cursos_processados = 0
    cursos_com_erro = 0
    
    for idx, row in df_cursos.iterrows():
        # Pegar nome do curso da coluna 'Nome do Programa' e praça da coluna 'PRAÇA'
        nome_curso = row.get('Nome do Programa', None)
        praca = row.get('PRAÇA', '')
        
        # Validar se nome_curso é válido (não é NaN ou vazio)
        if pd.isna(nome_curso) or str(nome_curso).strip() == '' or str(nome_curso).strip().lower() == 'nan':
            print(f"[AVISO] Linha {idx + 1}: Nome do curso vazio ou inválido. Pulando...")
            continue
        
        nome_curso = str(nome_curso).strip()  # Garantir que é string
        praca = str(praca).strip() if pd.notna(praca) else ''
        
        # Formatar nome do arquivo: INSCRICAO_PRAÇA_NomeCurso.html
        # Remove caracteres inválidos para nome de arquivo
        nome_arquivo_seguro = nome_curso.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        praca_segura = praca.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        
        nome_arquivo = f"{PASTA_SAIDA}/INSCRICAO_{praca_segura}_{nome_arquivo_seguro}.html"
        
        print("=" * 80)
        print(f"[{idx + 1}/{total_cursos}] Processando curso: {nome_curso}")
        print("=" * 80)
        
        email_html_final = processar_curso(client, nome_curso, row, df_urls)
        
        if email_html_final:
            # Processar HTML: gerar assunto, injetar meta e anexar rodapé
            email_html_final, _assunto = processar_html_completo(email_html_final, client, tema=nome_curso)
            print(f"[OK] Assunto gerado: {_assunto}")

            try:
                with open(nome_arquivo, 'w', encoding='utf-8') as f:
                    f.write(email_html_final)
                print(f"[OK] Email salvo com sucesso: {nome_arquivo}")
                cursos_processados += 1
            except Exception as e:
                print(f"[ERRO] Erro ao salvar arquivo: {e}")
                cursos_com_erro += 1
        else:
            print(f"[ERRO] Não foi possível gerar email para o curso {nome_curso}")
            cursos_com_erro += 1
        
        print()
    
    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de cursos: {total_cursos}")
    print(f"Cursos processados com sucesso: {cursos_processados}")
    print(f"Cursos com erro: {cursos_com_erro}")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()
    
    if cursos_processados > 0:
        print("[INFO] Arquivos HTML gerados:")
        for arquivo in sorted(os.listdir(PASTA_SAIDA)):
            if arquivo.endswith('.html'):
                print(f"  - {arquivo}")


if __name__ == "__main__":
    main()
    