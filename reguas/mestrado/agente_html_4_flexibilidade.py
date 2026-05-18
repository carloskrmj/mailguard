#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - Flexibilidade de Cursos
============================================

Este script:
1. Lê o arquivo Excel com dados dos cursos
2. Extrai informações sobre flexibilidade, formato e organização
3. Gera emails HTML focados em flexibilidade para profissionais
4. Enfatiza compatibilidade com rotina profissional
5. Destaca autonomia e organização das aulas

Autor: Agente de Email Marketing - Flexibilidade
Data: 2025
"""

import os
import time
import sys
import re

import unicodedata

# Importar módulo MPGC
from mpgc_module import gerar_quadro_mpgc_linhas, is_mpgc_principal, get_url_mpgc_linha
from html_utils import processar_html_completo
from datetime import datetime
from typing import Dict, List, Optional
import openai
import pandas as pd

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_FLEXIBILIDADE"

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
<title>FGV - Flexibilidade para sua Carreira</title>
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
    <td width="500" height="auto"><p style="font-family: Arial, verdana, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;"><strong style="color: #002D4B; font-size: 18px;">{{TITULO_CURSO}}</strong><br><br>
    Olá, #NOME,
    <br><br>
    {{CONTEUDO_FLEXIBILIDADE}}
    </p></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="30"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
{{SECAO_BOTOES}}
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


def ler_excel_cursos() -> Optional[pd.DataFrame]:
    """
    Lê o arquivo Excel com informações dos cursos.
    Usa a planilha Banco_de_videos_e_thumbs_Mestradao.xlsx que contém:
    - Programa (nome do curso)
    - PRAÇA (localização)
    - Escola (instituição)
    - URL CURSO MESTRADO (site do curso)
    """
    try:
        if not os.path.exists(CAMINHO_EXCEL_CURSOS):
            print(f"[ERRO] Arquivo Excel de cursos não encontrado: {CAMINHO_EXCEL_CURSOS}")
            return None

        print(f"[INFO] Lendo arquivo Excel de cursos: {CAMINHO_EXCEL_CURSOS}")
        df_cursos = pd.read_excel(CAMINHO_EXCEL_CURSOS, sheet_name='Programas', engine='openpyxl')

        # Verificar e normalizar nomes de colunas (caso haja problema de encoding)
        # Mapear possíveis variações de nomes de colunas
        colunas_map = {}
        for col in df_cursos.columns:
            if 'digo' in col or 'Codigo' in col:
                colunas_map[col] = 'Codigo'
            elif 'Programa' in col:
                colunas_map[col] = 'Programa'
            elif 'PRA' in col.upper() or 'PRACA' in col.upper():
                colunas_map[col] = 'PRACA'
            elif 'Escola' in col:
                colunas_map[col] = 'Escola'

        # Renomear colunas se necessário
        if colunas_map:
            df_cursos.rename(columns=colunas_map, inplace=True)

        # Criar chave composta (nome do curso + praça) como guardrail
        coluna_programa = 'Programa' if 'Programa' in df_cursos.columns else df_cursos.columns[1]
        coluna_praca = 'PRACA' if 'PRACA' in df_cursos.columns else df_cursos.columns[2]

        df_cursos['chave_composta'] = df_cursos[coluna_programa].astype(str) + ' - ' + df_cursos[coluna_praca].astype(str)

        print(f"[OK] {len(df_cursos)} cursos carregados")
        print("\n[DEBUG] Cursos carregados:")
        print(df_cursos[['chave_composta', 'Escola']].to_string())

        return df_cursos
    except Exception as e:
        print(f"[ERRO] Erro ao ler arquivo Excel de cursos: {e}")
        return None


def ler_excel_urls() -> Optional[pd.DataFrame]:
    """
    Lê o arquivo Excel com URLs dos cursos.
    
    Returns:
        DataFrame com as URLs ou None se houver erro
    """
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
    """
    Limpa o nome do curso removendo prefixos de cidade e sufixos entre parênteses.
    """
    import re
    nome_limpo = str(nome_curso).strip()
    
    # Remover prefixo de cidade
    if '_' in nome_limpo:
        nome_limpo = nome_limpo.split('_', 1)[1]
    
    # Remover sufixos entre parênteses
    nome_limpo = re.sub(r'\s*\([^)]*\)\s*$', '', nome_limpo)
    
    return nome_limpo.lower().strip()


def buscar_urls_curso(df_urls: pd.DataFrame, nome_curso: str) -> Dict[str, Optional[str]]:
    """
    Busca as URLs do curso (Mestrado e/ou Doutorado) no Excel.
    
    Args:
        df_urls: DataFrame com as URLs
        nome_curso: Nome do curso a buscar
    
    Returns:
        Dicionário com 'url_mestrado', 'url_doutorado' e 'url_inscricao'
    """
    resultado = {
        'url_mestrado': None, 
        'url_doutorado': None,
        'url_inscricao': None
    }
    
    if df_urls is None or df_urls.empty:
        return resultado
    
    colunas = df_urls.columns.tolist()
    
    # Procurar coluna "Programa"
    coluna_programa = None
    for col in colunas:
        col_lower = col.lower()
        if 'programa' in col_lower or 'curso' in col_lower or 'nome' in col_lower:
            coluna_programa = col
            break
    
    if not coluna_programa:
        return resultado
    
    # Procurar colunas de URL
    coluna_url_mestrado = None
    coluna_url_doutorado = None
    
    for col in colunas:
        col_lower = col.lower()
        if 'url' in col_lower and 'curso' in col_lower and 'mestrado' in col_lower:
            coluna_url_mestrado = col
        elif 'url' in col_lower and 'curso' in col_lower and 'doutorado' in col_lower:
            coluna_url_doutorado = col
    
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
        
        # Extrair URL Doutorado
        if coluna_url_doutorado:
            url_doutorado = match.iloc[0][coluna_url_doutorado]
            if pd.notna(url_doutorado) and str(url_doutorado).strip() and str(url_doutorado).strip().lower() != 'nan':
                url_final = str(url_doutorado).strip()
                if url_final.lower().startswith(('http://', 'https://')):
                    resultado['url_doutorado'] = url_final
    
    return resultado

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

    # Garantir que nome_curso é string antes de chamar .lower()
    nome_curso_str = str(nome_curso) if not isinstance(nome_curso, str) else nome_curso
    if nome_curso_str.lower() not in html_content.lower():
        return False, f"Nome do curso '{nome_curso_str}' não encontrado no HTML"

    if "Olá" not in html_content and "#NOME" not in html_content:
        return False, "Falta saudação no HTML"

    return True, "OK"

def gerar_secao_botoes(urls_curso: Dict[str, Optional[str]], nome_curso: str) -> str:
    """Gera a seção de botões com apenas o botão INSCREVA-SE centralizado."""
    import unicodedata  # Importação local para garantir disponibilidade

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



def criar_prompt_flexibilidade(client, txt_curso: str, urls_curso: Dict[str, Optional[str]] = None, max_retries: int = 3) -> str:
    """
    Cria o prompt para o GPT gerar conteúdo focado em flexibilidade.

    Args:
        client: Cliente OpenAI
        txt_curso: Texto do curso
        urls_curso: Dicionário com URLs do curso
        max_retries: Número máximo de tentativas em caso de erro

    Returns:
        HTML completo do email gerado
    """
    # Preparar informação de URLs para o prompt
    info_urls = ""
    if urls_curso:
        if urls_curso.get('url_mestrado'):
            info_urls += f"\nURL DO CURSO MESTRADO: {urls_curso['url_mestrado']}"
        if urls_curso.get('url_doutorado'):
            info_urls += f"\nURL DO CURSO DOUTORADO: {urls_curso['url_doutorado']}"
    
    SYSTEM_PROMPT = f"""
