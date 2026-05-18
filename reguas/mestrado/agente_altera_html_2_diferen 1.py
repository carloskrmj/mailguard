#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Altera HTML - Processador de HTMLs de Inscrição
========================================================

Este script:
1. Lê o arquivo .docx com conteúdo novo dos cursos
2. Extrai as seções "### 1. Inscrições Disponíveis" para cada curso
3. Processa o HTML template de inscrição
4. Substitui conteúdo antigo pelo novo
5. Faz substituições específicas (src de imagens, emails)
6. Gera pasta HTML_DIFERE com os HTMLs processados

Autor: Agente de Processamento HTML
Data: 2025
"""

import os
import re

import unicodedata

# Importar módulo MPGC
from mpgc_module import gerar_quadro_mpgc_linhas, is_mpgc_principal, get_url_mpgc_linha
from datetime import datetime
from docx import Document
from typing import Dict, List, Optional
import openai
import pandas as pd

from io import BytesIO
from html_utils import processar_html_completo


# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_DIFERE"

# Nova URL da imagem header
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"

# Substituição de email
EMAIL_ANTIGO = "processoseletivo@fgv.br"
EMAIL_NOVO = "faleconosco@fgv.br"

# Caminho do arquivo Excel com URLs dos cursos
CAMINHO_EXCEL_VIDEOS = r"C:\Users\sicri\OneDrive\Documentos\PTK\FGV\PROJETOS\HTML\Banco_de_videos_e_thumbs_Mestradao.xlsx"

# Caminho do arquivo de chave OpenAI
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# HTML template completo (fornecido pelo usuário)
HTML_TEMPLATE = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV EESP</title>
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
    <td width="500" height="auto"><p style="font-family: Arial, verdana, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;"><strong style="color: #002D4B; font-size: 18px;">Inscrições abertas para o Doutorado Profissional em Finanças e Economia da FGV EESP</strong><br><br>
		Olá, #NOME,
    <br><br>
    O <font style="color:#002D4B;"><strong>Doutorado Profissional em Economia</strong></font> destina-se a um público que já cursou mestrado (profissional ou acadêmico) e planeja seguir seus estudos para aprofundar suas habilidades de pesquisa e docência sem abrir mão da carreira profissional.</p></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="30"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<!-- CONTEUDO_INSCRICAO_AQUI -->
<!-- INSERIR_BOTAO_AQUI -->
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
  <p style="font-family: Arial, verdana, sans-serif; color: #003a78; font-size: 16px; line-height: 23px; margin: 0px; letter-spacing: 0.3px">Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail <a href="mailto:{EMAIL_NOVO}" target="_blank" style="color: #002d4b; text-decoration: none;"><strong>{EMAIL_NOVO}</strong></a> ou pelo telefone <strong style="color: #002d4b;">0800-334-4444</strong></p>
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

# ============================================================================
# CONFIGURAÇÃO DO LLM
# ============================================================================

def configurar_cliente_openai() -> Optional[openai.OpenAI]:
    """
    Configura o cliente OpenAI.
    
    Returns:
        Cliente OpenAI ou None se houver erro
    """
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[AVISO] Arquivo de chave OpenAI não encontrado: {CAMINHO_CHAVE_OPENAI}")
            print("[INFO] O script continuará sem LLM. Funcionalidades avançadas estarão desabilitadas.")
            return None
        
        with open(CAMINHO_CHAVE_OPENAI, 'r') as f:
            api_key = f.read().strip()
        
        client = openai.OpenAI(api_key=api_key)
        
        # Teste de conexão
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

def ler_excel_cursos():
    """
    Lê o arquivo Excel com informações dos cursos.
    Usa a planilha Banco_de_videos_e_thumbs_Mestradao.xlsx que contém:
    - Programa (nome do curso)
    - PRAÇA (localização)
    - Escola (instituição)
    - URL CURSO MESTRADO (site do curso)
    """
    df_cursos = pd.read_excel('Banco_de_videos_e_thumbs_Mestradao.xlsx', engine='openpyxl')

    # Criar chave composta (nome do curso + praça) como guardrail
    df_cursos['chave_composta'] = df_cursos['Nome do Programa'].astype(str) + ' - ' + df_cursos['PRAÇA'].astype(str)

    print(f"[INFO] {len(df_cursos)} cursos carregados")
    print("\n[DEBUG] Cursos carregados:")
    print(df_cursos[['chave_composta', 'Escola']].to_string())

    return df_cursos

def ler_excel_urls() -> Optional[pd.DataFrame]:
    """
    Lê o arquivo Excel com URLs dos cursos.

    Returns:
        DataFrame com as URLs ou None se houver erro
    """
    try:
        if not os.path.exists(CAMINHO_EXCEL_VIDEOS):
            print(f"[ERRO] Arquivo Excel de URLs não encontrado: {CAMINHO_EXCEL_VIDEOS}")
            return None

        print(f"[INFO] Lendo arquivo Excel de URLs: {os.path.basename(CAMINHO_EXCEL_VIDEOS)}")

        df_urls = pd.read_excel(CAMINHO_EXCEL_VIDEOS, engine='openpyxl')

        print(f"[OK] Arquivo de URLs lido com sucesso!")
        print(f"[INFO] Colunas encontradas: {list(df_urls.columns)}")

        return df_urls

    except PermissionError:
        print(f"[ERRO] Arquivo Excel de URLs está sendo usado por outro programa.")
        return None
    except Exception as e:
        print(f"[ERRO] Erro ao ler arquivo Excel de URLs: {e}")
        return None

def limpar_nome_curso(nome_curso: str) -> str:
    """
    Limpa o nome do curso removendo prefixos de cidade e sufixos entre parênteses.
    """
    import re
    nome_limpo = str(nome_curso).strip()

    # Remover prefixo de cidade (ex: "BRASÍLIA_", "RIO DE JANEIRO_", "SÃO PAULO_")
    if '_' in nome_limpo:
        nome_limpo = nome_limpo.split('_', 1)[1]

    # Remover sufixos entre parênteses (ex: "(MAP)", "(MEX)", "(MIM)")
    nome_limpo = re.sub(r'\s*\([^)]*\)\s*$', '', nome_limpo)

    return nome_limpo.lower().strip()

def buscar_urls_curso(df_urls: pd.DataFrame, nome_curso: str) -> Dict[str, Optional[str]]:
    """
    Busca as URLs do curso (Mestrado e/ou Doutorado) no Excel.

    Args:
        df_urls: DataFrame com as URLs
        nome_curso: Nome do curso a buscar

    Returns:
        Dicionário com 'url_mestrado' e 'url_doutorado'
    """
    resultado = {'url_mestrado': None, 'url_doutorado': None}

    if df_urls is None or df_urls.empty:
        print("[ERRO] DataFrame de URLs está vazio ou None")
        return resultado

    colunas = df_urls.columns.tolist()
    print(f"[DEBUG] Colunas disponíveis: {colunas}")

    # Procurar coluna "Nome do Programa"
    coluna_programa = None
    for col in colunas:
        col_lower = col.lower()
        if 'nome' in col_lower and 'programa' in col_lower:
            coluna_programa = col
            print(f"[DEBUG] Coluna 'Nome do Programa' encontrada: '{col}'")
            break

    if not coluna_programa:
        for col in colunas:
            col_lower = col.lower()
            if 'programa' in col_lower or 'curso' in col_lower:
                coluna_programa = col
                break

    # Procurar coluna "Link da Pagina do Curso" (URL Mestrado/principal)
    coluna_url_mestrado = None
    for col in colunas:
        col_lower = col.lower()
        if 'link' in col_lower and 'pagina' in col_lower and 'curso' in col_lower:
            coluna_url_mestrado = col
            print(f"[DEBUG] Coluna 'Link da Pagina do Curso' encontrada: '{col}'")
            break
    # Fallback: tentar 'url' e 'curso' e 'mestrado'
    if not coluna_url_mestrado:
        for col in colunas:
            col_lower = col.lower()
            if 'url' in col_lower and 'curso' in col_lower and 'mestrado' in col_lower:
                coluna_url_mestrado = col
                print(f"[DEBUG] Coluna 'URL CURSO MESTRADO' encontrada: '{col}'")
                break

    # Procurar coluna "Link de inscrição" (URL Inscrição/Doutorado)
    coluna_url_doutorado = None
    for col in colunas:
        col_lower = col.lower()
        if 'link' in col_lower and ('inscri' in col_lower or 'inscricao' in col_lower):
            coluna_url_doutorado = col
            print(f"[DEBUG] Coluna 'Link de inscrição' encontrada: '{col}'")
            break
    # Fallback: tentar 'url' e 'curso' e 'doutorado'
    if not coluna_url_doutorado:
        for col in colunas:
            col_lower = col.lower()
            if 'url' in col_lower and 'curso' in col_lower and 'doutorado' in col_lower:
                coluna_url_doutorado = col
                print(f"[DEBUG] Coluna 'URL CURSO DOUTORADO' encontrada: '{col}'")
                break

    if not coluna_programa:
        print(f"[ERRO] Coluna 'Programa' não encontrada.")
        return resultado

    print(f"[DEBUG] Buscando curso: '{nome_curso}'")

    # Buscar o curso
    nome_curso_limpo = limpar_nome_curso(nome_curso)

    # Tentar match exato primeiro
    match = df_urls[df_urls[coluna_programa].astype(str).str.lower().str.strip() == nome_curso_limpo]

    # Se não encontrar, tentar match parcial
    if match.empty:
        match = df_urls[df_urls[coluna_programa].astype(str).str.lower().str.contains(nome_curso_limpo, na=False, regex=False)]

    # Se ainda não encontrar, tentar match reverso
    if match.empty:
        for idx, row in df_urls.iterrows():
            programa_valor = str(row[coluna_programa]).lower().strip()
            if nome_curso_limpo in programa_valor or programa_valor in nome_curso_limpo:
                match = df_urls.iloc[[idx]]
                break

    if not match.empty:
        # Extrair URL Mestrado
        if coluna_url_mestrado:
            url_mestrado = match.iloc[0][coluna_url_mestrado]
            if pd.notna(url_mestrado) and str(url_mestrado).strip() and str(url_mestrado).strip().lower() != 'nan':
                url_final = str(url_mestrado).strip()
                if url_final.lower().startswith(('http://', 'https://')):
                    resultado['url_mestrado'] = url_final
                    print(f"[OK] URL Mestrado encontrada: {url_final}")

        # Extrair URL Doutorado
        if coluna_url_doutorado:
            url_doutorado = match.iloc[0][coluna_url_doutorado]
            if pd.notna(url_doutorado) and str(url_doutorado).strip() and str(url_doutorado).strip().lower() != 'nan':
                url_final = str(url_doutorado).strip()
                if url_final.lower().startswith(('http://', 'https://')):
                    resultado['url_doutorado'] = url_final
                    print(f"[OK] URL Doutorado encontrada: {url_final}")
    else:
        print(f"[AVISO] Curso não encontrado no Excel de URLs: {nome_curso}")

    return resultado

def criar_prompt_gpt(client, txt_curso, urls_curso: Dict[str, Optional[str]] = None):
    """
    Cria o prompt para o GPT processar o HTML.

    Args:
        client: Cliente OpenAI
        txt_curso: Texto do curso
        urls_curso: Dicionário com 'url_mestrado' e 'url_doutorado'
    """
    # Preparar informação de URLs para o prompt
    info_urls = ""
    if urls_curso:
        if urls_curso.get('url_mestrado'):
            info_urls += f"\nURL DO CURSO MESTRADO (usar como referência): {urls_curso['url_mestrado']}"
        if urls_curso.get('url_doutorado'):
            info_urls += f"\nURL DO CURSO DOUTORADO (usar como referência): {urls_curso['url_doutorado']}"

    SYSTEM_PROMPT = f"""

