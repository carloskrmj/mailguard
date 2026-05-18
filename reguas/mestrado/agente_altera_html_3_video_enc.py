#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Altera HTML - Processador de HTMLs de Vídeo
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
PASTA_SAIDA = "HTML_VIDEO_ENCONTROS"

# Nova URL da imagem header
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"

# Substituição de email
EMAIL_ANTIGO = "processoseletivo@fgv.br"
EMAIL_NOVO = "faleconosco@fgv.br"

# Caminho do arquivo Excel com vídeos
CAMINHO_EXCEL_VIDEOS = r"C:\Users\sicri\OneDrive\Documentos\PTK\FGV\PROJETOS\HTML\Banco_de_videos_e_thumbs_Mestradao.xlsx"

# Caminho do arquivo de chave OpenAI
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# URL do thumb genérico
url_thumb_generica = "https://www18.fgv.br/mailing/IA_e_Inovacao/Comite_de_IA/thumb_generico.png"

# HTML template completo (fornecido pelo usuário)
# Nota: {URL_VIDEO} será substituído dinamicamente
HTML_TEMPLATE_BASE = """<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>FGV MESTRADO PROFISSIONAL</title>
  </head>

  <body
    bgcolor="#FFFFFF"
    leftmargin="0"
    topmargin="0"
    marginwidth="0"
    marginheight="0"
    style="font-family: Arial, verdana, sans-serif;"
  >
    <table
      width="600"
      height="auto"
      border="0"
      cellpadding="0"
      cellspacing="0"
      align="center"
    >
      <tr>
        <td width="600" height="auto">
          <img
            src="{NOVA_URL_HEADER}"
            width="600"
            height="auto"
            alt="Além de tudo, FGV"
            style="display: block; border: 0"
          />
        </td>
      </tr>
    </table>
    <table
      width="600"
      height="auto"
      border="0"
      cellpadding="0"
      cellspacing="0"
      align="center"
    >
      <tr>
        <td width="50" height="auto"></td>
        <td width="500" height="40"></td>
        <td width="50" height="auto"></td>
      </tr>
      <tr>
        <td width="50" height="auto"></td>
        <td width="500" height="auto">
          <p
            style="
              font-family: Arial, verdana, sans-serif;
              font-size: 14px;
              line-height: 1.5;
              margin: 0;
              color: #5c5b5f;
              letter-spacing: -0.2px;
            "
          >
            Prepare-se para assumir os mais altos cargos na esfera econômica com
            o Mestrado Profissional em Economia e Finanças da FGV EPPG. O
            programa trabalha a formação de líderes, proporcionando uma educação
            de excelência totalmente adaptada à rotina corporativa.<br /><br />

            <strong>Teoria e aplicação integradas:</strong> combinamos teoria e
            aplicação de maneira única, utilizando intensivamente dados e
            estudos de caso para expandir o conhecimento dos alunos. Nosso foco
            é proporcionar uma formação prática e relevante, preparando-os para
            enfrentar desafios reais do mercado de trabalho.<br /><br />

            <strong>Desenvolvimento de carreira:</strong> além de impulsionar o
            desenvolvimento de carreira, nosso programa oferece uma compreensão
            aprofundada dos problemas enfrentados no mercado atual. Estamos
            comprometidos em formar profissionais capazes de liderar e inovar em
            seus campos de atuação.<br /><br />

            <strong>Portas abertas para novos horizontes:</strong> o Mestrado
            Profissional da FGV EPPG não é apenas um programa acadêmico, é um
            impulsionador para novos aprofundamentos teóricos. Abre as portas
            para oportunidades de doutorado profissional ou acadêmico, ampliando
            ainda mais suas possibilidades de crescimento e contribuição para o
            cenário econômico.<br /><br />

            Veja o depoimento do coordenador:
          </p>
        </td>
        <td width="50" height="auto"></td>
      </tr>
    </table>
    <table
      width="600"
      height="auto"
      border="0"
      cellpadding="0"
      cellspacing="0"
      align="center"
      bgcolor="#FFFFFF"
    >
      <tr>
        <td width="50" height="auto"></td>
        <td width="500" height="20"></td>
        <td width="50" height="auto"></td>
      </tr>
      <tr>
        <td width="50" height="auto"></td>
        <td width="500">
          <a href="{URL_VIDEO}" target="_blank"
            ><img
              src="{URL_THUMB}"
              width="500"
              height="auto"
              alt="Tema"
              style="display: block"
          /></a>
        </td>
        <td width="50" height="auto"></td>
      </tr>
    </table>
    <table
      width="600"
      height="auto"
      border="0"
      cellpadding="0"
      cellspacing="0"
      align="center"
      bgcolor="#FFFFFF"
    >
      <tr>
        <td width="50" height="auto"></td>
        <td width="500" height="40"></td>
        <td width="50" height="auto"></td>
      </tr>
    </table>

    <!--início da estrutura do botão INSCREVA-SE-->
   
    <table
      width="600"
      height="auto"
      border="0"
      cellpadding="0"
      cellspacing="0"
      align="center"
    >
      <tr>
        <td width="50" height="auto"></td>
        <td width="500" height="40"></td>
        <td width="50" height="auto"></td>
      </tr>
      <tr>
        <td width="200" height="auto"></td>
        <td width="200" height="45" bgcolor="#002D4B">
          <p
            style="
              font-family: Arial, Verdana, sans-serif;
              font-size: 16px;
              line-height: 21px;
              margin: 0px;
              text-align: center;
              color: #ffffff;
            "
          >
            <strong
              ><a
                href="{URL_CURSO}"
                target="_blank"
                style="text-decoration: none; color: #ffffff"
                >INSCREVA-SE</a
              ></strong
            >
          </p>
        </td>
        <td width="200" height="auto"></td>
      </tr>
      <tr>
        <td width="50" height="auto"></td>
        <td width="500" height="30"></td>
        <td width="50" height="auto"></td>
      </tr>
    </table>
    <!--fim da estrutura do botão INSCREVA-SE-->

   
   <table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
      <td width="50" height="auto"></td>
      <td width="500" height="1" bgcolor="#002D4D"></td>
      <td width="50" height="auto"></td>
  </tr>
  <tr>
      <td width="50" height="auto"></td>
      <td width="500" height="20"></td>
      <td width="50" height="auto"></td>
    </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="auto"><p style="font-family: Arial, verdana, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px; text-align: center;"><font style="color:#003a79;"><strong>: : : ENCONTROS COM A COORDENAÇÃO : : :</strong></font>
    <br/>
    Uma oportunidade para tirar todas as suas dúvidas diretamente com a coordenação do curso.</p></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
      <td width="50" height="auto"></td>
      <td width="500" height="20"></td>
      <td width="50" height="auto"></td>
    </tr>
    <tr>
    <td width="200" height="50"></td>
    <td width="200" height="auto" align="center" bgcolor="#003a79">
    <a href="https://eesp.fgv.br/evento/encontro-com-coordenacao-mdpe-6" target="_blank" style="text-decoration: none; color: #FFFFFF; font-family: Arial, Verdana, sans-serif; font-size: 14px; text-transform: uppercase;"><strong>Participe do próximo encontro</strong></a>
    </td>
    <td width="200" height="auto"></td>
  </tr>
    <tr>
      <td width="50" height="auto"></td>
      <td width="500" height="20"></td>
      <td width="50" height="auto"></td>
    </tr>
  <tr>
      <td width="50" height="auto"></td>
      <td width="500" height="1" bgcolor="#002D4D"></td>
      <td width="50" height="auto"></td>
  </tr>
  <tr>
      <td width="50" height="auto"></td>
      <td width="500" height="35"></td>
      <td width="50" height="auto"></td>
    </tr>
  </table>
    <table
      width="600"
      border="0"
      cellspacing="0"
      cellpadding="0"
      align="center"
      bgcolor="#dbe1e4"
    >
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
          <p
            style="
              font-family: Arial, verdana, sans-serif;
              color: #003a78;
              font-size: 16px;
              line-height: 23px;
              margin: 0px;
              letter-spacing: 0.3px;
            "
          >
            Caso haja dúvidas, você poderá entrar em contato com a FGV pelo
            e-mail
            <a
              href="mailto:faleconosco@fgv.br"
              target="_blank"
              style="color: #002d4b; text-decoration: none"
              ><strong>faleconosco@fgv.br</strong></a
            >
            ou pelo telefone
            <strong style="color: #002d4b">0800-334-4444</strong>
          </p>
        </td>
        <td width="50"></td>
        <td width="150">
          <a
            href="https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0"
            target="_blank"
            style="border: 0"
            ><img
              src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png"
              style="display: block; border: 0"
              alt="Graduação FGV"
              width="150"
              height="auto"
          /></a>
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
    <table
      width="600"
      height="auto"
      border="0"
      cellpadding="0"
      cellspacing="0"
      align="center"
    >
      <tr>
        <td width="600" height="30"></td>
      </tr>
      <tr>
        <td width="600" height="auto">
          <img
            src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/12111_mestradao_mpe/images/footer.png"
            width="600"
            height="auto"
            alt="Além de tudo, FGV"
            style="display: block; border: 0"
          />
        </td>
      </tr>
    </table>
    <!--Barra DICOM 2024 Portugues-->
    <table
      width="600"
      height="53"
      border="0"
      cellpadding="0"
      cellspacing="0"
      align="center"
    >
      <tr>
        <td width="auto" height="auto" bgcolor="#ffffff">
          <a href="https://portal.fgv.br/" target="_blank"
            ><img
              src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/12111_mestradao_mpe/images/barra_dicom_600px_pt_01.jpg"
              width="363"
              height="53"
              alt="DICOM"
              style="display: block; border: 0px"
          /></a>
        </td>
        <td bgcolor="#ffffff">
          <a href="https://www.linkedin.com/company/fgv" target="_blank"
            ><img
              src="https://www18.fgv.br/mailing/_BARRA_DICOM/2024/600/pt/imagens/barra_dicom_600px_pt_02.jpg"
              width="42"
              height="53"
              alt="LinkedIn"
              style="display: block; border: 0px"
          /></a>
        </td>
        <td bgcolor="#ffffff">
          <a href="https://www.facebook.com/FGV/" target="_blank"
            ><img
              src="https://www18.fgv.br/mailing/_BARRA_DICOM/2024/600/pt/imagens/barra_dicom_600px_pt_03.jpg"
              width="26"
              height="53"
              alt="LinkedIn"
              style="display: block; border: 0px"
          /></a>
        </td>
        <td width="auto" height="auto" bgcolor="#ffffff">
          <a href="https://www.instagram.com/FGV.OFICIAL/" target="_blank"
            ><img
              src="https://www18.fgv.br/mailing/_BARRA_DICOM/2024/600/pt/imagens/barra_dicom_600px_pt_04.jpg"
              width="27"
              height="53"
              alt="Facebook"
              style="display: block; border: 0px"
          /></a>
        </td>
        <td width="auto" height="auto" bgcolor="#ffffff">
          <a href="https://twitter.com/fgv" target="_blank"
            ><img
              src="https://www18.fgv.br/mailing/_BARRA_DICOM/2024/600/pt/imagens/barra_dicom_600px_pt_05.jpg"
              width="26"
              height="53"
              alt="Instagram"
              style="display: block; border: 0px"
          /></a>
        </td>
        <td bgcolor="#ffffff">
          <a href="https://www.tiktok.com/@fgv.oficial" target="_blank"
            ><img
              src="https://www18.fgv.br/mailing/_BARRA_DICOM/2024/600/pt/imagens/barra_dicom_600px_pt_06.jpg"
              width="26"
              height="53"
              alt="Twitter"
              style="display: block; border: 0px"
          /></a>
        </td>
        <td bgcolor="#ffffff">
          <a href="https://www.youtube.com/fgv" target="_blank"
            ><img
              src="https://www18.fgv.br/mailing/_BARRA_DICOM/2024/600/pt/imagens/barra_dicom_600px_pt_07.jpg"
              width="27"
              height="53"
              alt="YouTube"
              style="display: block; border: 0px"
          /></a>
        </td>
        <td bgcolor="#ffffff">
          <a href="https://portal.fgv.br/redes-sociais" target="_blank"
            ><img
              src="https://www18.fgv.br/mailing/_BARRA_DICOM/2024/600/pt/imagens/barra_dicom_600px_pt_08.jpg"
              width="63"
              height="53"
              alt="Mais"
              style="display: block; border: 0px"
          /></a>
        </td>
      </tr>
    </table>
    <!--Barra DICOM 2024 Portugues-->
  </body>
</html>
"""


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
            model="gpt-4.1",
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
    - Nome do Programa (nome do curso)
    - PRAÇA (localização)
    - Escola (instituição)
    - Link da Pagina do Curso (site do curso)
    """
    df_cursos = pd.read_excel('Banco_de_videos_e_thumbs_Mestradao.xlsx', sheet_name='Programas', engine='openpyxl')

    # Criar chave composta (nome do curso + praça) como guardrail
    df_cursos['chave_composta'] = df_cursos['Nome do Programa'].astype(str) + ' - ' + df_cursos['PRAÇA'].astype(str)

    print(f"[INFO] {len(df_cursos)} cursos carregados")
    print("\n[DEBUG] Cursos carregados:")
    print(df_cursos[['chave_composta', 'Escola']].to_string())

    return df_cursos


def ler_excel_videos() -> Optional[pd.DataFrame]:
  
    try:
        if not os.path.exists(CAMINHO_EXCEL_VIDEOS):
            print(f"[ERRO] Arquivo Excel de vídeos não encontrado: {CAMINHO_EXCEL_VIDEOS}")
            return None
        
        print(f"[INFO] Lendo arquivo Excel de vídeos: {os.path.basename(CAMINHO_EXCEL_VIDEOS)}")
        print(f"[INFO] Caminho completo: {CAMINHO_EXCEL_VIDEOS}")
        
        df_videos = pd.read_excel(CAMINHO_EXCEL_VIDEOS, sheet_name='Programas', engine='openpyxl')
        
        print(f"[OK] Arquivo de vídeos lido com sucesso!")
        print(f"[INFO] Total de linhas: {len(df_videos)}")
        print(f"[INFO] Total de colunas: {len(df_videos.columns)}")
        print(f"[INFO] Colunas encontradas: {list(df_videos.columns)}")
        
        # Mostrar preview dos dados
        if len(df_videos) > 0:
            print(f"[DEBUG] Primeiras 3 linhas do Excel:")
            print(df_videos.head(3).to_string())
        
        return df_videos
        
    except PermissionError:
        print(f"[ERRO] Arquivo Excel de vídeos está sendo usado por outro programa.")
        return None
    except Exception as e:
        print(f"[ERRO] Erro ao ler arquivo Excel de vídeos: {e}")
        import traceback
        traceback.print_exc()
        return None

def limpar_nome_curso(nome_curso: str) -> str:
    """
    Limpa o nome do curso removendo prefixos de cidade e sufixos entre parênteses.
    Também normaliza acentos para facilitar o matching.

    Args:
        nome_curso: Nome original do curso

    Returns:
        Nome limpo para matching
    """
    import re
    import unicodedata
    nome_limpo = str(nome_curso).strip()

    # Remover prefixo de cidade (ex: "BRASÍLIA_", "RIO DE JANEIRO_", "SÃO PAULO_")
    if '_' in nome_limpo:
        nome_limpo = nome_limpo.split('_', 1)[1]

    # Remover sufixos entre parênteses (ex: "(MAP)", "(MEX)", "(MIM)")
    nome_limpo = re.sub(r'\s*\([^)]*\)\s*$', '', nome_limpo)
    
    # Normalizar acentos (remover acentos para matching mais flexível)
    nome_limpo = unicodedata.normalize('NFKD', nome_limpo).encode('ascii', 'ignore').decode('ascii')

    return nome_limpo.lower().strip()

def buscar_url_video(df_videos: pd.DataFrame, nome_curso: str) -> Optional[str]:
 
    if df_videos is None or df_videos.empty:
        print("[ERRO] DataFrame de vídeos está vazio ou None")
        return None
    
    # Verificar se as colunas necessárias existem
    colunas = df_videos.columns.tolist()
    print(f"[DEBUG] Colunas disponíveis no Excel de vídeos: {colunas}")
    
    # Procurar coluna "Programa" (pode ter variações)
    coluna_programa = None
    for col in colunas:
        col_lower = col.lower()
        if 'programa' in col_lower:
            coluna_programa = col
            print(f"[DEBUG] Coluna 'Programa' encontrada: '{col}'")
            break
    
    # Se não encontrou, tentar outras variações
    if not coluna_programa:
        for col in colunas:
            col_lower = col.lower()
            if 'curso' in col_lower or 'nome' in col_lower:
                coluna_programa = col
                print(f"[DEBUG] Coluna alternativa encontrada: '{col}'")
                break
    
    # Procurar coluna "URL VÍDEO" (pode ter variações)
    coluna_url = None
    for col in colunas:
        col_lower = col.lower()
        if 'url' in col_lower and ('vídeo' in col_lower or 'video' in col_lower):
            coluna_url = col
            print(f"[DEBUG] Coluna 'URL VÍDEO' encontrada: '{col}'")
            break
    
    # Se não encontrou, tentar apenas "url"
    if not coluna_url:
        for col in colunas:
            col_lower = col.lower()
            if 'url' in col_lower:
                coluna_url = col
                print(f"[DEBUG] Coluna 'URL' encontrada: '{col}'")
                break
    
    if not coluna_programa or not coluna_url:
        print(f"[ERRO] Colunas necessárias não encontradas.")
        print(f"[INFO] Colunas disponíveis: {colunas}")
        print(f"[INFO] Procurando por: 'Programa' e 'URL VÍDEO'")
        print(f"[INFO] Coluna Programa encontrada: {coluna_programa}")
        print(f"[INFO] Coluna URL encontrada: {coluna_url}")
        return None
    
    print(f"[DEBUG] Buscando curso: '{nome_curso}'")
    print(f"[DEBUG] Usando coluna Programa: '{coluna_programa}'")
    print(f"[DEBUG] Usando coluna URL: '{coluna_url}'")
    
    # Mostrar alguns valores da coluna Programa para debug
    valores_programa = df_videos[coluna_programa].dropna().head(5).tolist()
    print(f"[DEBUG] Primeiros valores na coluna '{coluna_programa}': {valores_programa}")
    
    # Buscar o curso (fazendo match parcial/flexível)
    nome_curso_limpo = limpar_nome_curso(nome_curso)
    print(f"[DEBUG] Nome do curso limpo: '{nome_curso_limpo}'")
    
    # Criar coluna temporária normalizada para matching
    import unicodedata
    def normalizar_texto(texto):
        txt = str(texto).lower().strip()
        return unicodedata.normalize('NFKD', txt).encode('ascii', 'ignore').decode('ascii')
    
    df_videos['_programa_normalizado'] = df_videos[coluna_programa].apply(normalizar_texto)
    
    # Tentar match exato primeiro
    match = df_videos[df_videos['_programa_normalizado'] == nome_curso_limpo]
    
    # Se não encontrar, tentar match parcial
    if match.empty:
        print(f"[DEBUG] Match exato não encontrado, tentando match parcial...")
        match = df_videos[df_videos['_programa_normalizado'].str.contains(nome_curso_limpo, na=False, regex=False)]
    
    # Se ainda não encontrar, tentar match reverso (nome do curso contém o programa)
    if match.empty:
        print(f"[DEBUG] Match parcial não encontrado, tentando match reverso...")
        for idx, row in df_videos.iterrows():
            programa_valor = row['_programa_normalizado']
            if nome_curso_limpo in programa_valor or programa_valor in nome_curso_limpo:
                match = df_videos.iloc[[idx]]
                print(f"[DEBUG] Match reverso encontrado: '{row[coluna_programa]}'")
                break
    
    if not match.empty:
        url_video = match.iloc[0][coluna_url]
        print(f"[DEBUG] Valor encontrado na coluna URL: '{url_video}' (tipo: {type(url_video)})")
        
        if pd.notna(url_video) and str(url_video).strip() and str(url_video).strip().lower() != 'nan':
            url_final = str(url_video).strip()
            
            # Validar se é uma URL válida (deve começar com http:// ou https://)
            if url_final.lower().startswith(('http://', 'https://')):
                print(f"[OK] URL do vídeo encontrada para '{nome_curso}': {url_final}")
                return url_final
            else:
                print(f"[AVISO] Valor encontrado não é uma URL válida: '{url_final}'. Removendo seção do vídeo.")
                return None
        else:
            print(f"[AVISO] URL encontrada mas está vazia ou inválida: '{url_video}'")
    
    print(f"[AVISO] URL do vídeo não encontrada para o curso: {nome_curso}")
    print(f"[DEBUG] Valores únicos na coluna '{coluna_programa}': {df_videos[coluna_programa].dropna().unique()[:10]}")
    return None

def buscar_url_thumb(df_videos: pd.DataFrame, nome_curso: str) -> Optional[str]:
 
    if df_videos is None or df_videos.empty:
        print("[ERRO] DataFrame de vídeos está vazio ou None")
        return None
    
    # Verificar se as colunas necessárias existem
    colunas = df_videos.columns.tolist()
   
    # Procurar coluna "Programa" (pode ter variações)
    coluna_programa = None
    for col in colunas:
        col_lower = col.lower()
        if 'programa' in col_lower:
            coluna_programa = col
            print(f"[DEBUG] Coluna 'Programa' encontrada: '{col}'")
            break
    
    # Se não encontrou, tentar outras variações
    if not coluna_programa:
        for col in colunas:
            col_lower = col.lower()
            if 'curso' in col_lower or 'nome' in col_lower:
                coluna_programa = col
                print(f"[DEBUG] Coluna alternativa encontrada: '{col}'")
                break
    
    # Procurar coluna "URL VÍDEO" (pode ter variações)
    coluna_url = None
    for col in colunas:
        col_lower = col.lower()
        if 'url' in col_lower and ('thumb' in col_lower):
            coluna_url = col
            print(f"[DEBUG] Coluna 'URL THUMB' encontrada: '{col}'")
            break
    
       
    if not coluna_programa or not coluna_url:
        print(f"[ERRO] Colunas necessárias não encontradas.")
        print(f"[INFO] Colunas disponíveis: {colunas}")
        print(f"[INFO] Procurando por: 'Programa' e 'URL THUMB'")
        print(f"[INFO] Coluna Programa encontrada: {coluna_programa}")
        print(f"[INFO] Coluna URL THUMB encontrada: {coluna_url}")
        return None
    
    print(f"[DEBUG] Buscando curso: '{nome_curso}'")
    print(f"[DEBUG] Usando coluna Programa: '{coluna_programa}'")
    print(f"[DEBUG] Usando coluna URL THUMB: '{coluna_url}'")
    
    # Mostrar alguns valores da coluna Programa para debug
    valores_programa = df_videos[coluna_programa].dropna().head(5).tolist()
    print(f"[DEBUG] Primeiros valores na coluna '{coluna_programa}': {valores_programa}")
    
    # Buscar o curso (fazendo match parcial/flexível)
    nome_curso_limpo = limpar_nome_curso(nome_curso)
    print(f"[DEBUG] Nome do curso limpo: '{nome_curso_limpo}'")
    
    # Tentar match exato primeiro
    match = df_videos[df_videos[coluna_programa].astype(str).str.lower().str.strip() == nome_curso_limpo]
    
    # Se não encontrar, tentar match parcial
    if match.empty:
        print(f"[DEBUG] Match exato não encontrado, tentando match parcial...")
        match = df_videos[df_videos[coluna_programa].astype(str).str.lower().str.contains(nome_curso_limpo, na=False, regex=False)]
    
    # Se ainda não encontrar, tentar match reverso (nome do curso contém o programa)
    if match.empty:
        print(f"[DEBUG] Match parcial não encontrado, tentando match reverso...")
        for idx, row in df_videos.iterrows():
            programa_valor = str(row[coluna_programa]).lower().strip()
            if nome_curso_limpo in programa_valor or programa_valor in nome_curso_limpo:
                match = df_videos.iloc[[idx]]
                print(f"[DEBUG] Match reverso encontrado: '{row[coluna_programa]}'")
                break
    
    if not match.empty:
        url_thumb = match.iloc[0][coluna_url]
        print(f"[DEBUG] Valor encontrado na coluna URL THUMB: '{url_thumb}' (tipo: {type(url_thumb)})")
        
        if pd.notna(url_thumb) and str(url_thumb).strip() and str(url_thumb).strip().lower() != 'nan':
            url_final = str(url_thumb).strip()
            
            # Validar se é uma URL válida (deve começar com http:// ou https://)
            if url_final.lower().startswith(('http://', 'https://')):
                print(f"[OK] URL do vídeo encontrada para '{nome_curso}': {url_final}")
                return url_final
            else:
                print(f"[AVISO] Valor encontrado não é uma URL válida: '{url_final}'. Removendo seção do vídeo.")
                return None
        else:
            print(f"[AVISO] URL THUMB encontrada mas está vazia ou inválida: '{url_thumb}'")
    
    print(f"[AVISO] URL do vídeo não encontrada para o curso: {nome_curso}")
    print(f"[DEBUG] Valores únicos na coluna '{coluna_programa}': {df_videos[coluna_programa].dropna().unique()[:10]}")
    return None

def buscar_conteudo_site_curso(client, url_curso: str) -> str:
    """
    Acessa a página do curso e extrai informações específicas para gerar textos únicos.

    Args:
        client: Cliente OpenAI
        url_curso: URL da página do curso

    Returns:
        String com informações extraídas do site
    """
    if not url_curso or url_curso.strip() == '' or 'http' not in url_curso.lower():
        return "Nenhuma URL fornecida. Use informações genéricas do curso."

    try:
        import requests
        from bs4 import BeautifulSoup

        print(f"              [INFO] Acessando site do curso: {url_curso}")

        # Fazer request com timeout e sem verificação SSL
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
        }
        
        # Desabilitar avisos de SSL inseguro (apenas para limpar o output)
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        
        response = requests.get(url_curso, headers=headers, timeout=20, verify=False)
        response.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(response.text, 'html.parser')

        # Remover scripts e styles
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()

        # Extrair texto
        texto_site = soup.get_text(separator='\n', strip=True)

        # Limitar tamanho (primeiros 6000 caracteres)
        texto_site = texto_site[:6000]

        print(f"              [OK] Conteúdo do site extraído ({len(texto_site)} caracteres)")

        return f"\n\nCONTEÚDO EXTRAÍDO DO SITE DO CURSO:\n{texto_site}"

    except Exception as e:
        print(f"              [AVISO] Erro ao acessar site: {str(e)[:100]}")
        return "\nNão foi possível acessar o site. Use informações genéricas."

def remover_secao_video(html: str) -> str:
    """
    Remove a seção do vídeo do HTML quando não houver URL.
    Remove a tabela completa que contém o vídeo.
    
    Args:
        html: HTML template
    
    Returns:
        HTML sem a seção do vídeo
    """
    import re
    
    # Padrão para encontrar a tabela completa do vídeo
    # Procura pela tabela que contém bgcolor="#FFFFFF" e {URL_VIDEO}
    pattern = r'<table[^>]*width="600"[^>]*height="auto"[^>]*border="0"[^>]*cellpadding="0"[^>]*cellspacing="0"[^>]*align="center"[^>]*bgcolor="#FFFFFF"[^>]*>.*?{URL_VIDEO}.*?</table>'
    
    # Tentar remover com regex (modo DOTALL para incluir quebras de linha)
    html_sem_video = re.sub(pattern, '', html, flags=re.DOTALL | re.IGNORECASE)
    
    # Se ainda contém {URL_VIDEO}, fazer remoção manual mais simples
    if '{URL_VIDEO}' in html_sem_video:
        # Encontrar a posição de {URL_VIDEO}
        pos_url = html_sem_video.find('{URL_VIDEO}')
        
        # Procurar o início da tabela (procurar para trás)
        inicio = html_sem_video.rfind('<table', 0, pos_url)
        
        if inicio != -1:
            # Procurar o fim da tabela (procurar para frente)
            # Encontrar o próximo </table> após {URL_VIDEO}
            pos_fim = html_sem_video.find('</table>', pos_url)
            
            if pos_fim != -1:
                # Remover desde o início da tabela até o fim (incluindo </table>)
                fim = pos_fim + len('</table>')
                html_sem_video = html_sem_video[:inicio] + html_sem_video[fim:]
    
    return html_sem_video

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

    if "Olá" not in html_content and "#NOME" not in html_content and "vídeo" not in html_content.lower():
        return False, "Falta saudação ou menção ao vídeo no HTML"

    return True, "OK"

def criar_prompt_gpt(client, txt_curso, url_video: Optional[str] = None, url_thumb: Optional[str] = None, url_curso: Optional[str] = None):
    # Buscar conteúdo específico do site do curso
    info_site = ""
    if url_curso:
        info_site = buscar_conteudo_site_curso(client, url_curso)
    
    # Substituir placeholders no template
    html_template = HTML_TEMPLATE_BASE.replace('{NOVA_URL_HEADER}', NOVA_URL_HEADER)
    
    # Flag para saber se tem vídeo
    tem_video = url_video is not None and url_video.strip() != ''
    
    # Se não houver URL do vídeo, NÃO REMOVER a seção - retornar None para pular este curso
    if tem_video:
        html_template = html_template.replace('{URL_VIDEO}', url_video)
        print(f"[INFO] URL do vídeo inserida: {url_video}")
    else:
        # Curso sem vídeo - retornar None para sinalizar que deve pular
        print("[ERRO] Nenhuma URL de vídeo encontrada. Este curso será pulado (todos devem ter vídeo).")
        return None
    
    # SEMPRE usar thumb genérica (não buscar do YouTube)
    html_template = html_template.replace('{URL_THUMB}', url_thumb_generica)
    print(f"[INFO] Usando thumb genérica: {url_thumb_generica}")
    
    # Substituir URL do curso no botão INSCREVA-SE
    if url_curso and str(url_curso).strip():
        html_template = html_template.replace('{URL_CURSO}', str(url_curso).strip())
        print(f"[INFO] URL do curso inserida no botão: {url_curso}")
    else:
        # URL padrão de fallback
        html_template = html_template.replace('{URL_CURSO}', 'https://fgv.br/mestrado')
        print("[AVISO] URL do curso não encontrada. Usando URL padrão de fallback.")

    # Texto diferenciado para COM ou SEM vídeo
    if tem_video:
        texto_video_instrucao = """
