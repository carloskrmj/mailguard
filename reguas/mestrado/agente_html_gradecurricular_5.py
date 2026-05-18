#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - Grade Curricular de Cursos
===============================================

Este script:
1. Lê o arquivo Excel com dados dos cursos
2. Extrai informações sobre grade curricular e disciplinas
3. Gera emails HTML focados na grade como diferencial estratégico
4. Destaca disciplinas-chave e equilíbrio teoria-prática
5. Inclui CTA para consulta completa da grade

Autor: Agente de Email Marketing - Grade Curricular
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

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_GRADE_CURRICULAR"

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
<title>FGV - Grade Curricular de Excelência</title>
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
    {{{{CONTEUDO_GRADE}}}}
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
    import re
    nome_limpo = str(nome_curso).strip()
    
    if '_' in nome_limpo:
        nome_limpo = nome_limpo.split('_', 1)[1]
    
    nome_limpo = re.sub(r'\s*\([^)]*\)\s*$', '', nome_limpo)
    
    return nome_limpo.lower().strip()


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


def criar_prompt_grade_curricular(client, txt_curso: str, urls_curso: Dict[str, Optional[str]] = None) -> str:
    """
    Cria o prompt para o GPT gerar conteúdo focado em grade curricular.
    
    Args:
        client: Cliente OpenAI
        txt_curso: Texto do curso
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
    
    SYSTEM_PROMPT = f"""
## PERSONA ##
Você é um especialista em marketing educacional focado em destacar a grade curricular como diferencial estratégico de cursos stricto sensu.

## CONTEXTUALIZAÇÃO ##
Você receberá informações sobre um curso (Mestrado/Doutorado).
Seu objetivo é criar um email HTML curto apresentando a GRADE CURRICULAR como diferencial estratégico do curso.

## TAREFA ##
Analisar o texto do curso e criar um email HTML focado em:

1. **DISCIPLINAS-CHAVE**: Destacar disciplinas estratégicas e relevantes
2. **EQUILÍBRIO TEORIA-PRÁTICA**: Como a grade equilibra fundamentos teóricos com aplicação prática
3. **DIFERENCIAIS DA GRADE**: O que torna a grade curricular única e estratégica
4. **CTA PARA CONSULTA**: Convidar para conhecer a grade completa

## INSTRUÇÕES PARA EXTRAÇÃO DE DADOS ##

Procure por:
- NOME DO CURSO: "Nome do curso:" ou título do curso
- DISCIPLINAS: Nomes de matérias, módulos, eixos temáticos
- ÁREAS DE CONHECIMENTO: Finanças, Economia, Administração, Políticas Públicas, etc.
- ESTRUTURA CURRICULAR: Como a grade é organizada (módulos, eixos, concentrações)
- CARGA HORÁRIA: Total de horas do curso
- METODOLOGIA: Aplicação prática, estudos de caso, projetos
- LINHAS DE PESQUISA: Áreas de concentração disponíveis

## TEMPLATE HTML ##
{HTML_TEMPLATE}

## ESTRUTURA DO CONTEÚDO DE GRADE CURRICULAR ##

O conteúdo DEVE seguir esta estrutura com 3 tópicos separados por <br><br>:

**Frase Inicial:**
"O Curso <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> é um curso de excelência, pois tem um diferencial:"

<br><br>

**Tópico 1 - Grade Curricular Estratégica** (2-4 linhas):
- Título: "<font style="color:#002D4B;"><strong>Grade Curricular Estratégica e Abrangente:</strong></font>"
- Destacar a estrutura da grade, áreas cobertas e amplitude
- Mencionar principais eixos temáticos ou módulos
- Exemplo: "A grade curricular foi desenhada para formar profissionais completos, cobrindo desde fundamentos teóricos até aplicações práticas. Com [X] horas de carga horária, o programa abrange [áreas principais], preparando você para os desafios do mercado."

<br><br>