## PERSONA ##
Você é um copywriter especialista em marketing educacional para programas de pós-graduação stricto sensu (Mestrado e Doutorado) da FGV.
Seu objetivo é criar textos persuasivos, únicos e personalizados que destaquem os diferenciais específicos de cada curso.

## CONTEXTUALIZAÇÃO ##
Você receberá informações de um curso específico e deve gerar um HTML de email marketing.
Cada curso possui características únicas que devem ser exploradas de forma criativa.

## TEMPLATE HTML BASE ##
{HTML_TEMPLATE}

## INSTRUÇÕES PARA EXTRAÇÃO DE DADOS ##
Analise as informações do curso e identifique:
- Nome completo do curso
- Escola/Unidade da FGV
- Modalidade (presencial, híbrido, online)
- Duração e carga horária
- Público-alvo
- Objetivos e competências desenvolvidas
- Linhas de pesquisa
- Diferenciais únicos do programa

## REGRAS PARA CRIAÇÃO DO TEXTO ##

### ESTRUTURA DO CONTEÚDO (3 parágrafos) ###

**PARÁGRAFO 1 - ABERTURA PERSONALIZADA:**
- NÃO use frases genéricas como "é um curso de excelência" ou "tem um diferencial"
- Crie uma abertura ÚNICA baseada na ÁREA DE ATUAÇÃO do curso
- Use ganchos persuasivos específicos para o campo de estudo
- Exemplos de aberturas variadas:
  * Para cursos de Economia/Finanças: "Em um cenário econômico cada vez mais complexo..."
  * Para cursos de Direito: "O ambiente jurídico-empresarial exige profissionais..."
  * Para cursos de Administração: "Liderar em tempos de transformação digital requer..."
  * Para cursos de Políticas Públicas: "Construir políticas que transformem a sociedade..."
  * Para cursos de Sustentabilidade: "A agenda ESG está redefinindo..."