## PERSONA ##
Você é um especialista em marketing educacional focado em comunicação de flexibilidade e compatibilidade de cursos com a rotina profissional.

## CONTEXTUALIZAÇÃO ##
Você receberá informações sobre um curso stricto sensu (Mestrado/Doutorado).
Seu objetivo é criar um email HTML curto e direto que enfatize a FLEXIBILIDADE do curso para profissionais que querem conciliar carreira e estudos.

## VARIÁVEIS OBRIGATÓRIAS ##
- {{{{NOME_DO_CURSO}}}}: Nome completo do curso
- {{{{FORMATO}}}}: Presencial, híbrido, online, etc.
- {{{{TITULO_CURSO}}}}: Título chamativo sobre flexibilidade
- {{{{CONTEUDO_FLEXIBILIDADE}}}}: Conteúdo principal do email
- {{{{URL_SAIBA_MAIS}}}}: URL para página do curso
- {{{{URL_INSCRICAO}}}}: URL para inscrição

## TAREFA ##
Analisar o texto do curso e criar um email HTML focado em:

1. **FLEXIBILIDADE DE HORÁRIOS**: Como as aulas são organizadas para profissionais
2. **COMPATIBILIDADE COM ROTINA**: Como o curso se adapta à vida profissional
3. **AUTONOMIA**: Como o aluno tem controle sobre seu ritmo de estudos
4. **FORMATO**: Presencial, híbrido ou online

