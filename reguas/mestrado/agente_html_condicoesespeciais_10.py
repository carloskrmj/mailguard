#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - Condições Especiais
========================================

Este script:
1. Lê o arquivo Excel com dados dos cursos
2. Extrai informações sobre condições especiais (descontos, bolsas, convênios)
3. Gera emails HTML comunicando condições especiais disponíveis
4. Tom informativo, transparente e institucional
5. Apresenta benefícios de forma clara e objetiva

Autor: Agente de Email Marketing - Condições Especiais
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


# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_CONDICOES_ESPECIAIS"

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
<title>FGV - Condições Especiais</title>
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
    {{{{CONTEUDO_CONDICOES_ESPECIAIS}}}}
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


def extrair_prazo_condicoes(texto_curso: str) -> Optional[str]:
    """
    Extrai o prazo relacionado às condições especiais do texto do curso.
    Procura por padrões de datas associadas a descontos, bolsas, etc.
    """
    texto_lower = texto_curso.lower()
    
    # Padrões de prazo para condições especiais
    padroes_prazo = [
        r'desconto[s]?\s+(?:até|válid[oa]s?\s+até)\s+(\d{1,2}/\d{1,2}/\d{4})',
        r'condição[ões]?\s+(?:até|válid[oa]s?\s+até)\s+(\d{1,2}/\d{1,2}/\d{4})',
        r'bolsa[s]?\s+(?:até|válid[oa]s?\s+até)\s+(\d{1,2}/\d{1,2}/\d{4})',
        r'benefício[s]?\s+(?:até|válid[oa]s?\s+até)\s+(\d{1,2}/\d{1,2}/\d{4})',
        r'válid[oa]\s+até\s+(\d{1,2}/\d{1,2}/\d{4})',
        r'até\s+(\d{1,2}/\d{1,2}/\d{4})',
        r'prazo[:\s]+(\d{1,2}/\d{1,2}/\d{4})',
    ]
    
    for padrao in padroes_prazo:
        match = re.search(padrao, texto_lower)
        if match:
            prazo_encontrado = match.group(1)
            print(f"[DEBUG] Prazo para condições encontrado: {prazo_encontrado}")
            return prazo_encontrado
    
    print("[AVISO] Prazo específico para condições não encontrado")
    return None


def extrair_condicoes_especiais(texto_curso: str) -> Dict[str, List[str]]:
    """
    Extrai informações sobre condições especiais do texto do curso.
    Procura por descontos, bolsas, convênios, parcelamento, etc.
    """
    texto_lower = texto_curso.lower()
    condicoes = {
        'descontos': [],
        'bolsas': [],
        'convenios': [],
        'parcelamento': [],
        'outros': []
    }
    
    # Padrões para descontos
    padroes_desconto = [
        r'desconto\s+de\s+(\d+%)',
        r'(\d+%)\s+de\s+desconto',
        r'desconto[s]?\s+(?:de\s+)?(?:até\s+)?(\d+%)',
        r'(\d+%)\s+(?:off|desconto)',
        r'desconto\s+([^.]+\.)',
    ]
    
    for padrao in padroes_desconto:
        matches = re.findall(padrao, texto_lower)
        for match in matches:
            if match not in condicoes['descontos']:
                condicoes['descontos'].append(match)
    
    # Padrões para bolsas
    padroes_bolsa = [
        r'bolsa[s]?\s+(?:de\s+)?([^.]+\.)',
        r'bolsa[s]?\s+(\d+%)',
        r'(\d+%)\s+de\s+bolsa',
    ]
    
    for padrao in padroes_bolsa:
        matches = re.findall(padrao, texto_lower)
        for match in matches:
            if match not in condicoes['bolsas'] and len(str(match)) > 3:
                condicoes['bolsas'].append(match)
    
    # Padrões para convênios
    padroes_convenio = [
        r'convênio[s]?\s+(?:com\s+)?([^.]+\.)',
        r'parceria[s]?\s+(?:com\s+)?([^.]+\.)',
        r'acordo[s]?\s+(?:com\s+)?([^.]+\.)',
    ]
    
    for padrao in padroes_convenio:
        matches = re.findall(padrao, texto_lower)
        for match in matches:
            if match not in condicoes['convenios'] and len(str(match)) > 5:
                condicoes['convenios'].append(match)
    
    # Padrões para parcelamento
    padroes_parcelamento = [
        r'parcelamento\s+(?:em\s+)?(?:até\s+)?(\d+)\s+vezes',
        r'(\d+)x\s+sem\s+juros',
        r'parcelado\s+(?:em\s+)?(?:até\s+)?(\d+)',
    ]
    
    for padrao in padroes_parcelamento:
        matches = re.findall(padrao, texto_lower)
        for match in matches:
            if match not in condicoes['parcelamento']:
                condicoes['parcelamento'].append(match)
    
    # Conta total de condições encontradas
    total = sum(len(v) for v in condicoes.values())
    if total > 0:
        print(f"[DEBUG] {total} condições especiais encontradas")
    else:
        print("[INFO] Nenhuma condição especial específica encontrada, serão criadas condições genéricas")
    
    return condicoes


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


