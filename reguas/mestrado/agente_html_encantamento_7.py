#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - Encantamento
=================================

Este script:
1. Lê o arquivo Excel com dados dos cursos
2. Extrai informações sobre perfil do egresso e transformação
3. Gera emails HTML de encantamento SEM apelo comercial direto
4. Destaca transformação profissional, comunidade FGV e impacto acadêmico
5. Foca em inspirar e encantar o candidato

Agente de Email Marketing - Encantamento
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
PASTA_SAIDA = "HTML_ENCANTAMENTO"

# imagem header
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
<title>FGV - Transforme sua Trajetória</title>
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
    {{{{CONTEUDO_ENCANTAMENTO}}}}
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


def extrair_perfil_egresso(texto_curso: str) -> Optional[str]:
    """
    Extrai informações sobre o perfil do egresso do texto do curso.
    Procura por padrões relacionados a perfil, egresso, formação, etc.
    """
    texto_lower = texto_curso.lower()
    
    # Padrões para encontrar perfil do egresso
    padroes_perfil = [
        r'perfil do egresso[:\s]+([^.]+\.)',
        r'o egresso[:\s]+([^.]+\.)',
        r'ao final do curso[,\s]+([^.]+\.)',
        r'formar[áa]\s+([^.]+\.)',
        r'preparar[áa]\s+([^.]+\.)',
        r'capacitar[áa]\s+([^.]+\.)',
    ]
    
    for padrao in padroes_perfil:
        match = re.search(padrao, texto_lower)
        if match:
            perfil = match.group(1).strip()
            print(f"[DEBUG] Perfil do egresso encontrado: {perfil[:100]}...")
            return perfil
    
    print("[INFO] Perfil do egresso específico não encontrado, será inferido do contexto")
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


def criar_prompt_encantamento(client, txt_curso: str, perfil_egresso: Optional[str], urls_curso: Dict[str, Optional[str]] = None) -> str:
    """
    Cria o prompt para o GPT gerar conteúdo de encantamento.
    
    Args:
        client: Cliente OpenAI
        txt_curso: Texto do curso
        perfil_egresso: Perfil do egresso extraído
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
    
    info_perfil = f"\nPERFIL DO EGRESSO: {perfil_egresso}" if perfil_egresso else "\nPERFIL DO EGRESSO: Não especificado (inferir do contexto)"
    
    SYSTEM_PROMPT = f"""
## PERSONA ##
Você é um especialista em storytelling e comunicação emocional, focado em encantar candidatos através de narrativas inspiradoras sobre transformação e pertencimento.

## CONTEXTUALIZAÇÃO ##
Você receberá informações sobre um curso (Mestrado/Doutorado).
Seu objetivo é criar um email HTML de ENCANTAMENTO que venda o curso SEM apelo comercial direto.
O email deve despertar o desejo de fazer parte de algo maior, destacando:
- Transformação profissional
- Comunidade FGV (networking, pertencimento)
- Impacto acadêmico e legado

## TOM DO EMAIL ##
- ENCANTADOR e ENVOLVENTE
- SEM apelo comercial direto (não "vender" explicitamente)
- Focado em TRANSFORMAÇÃO e PERTENCIMENTO
- Linguagem que desperta DESEJO de fazer parte
- Destaca a COMUNIDADE FGV e o LEGADO
- Tom aspiracional que eleva o candidato
- NÃO mencionar preços, descontos ou promoções
- NÃO usar linguagem de vendas ("compre", "aproveite", "oferta")

## VARIÁVEIS ##
- {{{{NOME_DO_CURSO}}}}: Nome completo do curso
- {{{{PERFIL_DO_EGRESSO}}}}: Descrição do perfil do egresso

## TAREFA ##
Criar um email HTML de encantamento focado em:

1. **TRANSFORMAÇÃO PROFISSIONAL**: Como o conhecimento transforma carreiras e vidas
2. **COMUNIDADE FGV**: O valor de fazer parte de uma rede de excelência
3. **IMPACTO ACADÊMICO**: O legado e contribuição que o aluno pode deixar

## TEMPLATE HTML ##
{HTML_TEMPLATE}

## ESTRUTURA DO CONTEÚDO DE ENCANTAMENTO ##

O conteúdo DEVE seguir esta estrutura com 3 parágrafos separados por <br><br>:

**Parágrafo 1 - Transformação Profissional** (2-4 linhas):
- Começar falando sobre a jornada de transformação
- Mencionar o curso como catalisador dessa mudança
- Usar linguagem que inspire e eleve
- NÃO usar linguagem de vendas
- NÃO usar travessões (–) para separar ideias
- Exemplo: "Algumas decisões têm o poder de redefinir trajetórias. O <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> representa essa oportunidade de expandir horizontes, aprofundar conhecimentos e se posicionar entre os profissionais mais preparados do mercado."

<br><br>