**PARÁGRAFO 2 - DIFERENCIAL 1 (com destaque):**
- Apresente o PRIMEIRO diferencial específico do curso
- Use <font style="color:#002D4B;"><strong>texto em destaque</strong></font> para ressaltar o diferencial
- Inclua dados concretos quando disponíveis (duração, modalidade, reconhecimentos)

**PARÁGRAFO 3 - DIFERENCIAIS 2 e 3:**
- Apresente os outros DOIS diferenciais do curso de forma fluida
- Podem ser: corpo docente, metodologia, networking, aplicação prática, titulação, etc.
- Finalize com um call-to-action sutil antes do botão

### REGRAS DE VARIAÇÃO ###
1. NUNCA repita a mesma estrutura de frase para cursos diferentes
2. NUNCA use "é um curso de excelência, pois tem um diferencial" - isso é PROIBIDO
3. Cada curso deve ter um tom adequado à sua área (mais formal para Direito, mais dinâmico para Gestão, etc.)
4. Use vocabulário específico da área de cada curso
5. Os diferenciais devem ser REAIS e baseados nas informações fornecidas

### REGRAS DO HTML ###
1. Manter EXATAMENTE o layout do template
2. Manter formatação, cores, fontes e espaçamentos
3. O título deve usar: <strong style="color: #002D4B; font-size: 18px;">Inscrições abertas para o [NOME DO CURSO]</strong>
4. Usar "Olá, #NOME," como saudação
5. REMOVER seções de "ENCONTROS COM A COORDENAÇÃO" e contatos específicos da coordenação
6. MANTER a seção cinza com o Túlio (robô) com faleconosco@fgv.br e 0800-334-4444
7. O botão INSCREVA-SE será inserido automaticamente - NÃO gerar botão no HTML