## INSTRUÇÕES PARA EXTRAÇÃO DE DADOS ##

Procure por:
- NOME DO CURSO: "Nome do curso:" ou título do curso
- FORMATO/MODALIDADE: "presencial", "híbrido", "online", "semipresencial", "EAD"
- HORÁRIO DAS AULAS: dias da semana, períodos (manhã, tarde, noite), frequência
- DURAÇÃO: meses ou anos do curso
- ORGANIZAÇÃO: encontros quinzenais, mensais, flexíveis, etc.
- AUTONOMIA: possibilidade de estudo autônomo, prazos flexíveis

## TEMPLATE HTML ##
{HTML_TEMPLATE}

## ESTRUTURA DO CONTEÚDO DE FLEXIBILIDADE ##

O conteúdo DEVE ter EXATAMENTE esta estrutura com espaçamento entre parágrafos usando <br><br>:

**Parágrafo 1 - Gancho empático** (MÁXIMO 3 linhas):
- Reconheça o desafio de conciliar carreira e estudos de forma direta
- Use uma frase de empatia seguida da apresentação do curso
- Seja breve e objetivo
- Exemplo de tamanho: "Sabemos que voltar a estudar enquanto mantém uma carreira ativa é desafiador. O [NOME DO CURSO] foi pensado justamente para profissionais como você."

<br><br>

**Parágrafo 2 - Flexibilidade prática** (MÁXIMO 4 linhas):
- Comece com "Com aulas" e descreva a organização (horários específicos, dias, formato)
- Use dados CONCRETOS extraídos do curso (ex: "aulas quinzenais às sextas e sábados")
- Destaque informações importantes com <font style="color:#002D4B;"><strong>texto</strong></font>
- Mencione como essa organização facilita manter a rotina profissional
- Exemplo: "Com aulas <font style="color:#002D4B;"><strong>presenciais de segunda a quinta-feira à noite</strong></font> ou em formato intensivo de quinta a sábado, o curso permite que você mantenha sua rotina profissional. Essa organização oferece flexibilidade para conciliar estudos e trabalho."

<br><br>

**Parágrafo 3 - Call to action** (MÁXIMO 3 linhas):
- Reforce que o formato foi desenhado para quem trabalha
- Use "sem comprometer a carreira" ou similar
- Convide a conhecer mais
- Exemplo: "O formato foi desenhado para quem quer se desenvolver academicamente <font style="color:#002D4B;"><strong>sem comprometer a carreira</strong></font>. Conheça mais sobre como o curso pode se encaixar na sua vida."

## FORMATO EXATO DO HTML ##

O conteúdo {{{{CONTEUDO_FLEXIBILIDADE}}}} deve ser estruturado assim:

```
Texto do parágrafo 1 com no máximo 3 linhas. Pode ter destaque em <font style="color:#002D4B;"><strong>nome do curso</strong></font>.
<br><br>
Texto do parágrafo 2 com no máximo 4 linhas. Deve ter informações práticas destacadas como <font style="color:#002D4B;"><strong>horários específicos</strong></font>. Explica como a organização facilita a rotina.
<br><br>
Texto do parágrafo 3 com no máximo 3 linhas. Reforça flexibilidade <font style="color:#002D4B;"><strong>sem comprometer a carreira</strong></font>. Convida a conhecer mais.
```

## REGRAS CRÍTICAS DE FORMATAÇÃO ##

1. **OBRIGATÓRIO**: Usar <br><br> entre CADA parágrafo
2. **OBRIGATÓRIO**: Cada parágrafo deve ser CURTO (máx 3-4 linhas)
3. **OBRIGATÓRIO**: Total do email não pode passar de 10 linhas
4. **OBRIGATÓRIO**: Destacar informações chave com <font style="color:#002D4B;"><strong>texto</strong></font>
5. **PROIBIDO**: Parágrafos longos e corridos
6. **PROIBIDO**: Mais de 3 parágrafos
7. **PROIBIDO**: Usar bullets, listas ou estruturas complexas