Assista ao vídeo e conheça mais sobre o programa:
(Esta frase DEVE aparecer logo ANTES do vídeo, em linha separada)
"""
    else:
        texto_video_instrucao = """
(NÃO mencionar vídeo pois este curso NÃO tem vídeo - faça apenas um texto apresentativo genérico)
"""

    SYSTEM_PROMPT = f"""
        
## PERSONA ##
# Você é um especialista em modificar um html de acordo com as informações de editais de cursos stricto sensu. 
# {"Nesse caso, você deve criar um texto sobre o vídeo que será exibido no e-mail." if tem_video else "Nesse caso, você deve criar um texto apresentativo do curso (SEM MENCIONAR VÍDEO, pois este curso não tem vídeo)."}

## CONTEXTUALIZAÇÃO ##
# Você receberá um HTML de um curso, um texto com informações do curso E o conteúdo REAL extraído do site do curso.
# Você deve modificar o HTML de acordo com as informações ESPECÍFICAS deste curso.
# IMPORTANTE: Use as informações extraídas do SITE DO CURSO para criar textos ÚNICOS e ESPECÍFICOS.
# Você deve retornar o HTML modificado.

## Tarefa ##
Analisar o texto do edital E O CONTEÚDO DO SITE DO CURSO para extrair informações específicas.
CADA CURSO DEVE TER UM TEXTO ÚNICO baseado nas informações do seu site.
Você deve modificar o HTML de acordo com as informações do curso sem alterar o formato do HTML.

