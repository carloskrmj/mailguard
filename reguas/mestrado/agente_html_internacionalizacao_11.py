#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - Internacionalização
========================================

Este script:
1. Lê o arquivo Excel com dados dos cursos
2. Extrai informações sobre parcerias internacionais e oportunidades globais
3. Gera emails HTML destacando internacionalização (SOMENTE SE HOUVER)
4. Enfatiza experiência global, networking internacional e perspectiva mundial
5. Tom aspiracional focado em oportunidades globais

Autor: Agente de Email Marketing - Internacionalização
Data: 2025
"""

import os
from datetime import datetime
from typing import Dict, List, Optional
import openai
import pandas as pd
import unicodedata

# Importar módulo MPGC
from mpgc_module import gerar_quadro_mpgc_linhas, is_mpgc_principal, get_url_mpgc_linha
from html_utils import processar_html_completo
import re

import requests
from bs4 import BeautifulSoup
import urllib3

# Suprimir avisos de SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_INTERNACIONALIZACAO"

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
<title>FGV - Oportunidades Internacionais</title>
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
    {{{{CONTEUDO_INTERNACIONALIZACAO}}}}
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


def extrair_parcerias_internacionais(texto_curso: str) -> Dict[str, List[str]]:
    """
    Extrai informações sobre parcerias internacionais e oportunidades globais.
    Procura por universidades parceiras, programas de intercâmbio, dupla titulação, etc.
    
    Returns:
        Dicionário com categorias de oportunidades internacionais encontradas
    """
    texto_lower = texto_curso.lower()
    parcerias = {
        'universidades': [],
        'paises': [],
        'programas': [],
        'beneficios': []
    }
    
    # Padrões para universidades internacionais
    padroes_universidades = [
        r'universidade\s+(?:de\s+)?([A-Z][a-zA-Z\s]+?)(?:,|\.|;)',
        r'university\s+(?:of\s+)?([A-Z][a-zA-Z\s]+?)(?:,|\.|;)',
        r'parceria[s]?\s+com\s+(?:a\s+)?([A-Z][a-zA-Z\s]+?University)',
        r'convênio[s]?\s+com\s+(?:a\s+)?([A-Z][a-zA-Z\s]+?University)',
    ]
    
    # Lista de países comuns em parcerias
    paises_conhecidos = [
        'estados unidos', 'eua', 'usa', 'frança', 'alemanha', 'espanha', 'portugal',
        'reino unido', 'inglaterra', 'itália', 'canadá', 'austrália', 'china',
        'japão', 'coreia', 'argentina', 'chile', 'méxico', 'holanda', 'suíça',
        'bélgica', 'áustria', 'dinamarca', 'suécia', 'noruega', 'finlândia'
    ]
    
    for pais in paises_conhecidos:
        if pais in texto_lower:
            parcerias['paises'].append(pais.title())
    
    # Padrões para programas internacionais
    indicadores_programas = [
        'dupla titulação', 'double degree', 'intercâmbio', 'exchange',
        'mobilidade internacional', 'semester abroad', 'study abroad',
        'programa internacional', 'experiência internacional',
        'imersão internacional', 'módulo internacional'
    ]
    
    for indicador in indicadores_programas:
        if indicador in texto_lower:
            parcerias['programas'].append(indicador.title())
    
    # Padrões para benefícios internacionais
    indicadores_beneficios = [
        'networking internacional', 'rede global', 'perspectiva global',
        'visão global', 'experiência global', 'network internacional',
        'conexões internacionais', 'comunidade global', 'exposição internacional'
    ]
    
    for indicador in indicadores_beneficios:
        if indicador in texto_lower:
            parcerias['beneficios'].append(indicador.title())
    
    # Conta total de indicadores de internacionalização
    total = sum(len(v) for v in parcerias.values())
    
    if total > 0:
        print(f"[DEBUG] {total} indicadores de internacionalização encontrados")
        print(f"[DEBUG] Países: {len(parcerias['paises'])}, Programas: {len(parcerias['programas'])}, Benefícios: {len(parcerias['beneficios'])}")
    else:
        print("[INFO] Nenhum indicador de internacionalização encontrado")
    
    return parcerias


def tem_internacionalizacao(texto_curso: str) -> bool:
    """
    Verifica se o curso tem informações suficientes sobre internacionalização.
    Retorna True se houver indicadores de oportunidades internacionais.
    CRITÉRIOS MAIS FLEXÍVEIS para capturar mais cursos.
    """
    parcerias = extrair_parcerias_internacionais(texto_curso)
    total_indicadores = sum(len(v) for v in parcerias.values())
    
    # Palavras-chave que indicam internacionalização (lista expandida)
    palavras_chave_internacional = [
        'internacional', 'international', 'global', 'parceria', 'partnership',
        'intercâmbio', 'exchange', 'dupla titulação', 'double degree',
        'universidade', 'university', 'país', 'country', 'exterior',
        'abroad', 'estrangeiro', 'foreign', 'mundo', 'world', 'worldwide',
        'rede internacional', 'network', 'mobilidade', 'mobility',
        'acreditação', 'accreditation', 'aacsb', 'equis', 'amba',
        'ranking', 'times higher', 'qs ranking', 'financial times',
        'europa', 'europe', 'estados unidos', 'usa', 'américa', 'america',
        'ásia', 'asia', 'china', 'japão', 'frança', 'alemanha', 'espanha',
        'portugal', 'reino unido', 'canadá', 'austrália', 'módulo internacional',
        'experiência internacional', 'visão global', 'perspectiva global'
    ]
    
    texto_lower = texto_curso.lower()
    palavras_encontradas = sum(1 for palavra in palavras_chave_internacional if palavra in texto_lower)
    
    # CRITÉRIO RELAXADO: pelo menos 1 indicador OU 1+ palavras-chave
    tem_info_suficiente = (total_indicadores >= 1) or (palavras_encontradas >= 1)
    
    if tem_info_suficiente:
        print(f"[OK] Curso TEM informações sobre internacionalização ({total_indicadores} indicadores, {palavras_encontradas} palavras-chave)")
    else:
        print(f"[AVISO] Curso NÃO tem informações suficientes sobre internacionalização ({total_indicadores} indicadores, {palavras_encontradas} palavras-chave)")
    
    return tem_info_suficiente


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
    """Gera a seção de botões com apenas o botão INSCREVA-SE centralizado."""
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


def criar_prompt_internacionalizacao(client, txt_curso: str, parcerias: Dict[str, List[str]], urls_curso: Dict[str, Optional[str]] = None) -> str:
    """
    Cria o prompt para o GPT gerar conteúdo sobre internacionalização.
    
    Args:
        client: Cliente OpenAI
        txt_curso: Texto do curso
        parcerias: Dicionário com informações sobre parcerias internacionais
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
    
    # Formata informações sobre parcerias
    info_parcerias = "\nPARCERIAS E OPORTUNIDADES INTERNACIONAIS:"
    
    if parcerias.get('universidades'):
        info_parcerias += f"\n- Universidades Parceiras: {', '.join(parcerias['universidades'][:5])}"
    if parcerias.get('paises'):
        info_parcerias += f"\n- Países: {', '.join(set(parcerias['paises'][:8]))}"
    if parcerias.get('programas'):
        info_parcerias += f"\n- Programas: {', '.join(set(parcerias['programas'][:5]))}"
    if parcerias.get('beneficios'):
        info_parcerias += f"\n- Benefícios: {', '.join(set(parcerias['beneficios'][:5]))}"
    
    SYSTEM_PROMPT = f"""
## PERSONA ##
Você é um especialista em comunicação global e internacionalização acadêmica, focado em inspirar profissionais a expandirem suas perspectivas através de experiências internacionais.

## CONTEXTUALIZAÇÃO ##
Você receberá informações sobre um curso (Mestrado/Doutorado) e suas oportunidades de internacionalização.
Seu objetivo é criar um email HTML curto destacando as OPORTUNIDADES GLOBAIS disponíveis.
O foco é em PARCERIAS INTERNACIONAIS, EXPERIÊNCIA GLOBAL e NETWORKING INTERNACIONAL.

## TOM DO EMAIL ##
- ASPIRACIONAL e GLOBAL
- Focado em OPORTUNIDADES INTERNACIONAIS e PERSPECTIVA MUNDIAL
- Linguagem que inspire VISÃO GLOBAL e NETWORKING INTERNACIONAL
- NÃO usar urgência ou pressão comercial
- NÃO mencionar apenas aspectos técnicos do curso
- Celebrar a CONEXÃO GLOBAL e DIVERSIDADE CULTURAL

## TAREFA ##
Criar um email HTML focado em:

1. **VISÃO GLOBAL**: Como a internacionalização amplia horizontes
2. **PARCERIAS INTERNACIONAIS**: Universidades e instituições parceiras
3. **NETWORKING GLOBAL**: Conexões e comunidade internacional
4. **EXPERIÊNCIA TRANSFORMADORA**: Impacto da exposição internacional

## TEMPLATE HTML ##
{HTML_TEMPLATE}

## ESTRUTURA DO CONTEÚDO DE INTERNACIONALIZAÇÃO ##

O conteúdo DEVE seguir esta estrutura com 3 parágrafos separados por <br><br>:

**Parágrafo 1 - Visão Global e Perspectiva Internacional** (2-4 linhas):
- Introduzir o tema da internacionalização de forma aspiracional
- Mencionar o curso e suas oportunidades globais
- Destacar a importância da perspectiva internacional
- NÃO usar travessões (–) para separar ideias
- Exemplo: "Em um mundo cada vez mais conectado, pensar globalmente tornou-se essencial. O <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> oferece oportunidades de internacionalização que ampliam sua visão de mundo e fortalecem sua capacidade de atuar em contextos diversos e multiculturais."

<br><br>

**Parágrafo 2 - Parcerias e Oportunidades Concretas** (2-4 linhas):
- Detalhar as parcerias internacionais disponíveis
- Mencionar países, universidades ou programas específicos (se houver)
- Destacar programas como dupla titulação, intercâmbios, módulos internacionais
- NÃO usar travessões (–) para separar ideias
- Exemplo: "Através de parcerias com <font style="color:#002D4B;"><strong>instituições renomadas internacionalmente</strong></font>, você terá acesso a programas de intercâmbio, módulos internacionais e possibilidades de dupla titulação. Estas experiências enriquecem sua formação e expandem suas oportunidades profissionais."

<br><br>

**Parágrafo 3 - Networking e Impacto Global** (2-4 linhas):
- Enfatizar o networking internacional e comunidade global
- Destacar o impacto duradouro dessas conexões
- CTA aspiracional focado em oportunidades globais
- NÃO usar travessões (–) para separar ideias
- Exemplo: "Além do conhecimento acadêmico, você construirá uma <font style="color:#002D4B;"><strong>rede global de contatos</strong></font> que acompanhará sua trajetória profissional. Conheça mais sobre as oportunidades internacionais e descubra como expandir seus horizontes sem fronteiras."

## FORMATO EXATO DO CONTEÚDO ##

IMPORTANTE: NUNCA use travessões (–) ou hífens longos para separar ideias. Use vírgulas, pontos ou conectivos naturais como "tornou-se", "e sim", "sendo", etc.

```
Em um mundo cada vez mais conectado, pensar globalmente tornou-se essencial. O <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> oferece oportunidades de internacionalização que ampliam sua visão de mundo. [Continuar com texto aspiracional sobre perspectiva global]
<br><br>
Através de parcerias com <font style="color:#002D4B;"><strong>instituições renomadas internacionalmente</strong></font>, você terá acesso a programas de intercâmbio e módulos internacionais. [Detalhar oportunidades específicas encontradas]
<br><br>
Além do conhecimento acadêmico, você construirá uma <font style="color:#002D4B;"><strong>rede global de contatos</strong></font>. [CTA aspiracional sobre oportunidades globais]
```

## REGRAS CRÍTICAS ##

1. **OBRIGATÓRIO**: Tom ASPIRACIONAL e GLOBAL (não comercial)
2. **OBRIGATÓRIO**: Foco em OPORTUNIDADES INTERNACIONAIS
3. **OBRIGATÓRIO**: Usar <br><br> entre CADA parágrafo
4. **OBRIGATÓRIO**: Cada parágrafo deve ter 2-4 linhas
5. **OBRIGATÓRIO**: Destacar elementos importantes com <font style="color:#002D4B;"><strong>texto</strong></font>
6. **OBRIGATÓRIO**: Mencionar parcerias/países/programas específicos se disponíveis
7. **PROIBIDO**: Urgência comercial ou pressão de vendas
8. **PROIBIDO**: Foco apenas em aspectos técnicos do curso
9. **PROIBIDO**: Mais de 3 parágrafos
10. **PROIBIDO**: Prometer oportunidades não mencionadas no texto fonte
11. **PROIBIDO**: Usar travessões (–) ou hífens longos para separar ideias. Use vírgulas, pontos ou conectivos naturais
12. **PROIBIDO**: Padrões de escrita típicos de IA como "X – é Y" ou "algo – algo". Reescreva usando conectivos como "e sim", "sendo", "o que significa", etc.

## REGRAS PARA TÍTULO ##

O título deve ser ASPIRACIONAL e seguir este padrão:

- "Expanda seus Horizontes: [Curso]"
- "Perspectiva Global: Oportunidades Internacionais"
- "[Curso] - Conexões Sem Fronteiras"
- "Sua Jornada Internacional Começa Aqui"
- "Networking Global: [Curso]"
- "Parcerias Internacionais: [Curso]"

O título DEVE:
- Ser ASPIRACIONAL e GLOBAL
- Ter no máximo 8 palavras
- Focar em internacionalização, networking ou perspectiva global
- Mencionar oportunidades ou conexões internacionais

## EXEMPLO DE CONTEÚDO CORRETO (COM PARCERIAS ESPECÍFICAS) ##

```
Em um mundo cada vez mais conectado, pensar globalmente tornou-se essencial. O <font style="color:#002D4B;"><strong>Mestrado em Economia e Finanças</strong></font> oferece oportunidades de internacionalização que ampliam sua visão de mundo e fortalecem sua capacidade de atuar em contextos diversos e multiculturais.
<br><br>
Através de parcerias com <font style="color:#002D4B;"><strong>instituições renomadas na Europa e Estados Unidos</strong></font>, você terá acesso a programas de dupla titulação, módulos internacionais presenciais e possibilidades de intercâmbio acadêmico. Estas experiências enriquecem sua formação e expandem suas oportunidades profissionais de forma significativa.
<br><br>
Além do conhecimento acadêmico, você construirá uma <font style="color:#002D4B;"><strong>rede global de contatos</strong></font> que acompanhará sua trajetória profissional. Conheça mais sobre as oportunidades internacionais e descubra como expandir seus horizontes sem fronteiras.
```

## EXEMPLO DE CONTEÚDO CORRETO (SEM PARCERIAS ESPECÍFICAS) ##

```
A capacidade de pensar e atuar globalmente é um dos diferenciais mais valorizados no mercado. O <font style="color:#002D4B;"><strong>Doutorado em Administração Pública</strong></font> proporciona experiências internacionais que enriquecem sua formação e ampliam suas perspectivas sobre os desafios contemporâneos.
<br><br>
O programa conta com <font style="color:#002D4B;"><strong>parcerias internacionais estratégicas</strong></font> que possibilitam intercâmbios acadêmicos, participação em conferências globais e colaboração com pesquisadores de diversos países. Essa exposição internacional fortalece sua capacidade de análise crítica e inovação.
<br><br>
Você fará parte de uma <font style="color:#002D4B;"><strong>comunidade global de pensadores e líderes</strong></font>, construindo conexões que transcendem fronteiras geográficas e culturais. Conheça as oportunidades internacionais disponíveis e dê o próximo passo em sua jornada global.
```

## DIFERENCIAL DESTE EMAIL ##

Este email é diferente dos outros porque:
- Tom ASPIRACIONAL GLOBAL (não urgente, não comercial, não emocional)
- Foco em OPORTUNIDADES INTERNACIONAIS (não em curso em si)
- Celebra PERSPECTIVA GLOBAL e NETWORKING INTERNACIONAL
- Destaca PARCERIAS e PROGRAMAS GLOBAIS
- NÃO cria urgência ou pressão

## VALIDAÇÕES FINAIS ##

Antes de retornar o HTML, verifique:
✓ O tom é ASPIRACIONAL e GLOBAL
✓ O foco está em OPORTUNIDADES INTERNACIONAIS
✓ Parcerias/países/programas específicos são mencionados (se disponíveis)
✓ O conteúdo tem 3 parágrafos separados por <br><br>
✓ Cada parágrafo tem 2-4 linhas
✓ Networking internacional é destacado
✓ CTA aspiracional focado em oportunidades globais
✓ NÃO há seção de "Encontros com a Coordenação"
✓ NÃO há travessões (–) no texto. Se encontrar, substitua por vírgulas, pontos ou conectivos naturais

## IMPORTANTE SOBRE O RETORNO ##

Você deve retornar o HTML COMPLETO, substituindo:
- {{{{TITULO_CURSO}}}}: Título ASPIRACIONAL sobre oportunidades globais
- {{{{CONTEUDO_INTERNACIONALIZACAO}}}}: 3 parágrafos sobre internacionalização separados por <br><br>
- {{{{SECAO_BOTOES}}}}: Será substituído automaticamente pelo sistema

## AGORA É A SUA VEZ ##
Analise o texto do curso e crie o conteúdo do email focado em INTERNACIONALIZAÇÃO.
Use tom ASPIRACIONAL GLOBAL. Destaque PARCERIAS INTERNACIONAIS e NETWORKING.
Retorne o HTML completo com {{{{TITULO_CURSO}}}} e {{{{CONTEUDO_INTERNACIONALIZACAO}}}} preenchidos.
"""
    
    user_message = f"Texto do curso para análise:\n\n{txt_curso}"
    if info_urls:
        user_message += f"\n\n## URLS DE REFERÊNCIA ##{info_urls}"
    user_message += info_parcerias
    
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            temperature=0.4,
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
        
        return response_text
    
    except Exception as e:
        print(f"[ERRO] Erro ao gerar conteúdo com GPT: {e}")
        return None