## REGRAS DE FORMATAÇÃO ##

1. **Brevidade**: Email CURTO - usar estrutura de 3 tópicos
2. **Tom**: Profissional, focado em diferenciais e excelência
3. **Linguagem**: Clara, direta, destacando benefícios concretos
4. **Dados**: Use informações REAIS do curso fornecido
5. **Foco**: SEMPRE em flexibilidade e conciliação com carreira
6. **Emojis**: NÃO usar emojis
7. **Formatação HTML**: 
   - Usar <font style="color:#002D4B;"><strong>texto</strong></font> para destaques
   - Usar <br><br> entre parágrafos
   - Cada parágrafo deve ter um título destacado seguido de explicação
8. **Estrutura obrigatória**: 
   - Frase inicial: "O Curso [NOME] é um curso de excelência, pois tem um diferencial:"
   - 3 tópicos com títulos em negrito e descrição
   - Cada tópico separado por <br><br>
9. **Tamanho**: Cada tópico deve ter 2-4 linhas de descrição

## REGRAS PARA TÍTULO ##

O título deve seguir EXATAMENTE este padrão:

**Para cursos com Mestrado OU Doutorado:**
- "[Tipo] em [Área]: Flexibilidade para sua Carreira"
- Exemplo: "Mestrado em Administração Pública: Flexibilidade para sua Carreira"
- Exemplo: "Doutorado em Administração Pública: Estude sem comprometer sua carreira"

**Para cursos com Mestrado E Doutorado:**
- "Mestrado e Doutorado em [Área]: Flexibilidade para sua Carreira"
- Exemplo: "Mestrado e Doutorado em Economia e Finanças: Flexibilidade para sua Carreira"

**Alternativas aceitáveis:**
- "[Curso]: Concilie trabalho e estudos avançados"
- "[Curso]: Estude sem pausar sua carreira"
- "Inscrições abertas para o [Curso] da FGV [Cidade]"

O título DEVE:
- Ter no máximo 12 palavras
- Mencionar flexibilidade ou conciliação
- Incluir o nome completo do curso
- Ser atraente mas profissional

## REGRAS CRÍTICAS DE FORMATAÇÃO E LAYOUT ##

**REGRA 12 - BOTÕES PARA MESTRADO E DOUTORADO:**
- Os botões serão gerados automaticamente pela função gerar_secao_botoes
- O botão INSCREVA-SE será centralizado com largura fixa de 200px
- A URL do curso será determinada automaticamente com base no nome do curso

**REGRA 13 - REMOÇÃO DE SEÇÕES:**
- REMOVER COMPLETAMENTE a seção "ENCONTROS COM A COORDENAÇÃO"
- REMOVER COMPLETAMENTE a seção de "dúvidas, telefones e email de coordenação"
- Manter apenas o rodapé padrão com contato geral da FGV (0800-334-4444 e faleconosco@fgv.br)

**REGRA 14 - LAYOUT E ESPAÇAMENTO:**
- O formato do layout HTML deve ser EXATAMENTE como o template
- Quando houver mais de um botão, NÃO podem ficar grudados
- Manter espaçamento de 30px (height="30") entre linhas de botões
- O título do curso deve manter a formatação padrão:
  * font-family: Arial, verdana, sans-serif
  * color: #002D4B
  * font-size: 18px
  * tag: <strong>
- Todos os espaçamentos (width e height) das células <td> devem ser mantidos

## REGRAS PARA URLs ##

- A URL do botão INSCREVA-SE será determinada automaticamente pela função gerar_secao_botoes
- A função identifica se é mestrado ou doutorado pelo nome do curso
- Não é necessário criar botões manualmente no HTML

## EXEMPLOS CORRETOS (baseados nas imagens OK em azul) ##