def criar_prompt_condicoes_especiais(client, txt_curso: str, prazo: Optional[str], condicoes: Dict[str, List[str]], urls_curso: Dict[str, Optional[str]] = None) -> str:
    """
    Cria o prompt para o GPT gerar conteúdo de condições especiais.
    
    Args:
        client: Cliente OpenAI
        txt_curso: Texto do curso
        prazo: Prazo para as condições especiais
        condicoes: Dicionário com condições encontradas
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
    
    info_prazo = f"\nPRAZO DAS CONDIÇÕES ESPECIAIS: {prazo}" if prazo else "\nPRAZO: Não especificado (usar 'por tempo limitado' ou 'consulte condições')"
    
    # Formata as condições encontradas
    info_condicoes = "\nCONDIÇÕES ESPECIAIS ENCONTRADAS:"
    tem_condicoes = False
    
    if condicoes.get('descontos'):
        info_condicoes += f"\n- Descontos: {', '.join(str(d) for d in condicoes['descontos'][:3])}"
        tem_condicoes = True
    if condicoes.get('bolsas'):
        info_condicoes += f"\n- Bolsas: {', '.join(str(b) for b in condicoes['bolsas'][:3])}"
        tem_condicoes = True
    if condicoes.get('convenios'):
        info_condicoes += f"\n- Convênios: {', '.join(str(c) for c in condicoes['convenios'][:3])}"
        tem_condicoes = True
    if condicoes.get('parcelamento'):
        info_condicoes += f"\n- Parcelamento: {', '.join(str(p) for p in condicoes['parcelamento'][:3])}"
        tem_condicoes = True
    
    if not tem_condicoes:
        info_condicoes += "\n- Nenhuma condição específica encontrada (criar condições genéricas sobre facilidades de pagamento e possíveis benefícios)"
    
    SYSTEM_PROMPT = f"""
## PERSONA ##
Você é um especialista em comunicação institucional, focado em transmitir informações sobre benefícios e condições especiais de forma clara, transparente e profissional.

## CONTEXTUALIZAÇÃO ##
Você receberá informações sobre um curso (Mestrado/Doutorado).
Seu objetivo é criar um email HTML curto comunicando CONDIÇÕES ESPECIAIS disponíveis (descontos, bolsas, convênios, parcelamento, etc.).
O email deve ter tom INFORMATIVO, TRANSPARENTE e INSTITUCIONAL.

## TOM DO EMAIL ##
- INFORMATIVO (apresenta fatos claramente)
- TRANSPARENTE (sem pegadinhas ou letras miúdas)
- INSTITUCIONAL (profissional e confiável)
- OBJETIVO (direto ao ponto)
- NÃO usar linguagem de vendas agressiva
- NÃO usar urgência artificial
- Apresentar benefícios de forma clara e honesta

## VARIÁVEIS ##
- {{{{NOME_DO_CURSO}}}}: Nome completo do curso
- {{{{CONDICOES_ESPECIAIS}}}}: Descrição das condições disponíveis
- {{{{PRAZO}}}}: Prazo de validade das condições

## TAREFA ##
Criar um email HTML focado em:

1. **INFORMAÇÃO CLARA**: Apresentar as condições especiais disponíveis
2. **TRANSPARÊNCIA**: Ser honesto sobre benefícios e prazos
3. **PROFISSIONALISMO**: Manter tom institucional da FGV
4. **FACILITAR DECISÃO**: Ajudar o candidato a entender os benefícios

## TEMPLATE HTML ##
{HTML_TEMPLATE}

## ESTRUTURA DO CONTEÚDO DE CONDIÇÕES ESPECIAIS ##

O conteúdo DEVE seguir esta estrutura com 3 parágrafos separados por <br><br>:

**Parágrafo 1 - Apresentação das Condições** (2-4 linhas):
- Informar que existem condições especiais disponíveis
- Mencionar o curso de forma destacada
- Introduzir o tema de forma institucional
- Exemplo: "Informamos que o <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> está com condições especiais disponíveis para candidatos interessados. A FGV oferece diferentes possibilidades de apoio financeiro para viabilizar seu ingresso no programa."

<br><br>