def buscar_conteudo_url(url: str) -> Optional[str]:
    """
    Busca o conteúdo de texto de uma URL.
    Extrai apenas o texto relevante da página.
    Desabilita verificação SSL para evitar erros de certificado.
    """
    if not url or not url.startswith('http'):
        return None
    
    try:
        print(f"[INFO] Acessando URL: {url}")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7',
        }
        # Desabilita verificação SSL para evitar erros de certificado
        response = requests.get(url, headers=headers, timeout=30, verify=False)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Remove scripts e styles
        for script in soup(["script", "style", "nav", "footer"]):
            script.decompose()
        
        # Extrai texto
        texto = soup.get_text(separator=' ', strip=True)
        
        # Limpa espaços extras
        texto = ' '.join(texto.split())
        
        print(f"[OK] Conteúdo extraído ({len(texto)} caracteres)")
        return texto
        
    except requests.exceptions.Timeout:
        print(f"[AVISO] Timeout ao acessar URL (mais de 30s)")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"[AVISO] Erro de conexão: {e}")
        return None
    except Exception as e:
        print(f"[AVISO] Erro ao acessar URL: {e}")
        return None


def processar_curso(client, nome_curso: str, dados_curso, df_urls: Optional[pd.DataFrame]) -> Optional[str]:
    """Processa um curso específico e gera o email HTML de internacionalização."""
    print(f"[INFO] Buscando URLs para: {nome_curso}")
    
    urls_curso = buscar_urls_curso(df_urls, nome_curso) if df_urls is not None else {}
    
    if urls_curso.get('url_mestrado'):
        print(f"[OK] URL Mestrado encontrada")
    if urls_curso.get('url_doutorado'):
        print(f"[OK] URL Doutorado encontrada")
    
    if not urls_curso.get('url_mestrado') and not urls_curso.get('url_doutorado'):
        print(f"[AVISO] Nenhuma URL específica encontrada, usando URLs genéricas")
    
    # VERIFICAÇÃO PRIMÁRIA: Verificar pelo NOME do curso
    # Cursos com estas palavras no nome SÃO de internacionalização
    nome_lower = nome_curso.lower()
    palavras_nome_internacional = [
        'internacional', 'international', 'global', 
        'relações internacionais', 'gestão internacional',
        'negócios internacionais', 'comércio internacional',
        'economia internacional', 'finanças internacionais'
    ]
    
    curso_e_internacional_pelo_nome = any(palavra in nome_lower for palavra in palavras_nome_internacional)
    
    if curso_e_internacional_pelo_nome:
        print(f"[OK] Curso '{nome_curso}' é de INTERNACIONALIZAÇÃO pelo próprio nome!")
    
    # Texto base da planilha
    texto_planilha = ' '.join(str(val) for val in dados_curso.values if pd.notna(val))
    
    # Buscar conteúdo do site do curso (URL Mestrado ou Doutorado)
    texto_site = None
    url_para_buscar = urls_curso.get('url_mestrado') or urls_curso.get('url_doutorado')
    
    if url_para_buscar and not curso_e_internacional_pelo_nome:
        # Só tenta acessar URL se não for óbvio pelo nome
        texto_site = buscar_conteudo_url(url_para_buscar)
    elif url_para_buscar and curso_e_internacional_pelo_nome:
        # Se é internacional pelo nome, ainda tenta pegar conteúdo para enriquecer
        texto_site = buscar_conteudo_url(url_para_buscar)
    
    # Combinar texto da planilha + texto do site + nome do curso
    texto_curso = nome_curso + ' ' + texto_planilha
    if texto_site:
        texto_curso = texto_curso + ' ' + texto_site
        print(f"[OK] Texto combinado: nome + planilha + site ({len(texto_curso)} caracteres)")
    else:
        print(f"[AVISO] Usando nome + dados da planilha ({len(texto_curso)} caracteres)")
    
    # Verificar se o curso tem informações sobre internacionalização
    print("[INFO] Verificando se curso tem informações sobre internacionalização...")
    
    # Se é internacional pelo nome, pula a verificação
    if curso_e_internacional_pelo_nome:
        print(f"[OK] Curso aprovado para processamento (internacional pelo nome)")
    elif not tem_internacionalizacao(texto_curso):
        print(f"[SKIP] Curso '{nome_curso}' NÃO tem informações suficientes sobre internacionalização. Pulando...")
        return None
    
    # Extrair parcerias internacionais
    print("[INFO] Extraindo informações sobre parcerias internacionais...")
    parcerias = extrair_parcerias_internacionais(texto_curso)
    
    print("[INFO] Gerando conteúdo sobre internacionalização...")
    email_html = criar_prompt_internacionalizacao(client, texto_curso, parcerias, urls_curso)
    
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
    print("AGENTE EMAIL HTML - INTERNACIONALIZAÇÃO")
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
    cursos_pulados = 0
    cursos_com_erro = 0
    
    for idx, row in df_cursos.iterrows():
        # Pegar nome do curso da coluna 'Programa' e praça da coluna 'PRAÇA'
        nome_curso = row.get('Nome do Programa', None)
        praca = row.get('PRAÇA', '')
        
        # Validar se nome_curso é válido (não é NaN ou vazio)
        if pd.isna(nome_curso) or str(nome_curso).strip() == '' or str(nome_curso).strip().lower() == 'nan':
            print(f"[AVISO] Linha {idx + 1}: Nome do curso vazio ou inválido. Pulando...")
            cursos_pulados += 1
            continue
        
        nome_curso = str(nome_curso).strip()  # Garantir que é string
        praca = str(praca).strip() if pd.notna(praca) else ''
        
        # Formatar nome do arquivo: INTERNACIONALIZACAO_PRAÇA_NomeCurso.html
        # Remove caracteres inválidos para nome de arquivo
        nome_arquivo_seguro = nome_curso.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        praca_segura = praca.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        
        nome_arquivo = f"{PASTA_SAIDA}/INTERNACIONALIZACAO_{praca_segura}_{nome_arquivo_seguro}.html"
        
        print("=" * 80)
        print(f"[{idx + 1}/{total_cursos}] Processando curso: {nome_curso}")
        print("=" * 80)
        
        email_html_final = processar_curso(client, nome_curso, row, df_urls)
        
        if email_html_final is None:
            print(f"[SKIP] Curso pulado por não ter informações de internacionalização")
            cursos_pulados += 1
        elif email_html_final:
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
    print(f"Cursos pulados (sem internacionalização): {cursos_pulados}")
    print(f"Cursos com erro: {cursos_com_erro}")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()
    
    if cursos_processados > 0:
        print("[INFO] Arquivos HTML gerados:")
        for arquivo in sorted(os.listdir(PASTA_SAIDA)):
            if arquivo.endswith('.html'):
                print(f"  - {arquivo}")
    else:
        print("[AVISO] Nenhum curso processado. Verifique se os cursos têm informações sobre internacionalização.")


if __name__ == "__main__":
    main()