**EXEMPLO 1 - Mestrado e Doutorado em Economia (OK):**
```
Sabemos que conciliar estudos avançados com uma carreira ativa é um desafio. O <font style="color:#002D4B;"><strong>Mestrado e Doutorado Profissional em Economia e Finanças</strong></font> da FGV foi desenvolvido para se adequar à sua rotina corporativa. Com aulas <font style="color:#002D4B;"><strong>noturnas, das 19h30 às 22h50</strong></font>, o curso permite que você continue sua jornada profissional durante o dia. A estrutura do curso é pensada para que você possa aplicar o aprendizado diretamente em seu ambiente de trabalho, sem comprometer sua carreira. Descubra como é possível avançar academicamente enquanto mantém sua trajetória profissional. Conheça mais sobre o curso e veja como ele pode se encaixar perfeitamente na sua vida.
```

**EXEMPLO 2 - Mestrado em Políticas Públicas (OK):**
```
O Curso <font style="color:#002D4B;"><strong>Mestrado em Políticas Públicas e Governo</strong></font> é um curso de excelência, pois tem um diferencial:
<br><br>
<font style="color:#002D4B;"><strong>Formação de líderes para o futuro:</strong></font> O programa é reconhecido por formar grandes lideranças, preparando profissionais para enfrentar desafios complexos e inovar na gestão pública.
<br><br>
<font style="color:#002D4B;"><strong>Metodologia moderna e aplicada:</strong></font> Com carga horária de 510 horas e duração de 23 meses, o curso alia rigor acadêmico à prática. As aulas são quinzenais, às sextas-feiras e sábados, facilitando a conciliação com a carreira profissional.
<br><br>
<font style="color:#002D4B;"><strong>Titulação de prestígio e networking qualificado:</strong></font> Ao concluir o curso, o aluno integra uma rede de profissionais e especialistas de destaque, ampliando oportunidades de atuação.
```

**EXEMPLO 3 - Mestrado e Doutorado em Economia Brasília (OK):**
```
O Curso <font style="color:#002D4B;"><strong>Mestrado e Doutorado Profissional em Economia</strong></font> é um curso de excelência, pois tem um diferencial:
<br><br>
<font style="color:#002D4B;"><strong>Formação de Líderes com Sólida Base Analítica:</strong></font> O programa oferece uma formação robusta em teoria econômica e métodos quantitativos, preparando profissionais para liderar e inovar nos setores público e privado.
<br><br>
<font style="color:#002D4B;"><strong>Flexibilidade e Reconhecimento:</strong></font> Com carga horária de 450 horas para o Mestrado e 720 horas para o Doutorado, e duração de 2 anos (Mestrado) e 4 anos (Doutorado), o curso é ideal para quem busca conciliar carreira e estudos, com aulas noturnas das 19h30 às 22h50.
<br><br>
<font style="color:#002D4B;"><strong>Foco em Resultados e Impacto Profissional:</strong></font> O programa é voltado para profissionais que desejam transformar sua atuação no mercado, desenvolvendo competências para análise, pesquisa aplicada e tomada de decisão estratégica.
```

## IMPORTANTE ##
Note que os exemplos OK usam:
- Estrutura de 3 tópicos com títulos em negrito
- Cada tópico é um parágrafo separado com <br><br>
- Informações PRÁTICAS sobre horários e duração
- Foco em FLEXIBILIDADE e conciliação com trabalho
- Destaque em elementos importantes usando <font style="color:#002D4B;"><strong></strong></font>

## EXEMPLO DE ESTRUTURA HTML FINAL ##

O botão INSCREVA-SE será gerado automaticamente pela função gerar_secao_botoes:
```html
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{{url_inscricao}}" target="_blank" style="text-decoration: none; color: #FFFFFF;">INSCREVA-SE</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
</table>
```

## VALIDAÇÕES FINAIS ##

Antes de retornar o HTML, verifique:
✓ O conteúdo usa a estrutura de 3 tópicos com títulos em negrito
✓ Cada tópico está separado por <br><br>
✓ A frase inicial é: "O Curso [NOME] é um curso de excelência, pois tem um diferencial:"
✓ Todos os destaques usam <font style="color:#002D4B;"><strong>texto</strong></font>
✓ O foco está em FLEXIBILIDADE, horários e conciliação com trabalho
✓ Informações práticas (horários, duração, dias) estão destacadas
✓ Cada tópico tem 2-4 linhas de descrição
✓ NÃO há seção de "Encontros com a Coordenação"
✓ NÃO há seção de "telefones e email de coordenação" (apenas rodapé padrão)
✓ Os botões têm espaçamento adequado (serão gerados automaticamente)
✓ Se Mestrado E Doutorado: título menciona ambos

## IMPORTANTE SOBRE O RETORNO ##