**Parágrafo 2 - Comunidade FGV e Pertencimento** (2-4 linhas):
- Falar sobre a comunidade FGV e o networking
- Destacar o valor de fazer parte de uma rede de excelência
- Mencionar ex-alunos, conexões e portas que se abrem
- Criar senso de pertencimento
- NÃO usar travessões (–) para separar ideias
- Exemplo: "Ao ingressar no programa, você passa a fazer parte de uma <font style="color:#002D4B;"><strong>comunidade de excelência</strong></font>, formada por profissionais, pesquisadores e líderes que compartilham a mesma visão de impacto. São conexões que transcendem a sala de aula e acompanham você por toda a carreira."

<br><br>

**Parágrafo 3 - Impacto e Legado** (2-4 linhas):
- Falar sobre o impacto acadêmico e profissional
- Mencionar o legado que o aluno pode construir
- Convite suave para conhecer mais (sem pressão de venda)
- Tom de convite elegante, não de venda
- NÃO usar travessões (–) para separar ideias
- Exemplo: "Este é o momento de <font style="color:#002D4B;"><strong>construir seu legado</strong></font>. De contribuir com pesquisas relevantes, de liderar transformações e de deixar sua marca no mundo. Conheça mais sobre como essa jornada pode começar. Estamos prontos para recebê-lo."

## FORMATO EXATO DO CONTEÚDO ##

IMPORTANTE: NUNCA use travessões (–) ou hífens longos para separar ideias. Use vírgulas, pontos ou conectivos naturais como "que representa", "formada por", "sendo", etc.

```
Algumas decisões têm o poder de redefinir trajetórias. O <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> representa essa oportunidade [continuar texto sobre transformação profissional].
<br><br>
Ao ingressar no programa, você passa a fazer parte de uma <font style="color:#002D4B;"><strong>comunidade de excelência</strong></font>, formada por [continuar texto sobre comunidade FGV e networking].
<br><br>
Este é o momento de <font style="color:#002D4B;"><strong>construir seu legado</strong></font>. [Continuar com convite elegante para conhecer mais].
```

## REGRAS CRÍTICAS ##

1. **OBRIGATÓRIO**: Tom ENCANTADOR e SEM apelo comercial
2. **OBRIGATÓRIO**: Foco em TRANSFORMAÇÃO, COMUNIDADE e LEGADO
3. **OBRIGATÓRIO**: Usar <br><br> entre CADA parágrafo
4. **OBRIGATÓRIO**: Cada parágrafo deve ter 2-4 linhas
5. **OBRIGATÓRIO**: Destacar elementos importantes com <font style="color:#002D4B;"><strong>texto</strong></font>
6. **PROIBIDO**: Linguagem de vendas ("compre", "aproveite", "não perca")
7. **PROIBIDO**: Mencionar preços, descontos ou promoções
8. **PROIBIDO**: Tom urgente ou de pressão
9. **PROIBIDO**: Mais de 3 parágrafos
10. **PROIBIDO**: Mencionar diferenciais técnicos detalhados (carga horária, metodologia específica)
11. **PROIBIDO**: Usar travessões (–) ou hífens longos para separar ideias. Use vírgulas, pontos ou conectivos naturais
12. **PROIBIDO**: Padrões de escrita típicos de IA como "X – uma Y" ou "algo – algo". Reescreva usando conectivos como "que é", "sendo", "e representa", etc.

## REGRAS PARA TÍTULO ##

O título deve ser ENCANTADOR e seguir este padrão:

- "Transforme sua Trajetória com o [Curso]"
- "Faça Parte de uma Comunidade de Excelência"
- "[Curso]: Onde Grandes Carreiras São Construídas"
- "Sua Jornada de Transformação Começa Aqui"
- "Construa seu Legado com a FGV"

O título DEVE:
- Ser ENCANTADOR e ASPIRACIONAL
- Ter no máximo 10 palavras
- Focar em transformação, comunidade ou legado
- NÃO parecer propaganda ou venda

## EXEMPLO DE CONTEÚDO CORRETO ##

```
Algumas decisões têm o poder de redefinir trajetórias. O <font style="color:#002D4B;"><strong>Mestrado em Administração de Empresas</strong></font> representa essa oportunidade de expandir horizontes, aprofundar conhecimentos e se posicionar entre os profissionais mais preparados do mercado. É o momento de dar o próximo passo na sua jornada de crescimento.
<br><br>
Ao ingressar no programa, você passa a fazer parte de uma <font style="color:#002D4B;"><strong>comunidade de excelência</strong></font>, formada por profissionais, pesquisadores e líderes que compartilham a mesma visão de impacto. São conexões que transcendem a sala de aula e acompanham você por toda a carreira, abrindo portas e criando oportunidades únicas.
<br><br>
Este é o momento de <font style="color:#002D4B;"><strong>construir seu legado</strong></font>. De contribuir com pesquisas relevantes, de liderar transformações em sua área e de deixar sua marca no mundo. Conheça mais sobre como essa jornada pode começar. Estamos prontos para recebê-lo na FGV.
```