### FORMATO DE SAÍDA ###
Retorne APENAS o código HTML completo, sem explicações ou comentários adicionais.
"""

    # Montar mensagem do usuário com URLs de referência
    user_message = f"Texto do edital para análise:\n\n{txt_curso}"
    if info_urls:
        user_message += f"\n\n## URLS DE REFERÊNCIA PARA O CONTEÚDO ##{info_urls}"

    resp = client.chat.completions.create(
        model="gpt-4.1",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message}
        ],
        temperature=0,
        max_tokens=30000  # Limite máximo do modelo GPT-4o
    )

    response_text = resp.choices[0].message.content.strip()
    print(f"response_text: {response_text}")
    # Tentar extrair JSON da resposta

    return response_text

def main():
    client = configurar_cliente_openai()
    df_cursos = ler_excel_cursos()

    # Ler Excel de URLs
    print()
    print("[INFO] Carregando base de URLs dos cursos...")
    df_urls = ler_excel_urls()

    # Criar pasta de saída se não existir
    os.makedirs(PASTA_SAIDA, exist_ok=True)

    for idx, text in df_cursos.iterrows():
        nome_curso = text.get('Nome do Programa', 'SEM_NOME')
        praca = text.get('PRAÇA', 'SEM_PRACA')
        
        # Criar nome do arquivo com PRAÇA e nome do curso
        nome_arquivo = f"{praca}_{nome_curso}"
        # Remover caracteres inválidos para nomes de arquivo
        nome_arquivo = nome_arquivo.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
        nome_cursos = f"{PASTA_SAIDA}/{nome_arquivo}.html"
        
        print()
        print(f"[INFO] Processando curso: {nome_curso} - Praça: {praca}")

        # Buscar URLs do curso (Mestrado e/ou Doutorado)
        urls_curso = buscar_urls_curso(df_urls, nome_curso)

        if urls_curso['url_mestrado']:
            print(f"[OK] URL Mestrado para referência: {urls_curso['url_mestrado']}")
        else:
            print(f"[AVISO] URL Mestrado não encontrada para {nome_curso}")

        if urls_curso['url_doutorado']:
            print(f"[OK] URL Doutorado para referência: {urls_curso['url_doutorado']}")

        # Converter Series para string (juntar todas as colunas)
        ##texto_curso = ' '.join(str(val) for val in text.values if pd.notna(val))
        email_cursos = criar_prompt_gpt(client, text, urls_curso)
        
        # Pós-processamento: inserir botão INSCREVA-SE no HTML
        secao_botoes = gerar_secao_botoes(urls_curso, nome_curso)
        
        # Substituir o comentário âncora pelo botão
        email_cursos = email_cursos.replace('<!-- INSERIR_BOTAO_AQUI -->', secao_botoes)
        
        # Limpar possíveis variantes do placeholder que o GPT pode ter gerado
        email_cursos = re.sub(r'\{\{?SECAO_BOTOES\}?\}?', '', email_cursos)
        email_cursos = re.sub(r'\{SECAO_BOTOES\}', '', email_cursos)
        
        # Processar HTML: gerar assunto, injetar meta e anexar rodapé
        email_cursos, _assunto = processar_html_completo(email_cursos, client, tema=nome_curso)
        print(f"[OK] Assunto gerado: {_assunto}")

        with open(nome_cursos, 'w', encoding='utf-8') as f:
            f.write(email_cursos)
        print(f"[OK] Curso {nome_curso} processado com sucesso!")

if __name__ == "__main__":
    main()