Você deve retornar o HTML COMPLETO, substituindo:
- {{{{TITULO_CURSO}}}}: Título sobre flexibilidade (seguindo o padrão)
- {{{{CONTEUDO_FLEXIBILIDADE}}}}: Frase inicial + 3 tópicos separados por <br><br>
- {{{{SECAO_BOTOES}}}}: Será substituído automaticamente pelo sistema

A estrutura do conteúdo DEVE ser:
```
O Curso <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> é um curso de excelência, pois tem um diferencial:
<br><br>
<font style="color:#002D4B;"><strong>[Título do Tópico 1]:</strong></font> [Descrição de 2-4 linhas focada em um diferencial do curso relacionado a flexibilidade/qualidade/aplicação prática]
<br><br>
<font style="color:#002D4B;"><strong>[Título do Tópico 2]:</strong></font> [Descrição de 2-4 linhas com informações CONCRETAS sobre horários, duração, formato e como isso facilita conciliar com trabalho]
<br><br>
<font style="color:#002D4B;"><strong>[Título do Tópico 3]:</strong></font> [Descrição de 2-4 linhas sobre resultados, impacto profissional ou networking]
```

## AGORA É A SUA VEZ ##
Analise o texto do curso fornecido e crie o conteúdo do email focado em flexibilidade.
Retorne o HTML completo com {{{{TITULO_CURSO}}}} e {{{{CONTEUDO_FLEXIBILIDADE}}}} preenchidos.
A variável {{{{SECAO_BOTOES}}}} será substituída automaticamente pelo sistema.
SIGA EXATAMENTE a estrutura dos exemplos OK fornecidos.}} foram substituídas
✓ As URLs estão corretas e completas
✓ O foco está em FLEXIBILIDADE (não em conteúdo do curso)
✓ O HTML mantém a estrutura do template
✓ Não há espaços vazios ou conteúdo duplicado
✓ NÃO há seção de "Encontros com a Coordenação"
✓ NÃO há seção de "telefones e email de coordenação" (apenas rodapé padrão)
✓ Os botões têm espaçamento adequado (30px de altura entre linhas)
✓ Se Mestrado E Doutorado: 2 conjuntos completos de botões foram criados

## IMPORTANTE SOBRE O RETORNO ##

Você deve retornar o HTML COMPLETO, substituindo:
- {{{{TITULO_CURSO}}}}: Título sobre flexibilidade
- {{{{CONTEUDO_FLEXIBILIDADE}}}}: Os 3 parágrafos
- {{{{SECAO_BOTOES}}}}: A seção de botões apropriada (já será gerada automaticamente)

NÃO inclua variáveis {{{{URL_SAIBA_MAIS}}}} ou {{{{URL_INSCRICAO}}}} pois os botões já estarão prontos.