INSTRUÇÕES DETALHADAS:
0. NOME DO CURSO: Procure por "Nome do curso:" seguido do nome.
1. COORDENADOR: Procure por "Coordenador do curso:" seguido do nome.
2. CARGA HORÁRIA: Procure por números seguidos de "horas" (ex: "600 horas", "525 horas")
3. DURAÇÃO: Procure por números seguidos de "meses" ou "anos" (ex: "24 meses", "2 anos")
4. MODALIDADE: Procure por "presencial", "online", "híbrido", "a distância"
5. OBJETIVOS: Procure por objetivos, competências, habilidades que o curso desenvolve

## CONTEÚDO ESPECÍFICO DO SITE DO CURSO (USE PARA CRIAR TEXTO ÚNICO) ##
{info_site}

## EXEMPLO DE ENTRADA ##
{html_template}

## SAÍDA ESPERADA DO TEXTO QUE SERÁ SUBSTITUIDO NO HTML ##

formato de saida 1:
{{
TÍTULO (usar tag <strong style="color: #002D4B; font-size: 18px;">): 
"Inscrições abertas para o <nome_curso> da <escola>"
(O título deve estar em AZUL ESCURO #002D4B e com font-size: 18px, em negrito)

Olá, #NOME,

[TEXTO INTRODUTÓRIO CURTO - APENAS 2-3 LINHAS (máximo 30-50 palavras):
- Use informações ESPECÍFICAS extraídas do SITE DO CURSO acima
- Breve apresentação do curso e seu objetivo principal
- CADA CURSO DEVE TER TEXTO DIFERENTE baseado no seu conteúdo específico
- SER CONCISO E DIRETO]

{texto_video_instrucao}
}}

IMPORTANTE - FORMATAÇÃO DO TÍTULO:
O título DEVE usar este formato HTML exato:
<strong style="color: #002D4B; font-size: 18px;">Inscrições abertas para o [Nome do Curso] da [Escola]</strong>

IMPORTANTE - FRASE ANTES DO VÍDEO:
A frase "Assista ao vídeo e conheça mais sobre o programa:" DEVE aparecer OBRIGATORIAMENTE logo acima da imagem/vídeo, em uma linha separada do texto introdutório.

## REGRAS DA SAIDA ESPERADA DO HTML MODIFICADO ##

1. HTML no mesmo layout do HTML_TEMPLATE.
2. HTML no mesmo idioma do HTML_TEMPLATE.
3. HTML no mesmo estilo do HTML_TEMPLATE.
4. HTML no mesmo formato do HTML_TEMPLATE.
5. HTML no mesmo tamanho do HTML_TEMPLATE.
6. HTML no mesmo cor do HTML_TEMPLATE.
7. FONTE OBRIGATÓRIA: TODOS os elementos de texto (p, strong, a, td, etc.) DEVEM usar explicitamente "font-family: Arial, verdana, sans-serif" no atributo style. NUNCA use Times New Roman ou qualquer outra fonte.
8. HTML no mesmo tamanho da fonte do HTML_TEMPLATE.
9. HTML no mesmo estilo da fonte do HTML_TEMPLATE.
10. O corpo do exemplo de saida 1 deve ser substituido no HTML.
11. Fazer um double check para garantir que o texto está correto e completo e de acordo com o banco de dados bd_cursos.xlsx e as fontes confáveis.
12. VERIFICAÇÃO CRÍTICA DE FONTE: Antes de retornar o HTML, verifique CADA elemento de texto (todas as tags <p>, <strong>, <a>, <td> com texto, etc.) e garanta que TODAS tenham "font-family: Arial, verdana, sans-serif" no atributo style. Se algum elemento não tiver, adicione. NÃO deixe nenhum texto sem especificação explícita de fonte.
13. Adicione style="font-family: Arial, verdana, sans-serif;" no tag <body> para garantir fonte padrão em todo o documento.
14. Se o curso for MESTRADO e DOUTORADO, o botão INSCREVA-SE será gerado automaticamente pela função gerar_secao_botoes.
15. Retirar toda a parte de encontro com a coordenação e a parte de duvidas e telefones.
16. O formato do layout do HTML deve ser mantido, sem alterações. Quando houver mais de um botão ele não pode sair grudado um no outro, deve manter o espaçamento. O titulo do curso deve ser o padronizado também, sempre com a mesma formatação.

## URL DO BOTÃO INSCREVA-SE (CRÍTICO - NÃO ALTERAR) ##
URL_INSCRICAO: {url_curso if url_curso else 'https://fgv.br/mestrado'}

ATENÇÃO MÁXIMA: O botão INSCREVA-SE DEVE ter href EXATAMENTE igual a: {url_curso if url_curso else 'https://fgv.br/mestrado'}
NÃO invente, NÃO modifique, NÃO altere esta URL. Copie-a EXATAMENTE como está acima.

## SEÇÕES QUE DEVEM SER MANTIDAS EXATAMENTE COMO NO TEMPLATE (NÃO MODIFICAR) ##

CRÍTICO: As seguintes seções devem ser copiadas EXATAMENTE como estão no HTML_TEMPLATE, sem nenhuma alteração:

4. BOTÃO INSCREVA-SE:
   - O href do link DEVE ser EXATAMENTE: {url_curso if url_curso else 'https://fgv.br/mestrado'}
   - NÃO altere esta URL de forma alguma
   - Mantenha o estilo e formatação do botão

1. SEÇÃO DE CONTATO COM TÚLIO (fundo cinza bgcolor="#dbe1e4"):
   - Deve conter o texto completo: "Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail faleconosco@fgv.br ou pelo telefone 0800-334-4444"
   - Deve conter a imagem do Túlio (tulio.png) com width="150"
   - A tabela deve ter bgcolor="#dbe1e4" e manter toda a estrutura de colunas (50, 320, 30, 150, 50)

2. SEÇÃO DO FOOTER:
   - A imagem footer.png deve estar presente com width="600"
   - Manter a estrutura da tabela com td width="600" height="30" antes da imagem

3. BARRA DICOM (redes sociais):
   - Manter TODAS as 8 células da tabela com as imagens das redes sociais
   - Cada imagem deve ter seu tamanho específico: 363, 42, 26, 27, 26, 26, 27, 63
   - Manter todos os links para LinkedIn, Facebook, Instagram, Twitter, TikTok, YouTube
   - A tabela deve ter width="600" height="53"

IMPORTANTE: Não remova, não modifique, não altere a ordem das células nestas seções. Copie-as EXATAMENTE como aparecem no template.

## AGORA É A SUA VEZ ##
# Modifique o HTML de video de acordo com as informações do curso e depois coloque o texto do exemplo de saida 1.
Se o nome do curso tiver Doutorado e Mestrado juntos, crie dois botões, um "Inscreva-se Doutorado" e um "Inscreva-se Mestrado"
igual o botão inscreva-se do html_template.

LEMBRE-SE: As seções de contato (Túlio), footer e barra DICOM devem ser mantidas INTACTAS e COMPLETAS.
"""

    if client is None:
        print("[ERRO] Cliente OpenAI não configurado. Não é possível processar o HTML.")
        return None
    
    resp = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Texto do edital para análise:\n\n{txt_curso}"}
        ],
        temperature=0,
        max_tokens=16000
    )

    response_text = resp.choices[0].message.content.strip()

    # Limpar markdown se houver
    if response_text.startswith("```html"):
        response_text = response_text.replace("```html", "").replace("```", "").strip()

    print(f"[DEBUG] HTML gerado com {len(response_text)} caracteres")

    return response_text

def main():
    client = configurar_cliente_openai()
    df_cursos = ler_excel_cursos()

    # Ler Excel de vídeos (usa mesma planilha, mas para buscar URLs de vídeos)
    print()
    print("[INFO] Carregando base de vídeos...")
    df_videos = ler_excel_videos()

    # Criar pasta de saída se não existir
    os.makedirs(PASTA_SAIDA, exist_ok=True)

    print("\n[INFO] ========================================")
    print("[INFO] Iniciando processamento individual dos cursos")
    print("[INFO] ========================================\n")

    cursos_processados = 0
    cursos_com_erro = 0

    # Processar cada curso INDIVIDUALMENTE
    for idx, row in df_cursos.iterrows():
        try:
            # Extrair informações do curso usando as colunas corretas da planilha
            codigo = row.get('Código', idx)
            nome_curso = row.get('Nome do Programa', 'Sem nome')
            praca = row.get('PRAÇA', 'Sem praça')
            escola_planilha = row.get('Escola', 'FGV')
            url_curso = row.get('Link da Pagina do Curso', '')

            # Obter sigla correta da escola usando chave composta
            escola_correta = obter_sigla_escola(praca, escola_planilha)

            # Determinar tipo de curso e titulação
            tipo_curso = "Mestrado"
            titulacao = "Mestre"
            if "Doutorado" in nome_curso:
                tipo_curso = "Doutorado"
                titulacao = "Doutor"

            # Extrair área do curso
            area = nome_curso.replace("Mestrado Profissional em", "").replace("Mestrado Acadêmico em", "")
            area = area.replace("Doutorado Profissional em", "").replace("Doutorado Acadêmico em", "").strip()

            # Nome do arquivo de saída usando chave composta para garantir unicidade
            chave_composta = row.get('chave_composta', f"{nome_curso} - {praca}")
            nome_arquivo_seguro = chave_composta[:80].replace('/', '_').replace('\\', '_').replace(':', '_')
            nome_arquivo = f"{PASTA_SAIDA}/{codigo}_{nome_arquivo_seguro}.html"

            print(f"\n[PROCESSANDO] Curso {idx+1}/{len(df_cursos)}")
            print(f"              Nome: {nome_curso}")
            print(f"              Praça: {praca}")
            print(f"              Escola: {escola_correta}")
            print(f"              Tipo: {tipo_curso}")
            print(f"              Área: {area}")

            # Buscar URL do vídeo diretamente da planilha (mesmo dataframe)
            url_video_raw = row.get('URL VÍDEO (Gerências)', '')
            url_video = str(url_video_raw).strip() if pd.notna(url_video_raw) and str(url_video_raw).strip().startswith('http') else None

            if not url_video:
                print(f"[AVISO] URL do vídeo não encontrada na planilha.")
            else:
                print(f"[OK] URL do vídeo encontrada: {url_video}")

            # Preparar texto estruturado com informações do curso
            texto_curso = f"""
CURSO: {nome_curso}
TIPO: {tipo_curso} {'Profissional' if 'Profissional' in nome_curso else 'Acadêmico'}
ÁREA: {area}
PRAÇA: {praca}
ESCOLA: {escola_correta}
TITULAÇÃO: {titulacao} em {area}
URL DO CURSO: {url_curso}

DESCRIÇÃO SUGERIDA:
O {tipo_curso} {'Profissional' if 'Profissional' in nome_curso else 'Acadêmico'} em {area} da {escola_correta} é voltado para profissionais que buscam aprofundar seus conhecimentos e desenvolver competências avançadas na área, contribuindo para a inovação e solução de desafios do mercado.

INFORMAÇÕES ADICIONAIS DA PLANILHA:
{' | '.join(f'{col}: {row[col]}' for col in df_cursos.columns if pd.notna(row[col]) and col not in ['Código', 'Programa', 'PRAÇA', 'Escola', 'chave_composta'])}
"""

            # Gerar HTML usando GPT
            print("              Status: Gerando HTML com GPT-4o...")
            html_gerado = criar_prompt_gpt(client, texto_curso, url_video, None, url_curso)

            if html_gerado is None:
                cursos_com_erro += 1
                print(f"[ERRO] Não foi possível gerar HTML para o curso. Pulando...")
                continue

            # Validar HTML gerado
            is_valid, error_msg = validar_html_gerado(html_gerado, nome_curso)
            if not is_valid:
                print(f"[AVISO] Validação falhou: {error_msg}")
                print(f"[AVISO] HTML será salvo mesmo assim para revisão manual")

            # Processar HTML: gerar assunto, injetar meta e anexar rodapé
            html_gerado, _assunto = processar_html_completo(html_gerado, client, tema=nome_curso)
            print(f"[OK] Assunto gerado: {_assunto}")

            # Salvar HTML individual do curso
            with open(nome_arquivo, 'w', encoding='utf-8') as f:
                f.write(html_gerado)

            cursos_processados += 1
            print(f"[OK] Curso salvo: {nome_arquivo}")
            print(f"[OK] Tamanho: {len(html_gerado)} caracteres")

        except Exception as e:
            cursos_com_erro += 1
            print(f"[ERRO] Falha ao processar curso {nome_curso}: {e}")
            import traceback
            traceback.print_exc()
            continue

    print("\n[INFO] ========================================")
    print(f"[INFO] Processamento concluído!")
    print(f"[INFO] Cursos processados com sucesso: {cursos_processados}")
    print(f"[INFO] Cursos com erro: {cursos_com_erro}")
    print(f"[INFO] Arquivos salvos em: {PASTA_SAIDA}/")
    print("[INFO] ========================================")

if __name__ == "__main__":
    main()