**Tópico 2 - Disciplinas-Chave e Equilíbrio** (2-4 linhas):
- Título: "<font style="color:#002D4B;"><strong>Disciplinas-Chave com Equilíbrio Teoria-Prática:</strong></font>"
- Mencionar disciplinas estratégicas ou áreas de conhecimento importantes
- Destacar o equilíbrio entre teoria e prática
- Usar exemplos como: "O curso oferece disciplinas estratégicas como [exemplos], combinando rigor acadêmico com aplicação prática através de estudos de caso, projetos reais e metodologias ativas."

<br><br>

**Tópico 3 - CTA e Diferencial** (2-4 linhas):
- Título: "<font style="color:#002D4B;"><strong>Formação Completa e Reconhecida:</strong></font>"
- Reforçar o diferencial da grade para a carreira
- Incluir CTA para conhecer a grade completa
- Exemplo: "A grade foi desenvolvida para formar líderes capazes de tomar decisões estratégicas baseadas em dados e análises robustas. Conheça a grade completa e veja como ela pode impulsionar sua carreira."

## FORMATO EXATO DO CONTEÚDO ##

```
O Curso <font style="color:#002D4B;"><strong>[NOME DO CURSO]</strong></font> é um curso de excelência, pois tem um diferencial:
<br><br>
<font style="color:#002D4B;"><strong>Grade Curricular Estratégica e Abrangente:</strong></font> [Descrição de 2-4 linhas sobre a estrutura da grade, áreas cobertas, carga horária]
<br><br>
<font style="color:#002D4B;"><strong>Disciplinas-Chave com Equilíbrio Teoria-Prática:</strong></font> [Descrição de 2-4 linhas sobre disciplinas importantes e equilíbrio teoria-prática]
<br><br>
<font style="color:#002D4B;"><strong>Formação Completa e Reconhecida:</strong></font> [Descrição de 2-4 linhas sobre o diferencial e CTA para conhecer a grade completa]
```

## REGRAS CRÍTICAS DE FORMATAÇÃO ##

1. **OBRIGATÓRIO**: Usar <br><br> entre CADA tópico
2. **OBRIGATÓRIO**: Cada tópico deve ter 2-4 linhas
3. **OBRIGATÓRIO**: Total do email não pode passar de 12 linhas
4. **OBRIGATÓRIO**: Destacar títulos e palavras-chave com <font style="color:#002D4B;"><strong>texto</strong></font>
5. **OBRIGATÓRIO**: Frase inicial seguida de 3 tópicos
6. **PROIBIDO**: Parágrafos longos e corridos
7. **PROIBIDO**: Mais de 3 tópicos
8. **PROIBIDO**: Usar bullets ou listas

## REGRAS PARA TÍTULO ##

O título deve seguir este padrão:

**Para Mestrado OU Doutorado:**
- "[Tipo] em [Área]: Grade Curricular de Excelência"
- Exemplo: "Mestrado em Economia: Grade Curricular de Excelência"

**Para Mestrado E Doutorado:**
- "Mestrado e Doutorado em [Área]: Grade Curricular Estratégica"
- Exemplo: "Mestrado e Doutorado em Administração: Grade Curricular Estratégica"

**Alternativas:**
- "Conheça a Grade Curricular do [Curso]"
- "[Curso]: Currículo Alinhado ao Mercado"

O título DEVE:
- Ter no máximo 12 palavras
- Mencionar "grade curricular" ou "currículo"
- Incluir o nome do curso
- Ser profissional e objetivo

## REGRAS DE FORMATAÇÃO ##

1. **Tom**: Profissional, acadêmico mas acessível
2. **Linguagem**: Clara, destacando valor estratégico da grade
3. **Dados**: Use informações REAIS do curso fornecido
4. **Foco**: SEMPRE na grade curricular como diferencial
5. **Emojis**: NÃO usar
6. **Estrutura**: Frase inicial + 3 tópicos com títulos em negrito
7. **CTA**: Sempre incluir convite para conhecer a grade completa