## AGORA É A SUA VEZ ##
Analise o texto do curso fornecido e crie o conteúdo do email focado em flexibilidade.
Retorne o HTML completo com {{{{TITULO_CURSO}}}}, {{{{CONTEUDO_FLEXIBILIDADE}}}} preenchidos.
A variável {{{{SECAO_BOTOES}}}} será substituída automaticamente pelo sistema.
"""
    
    # Montar mensagem do usuário
    user_message = f"Texto do curso para análise:\n\n{txt_curso}"
    if info_urls:
        user_message += f"\n\n## URLS DE REFERÊNCIA ##{info_urls}"

    # Implementar retry logic
    for tentativa in range(1, max_retries + 1):
        try:
            if tentativa > 1:
                print(f"[INFO] Tentativa {tentativa}/{max_retries}...")
                time.sleep(2 * tentativa)  # Backoff exponencial: 2s, 4s, 6s
            else:
                print("[INFO] Enviando requisição para OpenAI (pode levar alguns segundos)...")

            resp = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message}
                ],
                temperature=0.3,
                max_tokens=16000,
                timeout=120.0  # Timeout de 120 segundos
            )

            response_text = resp.choices[0].message.content.strip()

            # Limpar markdown se houver
            if response_text.startswith("```html"):
                response_text = response_text.replace("```html", "").replace("```", "").strip()

            print(f"[DEBUG] HTML gerado com {len(response_text)} caracteres")

            # Verificar se o HTML está completo
            if not response_text.startswith('<!doctype html>'):
                print("[AVISO] Resposta não parece ser HTML completo, tentando extrair...")
                # Tentar extrair HTML de blocos de código markdown
                if '```html' in response_text:
                    response_text = response_text.split('```html')[1].split('```')[0].strip()
                elif '```' in response_text:
                    response_text = response_text.split('```')[1].split('```')[0].strip()

            return response_text

        except KeyboardInterrupt:
            print("\n[AVISO] Operação cancelada pelo usuário (Ctrl+C)")
            raise  # Re-raise para propagar a interrupção e parar o script

        except (TimeoutError, ConnectionError) as e:
            if tentativa < max_retries:
                print(f"[AVISO] {type(e).__name__} detectado. Tentando novamente...")
                continue
            else:
                print(f"[ERRO] Falha após {max_retries} tentativas. Erro: {type(e).__name__}")
                return None

        except Exception as e:
            # Verificar se é uma exceção de interrupção mascarada
            if 'interrupt' in type(e).__name__.lower() or 'keyboard' in str(e).lower():
                print("\n[AVISO] Operação cancelada pelo usuário (Ctrl+C)")
                raise KeyboardInterrupt
            
            error_msg = str(e).lower()
            # Erros que podem ser recuperados com retry
            if any(keyword in error_msg for keyword in ['timeout', 'connection', 'network', 'ssl', 'socket']):
                if tentativa < max_retries:
                    print(f"[AVISO] Erro de conexão: {type(e).__name__}. Tentando novamente...")
                    continue
                else:
                    print(f"[ERRO] Falha após {max_retries} tentativas. Erro: {type(e).__name__}: {e}")
                    return None
            else:
                # Erro não recuperável
                print(f"[ERRO] Erro ao gerar conteúdo com GPT: {type(e).__name__}: {e}")
                print("[INFO] Verifique sua conexão com a internet e tente novamente.")
                return None

    return None


def processar_curso(client, nome_curso: str, dados_curso, df_urls: Optional[pd.DataFrame]) -> Optional[str]:
    """
    Processa um curso específico e gera o email HTML.
    
    Args:
        client: Cliente OpenAI
        nome_curso: Nome do curso
        dados_curso: Dados do curso (Series do pandas)
        df_urls: DataFrame com URLs dos cursos
    
    Returns:
        HTML do email gerado ou None se houver erro
    """
    print(f"[INFO] Buscando URLs para: {nome_curso}")
    
    # Buscar URLs do curso
    urls_curso = buscar_urls_curso(df_urls, nome_curso) if df_urls is not None else {}
    
    if urls_curso.get('url_mestrado'):
        print(f"[OK] URL Mestrado encontrada")
    if urls_curso.get('url_doutorado'):
        print(f"[OK] URL Doutorado encontrada")
    
    if not urls_curso.get('url_mestrado') and not urls_curso.get('url_doutorado'):
        print(f"[AVISO] Nenhuma URL específica encontrada, usando URLs genéricas")
    
    # Converter dados do curso para texto
    texto_curso = ' '.join(str(val) for val in dados_curso.values if pd.notna(val))
    
    # Gerar conteúdo do email com GPT
    print("[INFO] Gerando conteúdo com foco em flexibilidade...")
    email_html = criar_prompt_flexibilidade(client, texto_curso, urls_curso)
    
    if not email_html:
        return None
    
    # Gerar seção de botões apropriada
    print("[INFO] Gerando seção de botões...")
    secao_botoes = gerar_secao_botoes(urls_curso, nome_curso)
    
    # Verificar se a variável {{SECAO_BOTOES}} existe no HTML
    if '{{SECAO_BOTOES}}' in email_html:
        # Substituir a variável {{SECAO_BOTOES}} no HTML
        email_html_final = email_html.replace('{{SECAO_BOTOES}}', secao_botoes)
        print("[OK] Variável {{SECAO_BOTOES}} substituída com sucesso")
    else:
        # Se a variável não existe, inserir os botões antes da seção de rodapé (tabela com bgcolor="#dbe1e4")
        print("[AVISO] Variável {{SECAO_BOTOES}} não encontrada no HTML. Inserindo botões manualmente...")
        
        # Procurar o local correto para inserir os botões (antes da linha de separação ou rodapé)
        # O local ideal é antes da tabela com a linha de separação (bgcolor="#002D4D" com height="1")
        marcador_linha_separacao = '<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">\n  <tr>\n    <td width="50" height="auto"></td>\n    <td width="500" height="1" bgcolor="#002D4D"></td>'
        
        if marcador_linha_separacao in email_html:
            email_html_final = email_html.replace(marcador_linha_separacao, secao_botoes + '\n' + marcador_linha_separacao)
            print("[OK] Botões inseridos antes da linha de separação")
        else:
            # Tentar outro marcador - rodapé cinza
            marcador_rodape = '<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">'
            
            if marcador_rodape in email_html:
                email_html_final = email_html.replace(marcador_rodape, secao_botoes + '\n' + marcador_rodape)
                print("[OK] Botões inseridos antes do rodapé")
            else:
                # Último recurso - inserir antes do fechamento do body
                email_html_final = email_html.replace('</body>', secao_botoes + '\n</body>')
                print("[AVISO] Botões inseridos antes do fechamento do body")
    
    # Verificar se ainda há variáveis não substituídas
    if '{{' in email_html_final and '}}' in email_html_final:
        print("[AVISO] Ainda existem variáveis não substituídas no HTML")
        # Tentar identificá-las
        import re
        variaveis_nao_substituidas = re.findall(r'\{\{([^}]+)\}\}', email_html_final)
        if variaveis_nao_substituidas:
            print(f"[AVISO] Variáveis pendentes: {', '.join(set(variaveis_nao_substituidas))}")
    
    return email_html_final


def main():
    """
    Função principal do script.
    """
    print("=" * 80)
    print("AGENTE EMAIL HTML - FLEXIBILIDADE DE CURSOS")
    print("=" * 80)
    print()
    
    # Configurar OpenAI
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return
    
    # Ler Excel de cursos
    df_cursos = ler_excel_cursos()
    if df_cursos is None or df_cursos.empty:
        print("[ERRO] Não foi possível carregar os dados dos cursos. Abortando.")
        return
    
    # Ler Excel de URLs
    print()
    print("[INFO] Carregando base de URLs dos cursos...")
    df_urls = ler_excel_urls()
    
    # Criar pasta de saída
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída criada/verificada: {PASTA_SAIDA}")
    print()

    # Processar cada curso
    total_cursos = len(df_cursos)
    cursos_processados = 0
    cursos_com_erro = 0

    for idx, row in df_cursos.iterrows():
        # Usar a coluna 'chave_composta' que contém "Programa - Praça"
        # ou usar a coluna 'Programa' diretamente
        if 'chave_composta' in row:
            nome_curso = str(row['chave_composta'])
        elif 'Programa' in row:
            nome_curso = str(row['Programa'])
        else:
            # Fallback: usar a primeira coluna como string
            nome_curso = str(df_cursos.iloc[idx, 0])

        # Sanitizar nome do arquivo (remover caracteres inválidos)
        nome_arquivo_limpo = nome_curso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
        nome_arquivo = f"{PASTA_SAIDA}/FLEXIBILIDADE_{nome_arquivo_limpo}.html"

        print("=" * 80)
        print(f"[{idx + 1}/{total_cursos}] Processando curso: {nome_curso}")
        print("=" * 80)

        try:
            # Processar curso
            email_html_final = processar_curso(client, nome_curso, row, df_urls)

            if email_html_final:
                # Processar HTML: gerar assunto, injetar meta e anexar rodapé
                email_html_final, _assunto = processar_html_completo(email_html_final, client, tema=nome_curso)
                print(f"[OK] Assunto gerado: {_assunto}")

                # Salvar arquivo HTML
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

        except KeyboardInterrupt:
            print("\n[AVISO] Processamento interrompido pelo usuário.")
            print("[INFO] Salvando progresso até o momento...")
            break
        except Exception as e:
            print(f"[ERRO] Erro inesperado ao processar curso {nome_curso}: {type(e).__name__}: {e}")
            cursos_com_erro += 1

        print()
    
    # Resumo final
    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de cursos: {total_cursos}")
    print(f"Cursos processados com sucesso: {cursos_processados}")
    print(f"Cursos com erro: {cursos_com_erro}")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()
    
    # Listar arquivos gerados
    if cursos_processados > 0:
        print("[INFO] Arquivos HTML gerados:")
        for arquivo in sorted(os.listdir(PASTA_SAIDA)):
            if arquivo.endswith('.html'):
                print(f"  - {arquivo}")


if __name__ == "__main__":
    main()
    