## OUTRO EXEMPLO ##

```
Há momentos na vida em que uma escolha pode mudar tudo. O <font style="color:#002D4B;"><strong>Doutorado em Economia</strong></font> representa a decisão de ir além, de se aprofundar em conhecimentos que poucos dominam e de se preparar para influenciar os rumos da sociedade.
<br><br>
Na FGV, você encontrará mais do que um programa acadêmico. Encontrará uma <font style="color:#002D4B;"><strong>comunidade vibrante de mentes brilhantes</strong></font>, com professores renomados, colegas inspiradores e uma rede de ex-alunos que ocupam posições de destaque em todo o mundo. Fazer parte dessa comunidade é fazer parte da história.
<br><br>
Seu <font style="color:#002D4B;"><strong>impacto começa aqui</strong></font>. As pesquisas desenvolvidas, as ideias compartilhadas e as soluções criadas constroem um legado que transcende você. Descubra como essa jornada transformadora pode ser sua. Estamos ansiosos para conhecê-lo.
```

## VALIDAÇÕES FINAIS ##

Antes de retornar o HTML, verifique:
✓ O tom é ENCANTADOR e SEM apelo comercial
✓ O foco está em TRANSFORMAÇÃO, COMUNIDADE e LEGADO
✓ NÃO há linguagem de vendas ou urgência
✓ O conteúdo tem 3 parágrafos separados por <br><br>
✓ Cada parágrafo tem 2-4 linhas
✓ Elementos importantes destacados com <font style="color:#002D4B;"><strong>texto</strong></font>
✓ Convite elegante no final (não venda)
✓ NÃO há seção de "Encontros com a Coordenação"
✓ NÃO há travessões (–) no texto. Se encontrar, substitua por vírgulas, pontos ou conectivos naturais

## IMPORTANTE SOBRE O RETORNO ##

Você deve retornar o HTML COMPLETO, substituindo:
- {{{{TITULO_CURSO}}}}: Título ENCANTADOR sobre transformação/comunidade/legado
- {{{{CONTEUDO_ENCANTAMENTO}}}}: 3 parágrafos encantadores separados por <br><br>
- {{{{SECAO_BOTOES}}}}: Será substituído automaticamente pelo sistema

## AGORA É A SUA VEZ ##
Analise o texto do curso e crie o conteúdo do email de ENCANTAMENTO.
Use tom ENCANTADOR. SEM apelo comercial. Foque em TRANSFORMAÇÃO, COMUNIDADE e LEGADO.
Retorne o HTML completo com {{{{TITULO_CURSO}}}} e {{{{CONTEUDO_ENCANTAMENTO}}}} preenchidos.
Perfil do egresso disponível: {info_perfil}
"""
    
    user_message = f"Texto do curso para análise:\n\n{txt_curso}"
    if info_urls:
        user_message += f"\n\n## URLS DE REFERÊNCIA ##{info_urls}"
    user_message += info_perfil
    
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
    """Processa um curso específico e gera o email HTML de encantamento."""
    print(f"[INFO] Buscando URLs para: {nome_curso}")
    
    urls_curso = buscar_urls_curso(df_urls, nome_curso) if df_urls is not None else {}
    
    if urls_curso.get('url_mestrado'):
        print(f"[OK] URL Mestrado encontrada")
    if urls_curso.get('url_doutorado'):
        print(f"[OK] URL Doutorado encontrada")
    
    if not urls_curso.get('url_mestrado') and not urls_curso.get('url_doutorado'):
        print(f"[AVISO] Nenhuma URL específica encontrada, usando URLs genéricas")
    
    texto_curso = ' '.join(str(val) for val in dados_curso.values if pd.notna(val))
    
    # Extrair perfil do egresso
    print("[INFO] Buscando perfil do egresso...")
    perfil_egresso = extrair_perfil_egresso(texto_curso)
    
    if perfil_egresso:
        print(f"[OK] Perfil do egresso encontrado")
    else:
        print("[INFO] Perfil do egresso será inferido do contexto")
    
    print("[INFO] Gerando conteúdo de encantamento...")
    email_html = criar_prompt_encantamento(client, texto_curso, perfil_egresso, urls_curso)
    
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
    print("AGENTE EMAIL HTML - ENCANTAMENTO")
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
        
        # Formatar nome do arquivo: ENCANTAMENTO_PRAÇA_NomeCurso.html
        # Remove caracteres inválidos para nome de arquivo
        nome_arquivo_seguro = nome_curso.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        praca_segura = praca.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        
        nome_arquivo = f"{PASTA_SAIDA}/ENCANTAMENTO_{praca_segura}_{nome_arquivo_seguro}.html"
        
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