**Parágrafo 2 - Detalhamento das Condições** (2-4 linhas):
- Detalhar as condições especiais disponíveis
- Mencionar descontos, bolsas, convênios ou parcelamento
- Ser específico quando houver informação
- Se não houver informação específica, mencionar que há facilidades disponíveis
- Exemplo: "Entre as <font style="color:#002D4B;"><strong>condições disponíveis</strong></font>, destacamos: [listar condições encontradas ou mencionar facilidades de pagamento, possibilidade de bolsas e convênios com empresas]. Consulte nossa equipe para verificar quais benefícios se aplicam ao seu perfil."

<br><br>

**Parágrafo 3 - Prazo e Próximos Passos** (2-4 linhas):
- Informar prazo de validade das condições (se houver)
- Orientar sobre como obter mais informações
- CTA claro mas não agressivo
- Exemplo: "Estas condições são válidas {{'até [DATA]' if prazo else 'por tempo limitado'}}. Para mais informações sobre os benefícios disponíveis e critérios de elegibilidade, entre em contato com nossa equipe ou acesse o site do programa."

## FORMATO EXATO DO CONTEÚDO ##

```
Informamos que o <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> está com condições especiais disponíveis. [Continuar com apresentação institucional sobre os benefícios].
<br><br>
Entre as <font style="color:#002D4B;"><strong>condições disponíveis</strong></font>, destacamos: [detalhar condições específicas ou mencionar facilidades gerais].
<br><br>
[Informação sobre prazo e orientação para próximos passos, com CTA institucional].
```

## REGRAS CRÍTICAS ##

1. **OBRIGATÓRIO**: Tom INFORMATIVO e INSTITUCIONAL
2. **OBRIGATÓRIO**: TRANSPARÊNCIA sobre condições e prazos
3. **OBRIGATÓRIO**: Apresentar benefícios de forma CLARA
4. **OBRIGATÓRIO**: Usar <br><br> entre CADA parágrafo
5. **OBRIGATÓRIO**: Cada parágrafo deve ter 2-4 linhas
6. **OBRIGATÓRIO**: Destacar elementos importantes com <font style="color:#002D4B;"><strong>texto</strong></font>
7. **PROIBIDO**: Linguagem de vendas agressiva
8. **PROIBIDO**: Urgência artificial ou pressão
9. **PROIBIDO**: Mais de 3 parágrafos
10. **PROIBIDO**: Prometer benefícios não mencionados no texto fonte

## REGRAS PARA TÍTULO ##

O título deve ser INFORMATIVO e seguir este padrão:

- "Condições Especiais: [Curso]"
- "[Curso] - Benefícios Disponíveis"
- "Facilidades para Inscrição: [Curso]"
- "Condições Especiais de Pagamento"
- "[Curso] - Consulte Nossas Condições"

O título DEVE:
- Ser INFORMATIVO e direto
- Ter no máximo 8 palavras
- Mencionar "condições especiais" ou "benefícios"
- Manter tom institucional

## EXEMPLO DE CONTEÚDO CORRETO (COM CONDIÇÕES ESPECÍFICAS) ##

```
Informamos que o <font style="color:#002D4B;"><strong>Mestrado Profissional em Gestão Empresarial</strong></font> está com condições especiais disponíveis para candidatos interessados. A FGV oferece diferentes possibilidades de apoio financeiro para viabilizar seu ingresso no programa.
<br><br>
Entre as <font style="color:#002D4B;"><strong>condições disponíveis</strong></font>, destacamos: desconto de 15% para ex-alunos FGV, convênios com empresas parceiras, e facilidades de parcelamento em até 24 vezes. Consulte nossa equipe para verificar quais benefícios se aplicam ao seu perfil.
<br><br>
Estas condições são válidas até <font style="color:#002D4B;"><strong>15/03/2025</strong></font>. Para mais informações sobre os benefícios disponíveis e critérios de elegibilidade, entre em contato com nossa equipe ou acesse o site do programa.
```

## EXEMPLO DE CONTEÚDO CORRETO (SEM CONDIÇÕES ESPECÍFICAS) ##

```
Gostaríamos de informar que o <font style="color:#002D4B;"><strong>Doutorado em Administração Pública</strong></font> possui condições especiais de pagamento e possíveis benefícios para candidatos. A FGV mantém diferentes programas de apoio para viabilizar o acesso à educação de excelência.
<br><br>
A instituição oferece <font style="color:#002D4B;"><strong>facilidades de pagamento</strong></font>, possibilidade de bolsas de estudo e convênios com empresas e instituições parceiras. Cada caso é analisado individualmente, considerando o perfil e as necessidades do candidato.
<br><br>
Para conhecer todas as <font style="color:#002D4B;"><strong>condições disponíveis</strong></font> e verificar sua elegibilidade, entre em contato com nossa equipe de atendimento. Teremos prazer em apresentar as opções mais adequadas para você.
```

## DIFERENCIAL DESTE EMAIL ##