## EXEMPLO DE CONTEÚDO CORRETO ##

```
O Curso <font style="color:#002D4B;"><strong>Mestrado em Administração Pública e Governo</strong></font> é um curso de excelência, pois tem um diferencial:
<br><br>
<font style="color:#002D4B;"><strong>Grade Curricular Estratégica e Abrangente:</strong></font> Com 510 horas de carga horária, a grade foi estruturada em módulos que cobrem desde fundamentos de políticas públicas até gestão estratégica e inovação no setor público. O currículo abrange economia do setor público, análise de políticas, métodos quantitativos e gestão de projetos governamentais.
<br><br>
<font style="color:#002D4B;"><strong>Disciplinas-Chave com Equilíbrio Teoria-Prática:</strong></font> O programa oferece disciplinas estratégicas como Economia Política, Análise de Políticas Públicas e Gestão de Recursos Públicos, combinando rigor acadêmico com aplicação prática. Estudos de caso reais, simulações e projetos aplicados garantem que você desenvolva competências imediatamente aplicáveis.
<br><br>
<font style="color:#002D4B;"><strong>Formação Completa e Reconhecida:</strong></font> A grade foi desenvolvida para formar líderes capazes de analisar, desenhar e implementar políticas públicas de alto impacto. Conheça a grade completa e veja como ela pode transformar sua atuação no setor público.
```

## VALIDAÇÕES FINAIS ##

Antes de retornar o HTML, verifique:
✓ O conteúdo tem a frase inicial + 3 tópicos
✓ Cada tópico está separado por <br><br>
✓ Todos os títulos usam <font style="color:#002D4B;"><strong>texto</strong></font>
✓ O foco está na GRADE CURRICULAR
✓ Cada tópico tem 2-4 linhas
✓ Há CTA para conhecer a grade completa
✓ NÃO há seção de "Encontros com a Coordenação"
✓ NÃO há seção extra de contato (apenas rodapé padrão)

## IMPORTANTE SOBRE O RETORNO ##

Você deve retornar o HTML COMPLETO, substituindo:
- {{{{TITULO_CURSO}}}}: Título sobre grade curricular
- {{{{CONTEUDO_GRADE}}}}: Frase inicial + 3 tópicos separados por <br><br>
- {{{{SECAO_BOTOES}}}}: Será substituído automaticamente pelo sistema

## AGORA É A SUA VEZ ##
Analise o texto do curso e crie o conteúdo do email focado em grade curricular.
Retorne o HTML completo com {{{{TITULO_CURSO}}}} e {{{{CONTEUDO_GRADE}}}} preenchidos.
SIGA EXATAMENTE a estrutura especificada.
"""
    
    user_message = f"Texto do curso para análise:\n\n{txt_curso}"
    if info_urls:
        user_message += f"\n\n## URLS DE REFERÊNCIA ##{info_urls}"
    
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
    
    print("[INFO] Gerando conteúdo com foco em grade curricular...")
    email_html = criar_prompt_grade_curricular(client, texto_curso, urls_curso)
    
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
        import re
        variaveis_nao_substituidas = re.findall(r'\{\{([^}]+)\}\}', email_html_final)
        if variaveis_nao_substituidas:
            print(f"[AVISO] Variáveis pendentes: {', '.join(set(variaveis_nao_substituidas))}")
    
    return email_html_final


def main():
    """Função principal do script."""
    print("=" * 80)
    print("AGENTE EMAIL HTML - GRADE CURRICULAR DE CURSOS")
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
        
        # Formatar nome do arquivo: GRADE_CURRICULAR_PRAÇA_NomeCurso.html
        # Remove caracteres inválidos para nome de arquivo
        nome_arquivo_seguro = nome_curso.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        praca_segura = praca.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')
        
        nome_arquivo = f"{PASTA_SAIDA}/GRADE_CURRICULAR_{praca_segura}_{nome_arquivo_seguro}.html"
        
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
    