Este email é diferente dos outros porque:
- Tom INSTITUCIONAL (não emocional ou urgente)
- Foco em INFORMAÇÃO (não em persuasão)
- TRANSPARÊNCIA sobre condições e prazos
- NÃO cria urgência artificial
- Apresenta FATOS, não promessas

## VALIDAÇÕES FINAIS ##

Antes de retornar o HTML, verifique:
✓ O tom é INFORMATIVO e INSTITUCIONAL
✓ As condições são apresentadas de forma TRANSPARENTE
✓ NÃO há linguagem de vendas agressiva
✓ O conteúdo tem 3 parágrafos separados por <br><br>
✓ Cada parágrafo tem 2-4 linhas
✓ Prazo mencionado de forma clara (se disponível)
✓ CTA institucional (não agressivo)
✓ NÃO há seção de "Encontros com a Coordenação"

## IMPORTANTE SOBRE O RETORNO ##

Você deve retornar o HTML COMPLETO, substituindo:
- {{{{TITULO_CURSO}}}}: Título INFORMATIVO sobre condições especiais
- {{{{CONTEUDO_CONDICOES_ESPECIAIS}}}}: 3 parágrafos informativos separados por <br><br>
- {{{{SECAO_BOTOES}}}}: Será substituído automaticamente pelo sistema

## AGORA É A SUA VEZ ##
Analise o texto do curso e crie o conteúdo do email de CONDIÇÕES ESPECIAIS.
Use tom INFORMATIVO e INSTITUCIONAL. Seja TRANSPARENTE.
Retorne o HTML completo com {{{{TITULO_CURSO}}}} e {{{{CONTEUDO_CONDICOES_ESPECIAIS}}}} preenchidos.
{info_prazo}
{info_condicoes}
"""
    
    user_message = f"Texto do curso para análise:\n\n{txt_curso}"
    if info_urls:
        user_message += f"\n\n## URLS DE REFERÊNCIA ##{info_urls}"
    user_message += info_prazo
    user_message += info_condicoes
    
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


def processar_curso(client, nome_curso: str, dados_curso, df_urls: Optional[pd.DataFrame]) -> Optional[str]:
    """Processa um curso específico e gera o email HTML de condições especiais."""
    print(f"[INFO] Buscando URLs para: {nome_curso}")
    
    urls_curso = buscar_urls_curso(df_urls, nome_curso) if df_urls is not None else {}
    
    if urls_curso.get('url_mestrado'):
        print(f"[OK] URL Mestrado encontrada")
    if urls_curso.get('url_doutorado'):
        print(f"[OK] URL Doutorado encontrada")
    
    if not urls_curso.get('url_mestrado') and not urls_curso.get('url_doutorado'):
        print(f"[AVISO] Nenhuma URL específica encontrada, usando URLs genéricas")
    
    texto_curso = ' '.join(str(val) for val in dados_curso.values if pd.notna(val))
    
    # Extrair prazo das condições especiais
    print("[INFO] Buscando prazo das condições especiais...")
    prazo = extrair_prazo_condicoes(texto_curso)
    
    if prazo:
        print(f"[OK] Prazo encontrado: {prazo}")
    else:
        print("[AVISO] Prazo não encontrado, será usada linguagem genérica")
    
    # Extrair condições especiais
    print("[INFO] Buscando condições especiais...")
    condicoes = extrair_condicoes_especiais(texto_curso)
    
    print("[INFO] Gerando conteúdo de condições especiais...")
    email_html = criar_prompt_condicoes_especiais(client, texto_curso, prazo, condicoes, urls_curso)
    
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
    print("AGENTE EMAIL HTML - CONDIÇÕES ESPECIAIS")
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
        # Pegar nome do curso da coluna 'Programa' e praça da coluna 'PRAÇA'
        nome_curso = row.get('Nome do Programa', None)
        praca = row.get('PRAÇA', '')
        
        # Validar se nome_curso é válido (não é NaN ou vazio)
        if pd.isna(nome_curso) or str(nome_curso).strip() == '' or str(nome_curso).strip().lower() == 'nan':
            print(f"[AVISO] Linha {idx + 1}: Nome do curso vazio ou inválido. Pulando...")
            continue
        
        nome_curso = str(nome_curso).strip()  # Garantir que é string
        praca = str(praca).strip() if pd.notna(praca) else ''
        
        # Formatar nome do arquivo: CONDICOES_ESPECIAIS_PRAÇA_NomeCurso.html
        # Remove caracteres inválidos para nome de arquivo
        nome_arquivo_seguro = nome_curso.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        praca_segura = praca.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        
        nome_arquivo = f"{PASTA_SAIDA}/CONDICOES_ESPECIAIS_{praca_segura}_{nome_arquivo_seguro}.html"
        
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
