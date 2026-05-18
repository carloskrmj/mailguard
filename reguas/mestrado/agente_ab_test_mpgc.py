#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente AB Test - MPGC HUB
=========================

Este script orquestra a geração de peças HTML para teste A/B do MPGC.

Estrutura do teste:
- Grupo 1 (V1): 4 peças
- Grupo 2 (V2): 7 peças  
- Grupo 3 (V3): 13 peças

As peças se repetem entre os grupos para minimizar viés.

Taxonomia: MU_MPGC_271_26600_AB-{TEMA}_HUB_V{N}_Controle.html

Autor: Agente de Email Marketing - AB Test MPGC
Data: 2026
"""

import os
import re
import shutil
from typing import Dict, List, Optional
import openai
import requests
from bs4 import BeautifulSoup
import urllib3
import pandas as pd
from html_utils import injetar_meta_assunto, anexar_rodape

# Desabilitar avisos de SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

PASTA_SAIDA = "HTML_AB_TEST_MPGC"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"
CAMINHO_EXCEL = "Banco_de_videos_e_thumbs_Mestradao.xlsx"

# URLs base
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/MPGC.png"
EMAIL_CONTATO = "faleconosco@fgv.br"
WHATSAPP_URL = "https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0"
CAMPO_NOME = "%%Nome%%"

# Vídeo para tema Depoimento
URL_VIDEO_DEPOIMENTO = "https://www.youtube.com/shorts/qThqVhRnXyI"
URL_THUMB_GENERICA = "https://www18.fgv.br/mailing/IA_e_Inovacao/Comite_de_IA/thumb_generico.png"

# ============================================================================
# MAPEAMENTO DAS 13 PEÇAS PARA TESTE A/B
# ============================================================================

PECAS_AB_TEST = [
    # Peças 1-4: V1, V2, V3 (aparecem em todos os grupos)
    {
        "tema": "Oportunidade",
        "chave_ab": "AB-Oportunidade",
        "versoes": [1, 2, 3],
        "tipo": "oportunidade",
        "url_fonte": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade",
        "foco": "Destacar a oportunidade única de inscrição no MPGC"
    },
    {
        "tema": "Diferenciais",
        "chave_ab": "AB-Diferenciais",
        "versoes": [1, 2, 3],
        "tipo": "diferenciais",
        "url_fonte": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade",
        "foco": "Apresentar os diferenciais competitivos do MPGC"
    },
    {
        "tema": "Flexibilidade",
        "chave_ab": "AB-Flexibilidade",
        "versoes": [1, 2, 3],
        "tipo": "flexibilidade",
        "url_fonte": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade",
        "foco": "Destacar a flexibilidade do programa para profissionais"
    },
    {
        "tema": "Grade",
        "chave_ab": "AB-Grade",
        "versoes": [1, 2, 3],
        "tipo": "grade",
        "url_fonte": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade",
        "foco": "Apresentar a grade curricular de excelência do MPGC"
    },
    
    # Peças 5-7: V2, V3 (aparecem nos grupos 2 e 3)
    {
        "tema": "Encantamento",
        "chave_ab": "AB-Encantamento",
        "versoes": [2, 3],
        "tipo": "encantamento",
        "url_fonte": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade",
        "foco": "Encantar o lead com a transformação de carreira que o MPGC proporciona"
    },
    {
        "tema": "Condicoes",
        "chave_ab": "AB-EAESP",
        "versoes": [2, 3],
        "tipo": "condicoes",
        "url_fonte": "https://eaesp.fgv.br/porque-eaesp",
        "foco": "Mostrar por que a FGV EAESP é referência em gestão e formação executiva"
    },
    {
        "tema": "Conhecimento",
        "chave_ab": "AB-Conhecimento",
        "versoes": [2, 3],
        "tipo": "conhecimento",
        "url_fonte": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade",
        "foco": "Destacar as áreas de conhecimento abordadas no MPGC"
    },
    
    # Peças 8-13: apenas V3 (aparecem só no grupo 3)
    {
        "tema": "Linhas",
        "chave_ab": "AB-Linhas",
        "versoes": [3],
        "tipo": "mpgc_linhas_pesquisa",
        "url_fonte": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade",
        "foco": "Destacar as 8 linhas de atuação e suas áreas de pesquisa"
    },
    {
        "tema": "GNAM",
        "chave_ab": "AB-GNAM",
        "versoes": [3],
        "tipo": "mpgc_imersao_gnam",
        "url_fonte": "https://eaesp.fgv.br/fgv-eaesp-gnam",
        "foco": "Destacar a oportunidade de imersão internacional GNAM"
    },
    {
        "tema": "CAPES",
        "chave_ab": "AB-CAPES",
        "versoes": [3],
        "tipo": "mpgc_nota_capes",
        "url_fonte": "https://eaesp.fgv.br/cursos/mestrado-profissional-gestao-para-competitividade-mpgc",
        "foco": "Destacar a nota 5 (máxima) na avaliação CAPES"
    },
    {
        "tema": "Depoimento",
        "chave_ab": "AB-Depoimento",
        "versoes": [3],
        "tipo": "mpgc_depoimento_aluno",
        "url_fonte": "https://eaesp.fgv.br/cursos/mestrado-profissional-gestao-para-competitividade-mpgc",
        "foco": "Apresentar depoimentos de alunos e egressos"
    },
    {
        "tema": "Trabalho",
        "chave_ab": "AB-Trabalho",
        "versoes": [3],
        "tipo": "mpgc_trabalho_aplicado",
        "url_fonte": "https://eaesp.fgv.br/cursos/mestrado-profissional-gestao-para-competitividade-mpgc",
        "foco": "Destacar o Trabalho Aplicado como diferencial prático"
    },
    {
        "tema": "Protagonismo",
        "chave_ab": "AB-Protagonismo",
        "versoes": [3],
        "tipo": "mpgc_protagonismo_aluno",
        "url_fonte": "https://eaesp.fgv.br/cursos/mestrado-profissional-gestao-para-competitividade-mpgc",
        "foco": "Destacar o protagonismo do aluno no processo de aprendizagem"
    },
]

# Assuntos e pré-cabeçalhos predefinidos para cada tema (uso único)
ASSUNTOS_PREHEADERS = {
    "Oportunidade": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Onde esse passo pode te levar",
        "preheader": "Novas possibilidades acadêmicas e profissionais.",
    },
    "Diferenciais": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Por que este programa é diferente",
        "preheader": "Veja os diferenciais que impactam carreira e pesquisa aplicada.",
    },
    "Flexibilidade": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Cabe na sua rotina?",
        "preheader": "Formato criado para profissionais em atividade.",
    },
    "Grade": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - O que você vai estudar",
        "preheader": "Estrutura curricular pensada para aplicação prática.",
    },
    "Encantamento": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Imagine sua evolução em 2 anos",
        "preheader": "Transformação profissional com excelência acadêmica.",
    },
    "Condicoes": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Por que a FGV EAESP?",
        "preheader": "Descubra o que torna a FGV EAESP referência em gestão.",
    },
    "Conhecimento": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Conhecimento que gera impacto",
        "preheader": "Pesquisa aplicada conectada ao mercado.",
    },
    "Linhas": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Escolha sua linha de pesquisa",
        "preheader": "Conheça os caminhos acadêmicos disponíveis.",
    },
    "GNAM": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Conexão internacional",
        "preheader": "Networking global e oportunidades acadêmicas.",
    },
    "CAPES": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Excelência reconhecida",
        "preheader": "Entenda a avaliação CAPES e o que ela significa.",
    },
    "Depoimento": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - O que dizem nossos alunos",
        "preheader": "Experiências reais de quem viveu o programa.",
    },
    "Trabalho": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Aplicação direta na carreira",
        "preheader": "Como o programa potencializa sua atuação profissional.",
    },
    "Protagonismo": {
        "assunto": "FGV | Mestrado em Gestão para a Competitividade - Torne-se referência",
        "preheader": "Desenvolva liderança e pensamento estratégico.",
    },
}

# Linhas de atuação para o quadro MPGC
MPGC_LINHAS_ATUACAO = [
    {"nome": "Gestão da Saúde", "url": "https://mestrado-doutorado.fgv.br/gestao-da-saude", "sigla": "MPGES", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/saude.png"},
    {"nome": "Gestão de Supply Chain", "url": "https://mestrado-doutorado.fgv.br/gestao-de-supply-chain", "sigla": "MPSC", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/supply.png"},
    {"nome": "Gestão de Pessoas", "url": "https://mestrado-doutorado.fgv.br/gestao-de-pessoas", "sigla": "MPGPE", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/pessoas.png"},
    {"nome": "Gestão de Marketing, Crescimento e Experiência do Consumidor", "url": "https://mestrado-doutorado.fgv.br/gestao-de-marketing", "sigla": "MPGMK", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/mkt.png"},
    {"nome": "Tecnologia da Informação", "url": "https://mestrado-doutorado.fgv.br/tecnologia-da-informacao", "sigla": "MPTI", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/ti.png"},
    {"nome": "Finanças e Controladoria", "url": "https://mestrado-doutorado.fgv.br/financas-e-controladoria", "sigla": "MPFC", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/financas.png"},
    {"nome": "Sustentabilidade", "url": "https://mestrado-doutorado.fgv.br/sustentabilidade", "sigla": "MPS", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/sustentabilidade.png"},
    {"nome": "Inovação Corporativa", "url": "https://mestrado-doutorado.fgv.br/inovacao-corporativa", "sigla": "MPGIC", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_dif/images/inovacao.png"},
]


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def configurar_cliente_openai() -> Optional[openai.OpenAI]:
    """Configura o cliente OpenAI."""
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[AVISO] Arquivo de chave OpenAI não encontrado: {CAMINHO_CHAVE_OPENAI}")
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
        return None


def buscar_conteudo_site(url: str) -> str:
    """Busca o conteúdo do site para usar como referência."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, verify=False, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            element.decompose()
        
        texto = soup.get_text(separator=' ', strip=True)
        texto = re.sub(r'\s+', ' ', texto)
        
        return texto[:5000]
    except Exception as e:
        return ""


def garantir_paragrafos(texto: str) -> str:
    """Garante divisão em 2 parágrafos proporcionais com <br><br>."""
    if not texto:
        return texto
    
    texto = re.sub(r'</?p[^>]*>', '', texto)
    texto = texto.replace('<br/>', '<br>').replace('<br />', '<br>').replace('\n', ' ')
    
    if '<br><br>' in texto:
        texto = re.sub(r'(<br>){3,}', '<br><br>', texto)
        partes = [p.strip() for p in texto.split('<br><br>') if p.strip()]
        
        if len(partes) == 2:
            return '<br><br>'.join(partes)
        
        if len(partes) > 2:
            metade = len(partes) // 2
            p1 = ' '.join(partes[:metade]).strip()
            p2 = ' '.join(partes[metade:]).strip()
            return f"{p1}<br><br>{p2}"
        
        texto = ' '.join(partes)
    
    texto = texto.replace('<br>', ' ')
    texto = re.sub(r'\s+', ' ', texto).strip()
    
    frases = []
    for parte in texto.split('. '):
        parte = parte.strip()
        if parte:
            if not parte.endswith('.'):
                parte += '.'
            frases.append(parte)
    
    if len(frases) < 2:
        total_chars = len(texto)
        metade = total_chars // 2
        p1 = texto[:metade].strip()
        p2 = texto[metade:].strip()
        return f"{p1}<br><br>{p2}"
    
    metade = len(frases) // 2
    p1 = ' '.join(frases[:metade]).strip()
    p2 = ' '.join(frases[metade:]).strip()
    
    if p1 and p2:
        return f"{p1}<br><br>{p2}"
    
    return texto


def construir_url_com_utm(url_base: str, tema: str, versao: int) -> str:
    """
    Constrói URL com parâmetros UTM fixos para o teste A/B.
    
    Formato: {url}?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content={TEMA}_V{N}
    """
    utm_content = f"{tema}_V{versao}"
    utm_params = f"utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content={utm_content}"
    
    if '?' in url_base:
        return f"{url_base}&{utm_params}"
    else:
        return f"{url_base}?{utm_params}"


def gerar_quadro_mpgc_linhas(tema: str, versao: int) -> str:
    """
    Gera o HTML do quadro com as 8 linhas de atuação do MPGC.
    
    Args:
        tema: Nome do tema para usar no utm_content
        versao: Número da versão (1, 2 ou 3)
    """
    linhas_html = ""
    for linha in MPGC_LINHAS_ATUACAO:
        url_com_utm = construir_url_com_utm(linha['url'], tema, versao)
        
        linhas_html += f"""
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="{linha['icone']}" width="30" height="30" alt="{linha['nome']}" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      {linha['nome']}
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="{url_com_utm}" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>"""
    
    # URL principal do MPGC com UTM do teste A/B
    url_mpgc_principal = "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade"
    url_mpgc_com_utm = construir_url_com_utm(url_mpgc_principal, tema, versao)
    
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
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_mpgc_com_utm}" target="_blank" style="text-decoration: none; color: #FFFFFF;">INSCREVA-SE</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>"""


def gerar_secao_video(url_video: str, url_thumb: str) -> str:
    """Gera a seção HTML de vídeo com thumbnail clicável."""
    if not url_video:
        return ""
    
    return f'''<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="20"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="auto" align="center">
      <a href="{url_video}" target="_blank" style="border: 0;">
        <img src="{url_thumb}" width="500" height="auto" alt="Assista ao vídeo" style="display: block; border: 0;"/>
      </a>
    </td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="20"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>'''


def gerar_html_template(titulo: str, conteudo: str, tema: str, versao: int, secao_video: str = "") -> str:
    """Gera o template HTML base para emails do teste A/B."""
    
    secao_botoes = gerar_quadro_mpgc_linhas(tema, versao)
    
    return f'''<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV MPGC - {titulo}</title>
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
{secao_video}
{secao_botoes}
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
<a href="{WHATSAPP_URL}" target="_blank" style="border: 0;"><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png" style="display: block; border: 0;" alt="WhatsApp FGV" width="150" height="auto"/></a>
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
# GERAÇÃO DE CONTEÚDO POR TEMA
# ============================================================================

def gerar_conteudo_tema(client, peca: Dict) -> str:
    """Gera conteúdo específico para cada tema usando GPT."""
    
    tema = peca['tema']
    foco = peca['foco']
    url_fonte = peca['url_fonte']
    
    conteudo_site = buscar_conteudo_site(url_fonte)
    
    # Prompts específicos por tipo de tema
    prompts_por_tipo = {
        "oportunidade": """
Crie um email apresentando a oportunidade de se inscrever no MPGC da FGV.

CONTEXTO:
- Processo seletivo aberto para o MPGC
- 8 linhas de atuação disponíveis
- Mestrado profissional com nota máxima na CAPES

ESTRUTURA (2 parágrafos curtos):
1. Apresentar a oportunidade de inscrição no MPGC
2. Destacar os benefícios e convidar a conhecer as linhas de atuação
""",
        "diferenciais": """
Crie um email apresentando os diferenciais do MPGC da FGV.

CONTEXTO:
- Corpo docente de excelência
- Metodologia aplicada e prática
- Networking com executivos de alto nível
- Reconhecimento internacional

ESTRUTURA (2 parágrafos curtos):
1. Apresentar os principais diferenciais do programa
2. Destacar o impacto na carreira e convidar a conhecer
""",
        "flexibilidade": """
Crie um email destacando a flexibilidade do MPGC da FGV.

CONTEXTO:
- Aulas compatíveis com agenda executiva
- Formato que permite conciliar trabalho e estudo
- 8 linhas de atuação para escolher

ESTRUTURA (2 parágrafos curtos):
1. Destacar como o programa se adapta à rotina do profissional
2. Mostrar as opções de especialização disponíveis
""",
        "grade": """
Crie um email apresentando a grade curricular do MPGC da FGV.

CONTEXTO:
- Currículo desenvolvido por especialistas
- Disciplinas focadas em gestão para competitividade
- Abordagem prática e aplicável

ESTRUTURA (2 parágrafos curtos):
1. Destacar a estrutura curricular de excelência
2. Mostrar como o conteúdo prepara para desafios reais
""",
        "encantamento": """
Crie um email de encantamento sobre o MPGC da FGV.

CONTEXTO:
- Transformação de carreira de alunos
- Experiência única de aprendizado
- Perfil diferenciado no mercado

ESTRUTURA (2 parágrafos curtos):
1. Despertar o desejo de transformação profissional
2. Mostrar como o MPGC pode ser a ponte para novos horizontes
""",
        "condicoes": """
Crie um email explicando por que a FGV EAESP é a escolha certa para o mestrado profissional.

CONTEXTO:
- FGV EAESP é uma das escolas de negócios mais reconhecidas da América Latina
- Tradição e excelência acadêmica desde 1954
- Corpo docente de referência internacional
- Conexão com o mercado e formação de líderes

ESTRUTURA (2 parágrafos curtos):
1. Destacar a reputação e tradição da FGV EAESP como instituição de excelência
2. Mostrar como estudar na FGV EAESP agrega valor à carreira e ao currículo
""",
        "conhecimento": """
Crie um email sobre as áreas de conhecimento do MPGC da FGV.

CONTEXTO:
- 8 linhas de atuação especializadas
- Gestão, tecnologia, saúde, marketing, finanças, etc.
- Escolha alinhada aos objetivos de carreira

ESTRUTURA (2 parágrafos curtos):
1. Apresentar a diversidade de áreas de conhecimento
2. Convidar a explorar as especializações disponíveis
""",
        "mpgc_linhas_pesquisa": """
Crie um email sobre as linhas de pesquisa do MPGC da FGV.

CONTEXTO:
- 8 linhas de atuação: Saúde, Supply Chain, Pessoas, Marketing, TI, Finanças, Sustentabilidade, Inovação
- Cada linha oferece especialização profunda
- Possibilidade de desenvolver expertise específica

ESTRUTURA (2 parágrafos curtos):
1. Apresentar as 8 linhas de atuação
2. Destacar como escolher a linha ideal para cada perfil
""",
        "mpgc_imersao_gnam": """
Crie um email sobre a imersão GNAM para alunos do MPGC.

CONTEXTO:
- GNAM é uma rede global de escolas de negócios de elite
- FGV EAESP faz parte dessa rede
- Alunos podem participar de imersões internacionais

ESTRUTURA (2 parágrafos curtos):
1. Apresentar o GNAM e a participação da FGV
2. Destacar a experiência internacional como diferencial
""",
        "mpgc_nota_capes": """
Crie um email sobre a nota máxima CAPES do MPGC.

CONTEXTO:
- Nota 5 na CAPES (máxima para mestrado profissional)
- Selo de excelência acadêmica
- Reconhecimento nacional do programa

ESTRUTURA (2 parágrafos curtos):
1. Destacar a conquista da nota máxima
2. Explicar o que isso representa em qualidade
""",
        "mpgc_depoimento_aluno": """
Crie um email focando em depoimentos de alunos do MPGC.

CONTEXTO:
- Histórias de transformação de carreira
- Networking valioso
- Aplicação prática do conhecimento
- O email terá um vídeo de depoimento logo após o texto

ESTRUTURA (2 parágrafos curtos):
1. Mencionar transformações de carreira de egressos e o impacto do MPGC
2. OBRIGATÓRIO: Finalizar com uma chamada para o vídeo usando EXATAMENTE este formato: "Assista ao vídeo a seguir com o depoimento de um de nossos alunos sobre o MPGC."

IMPORTANTE: 
- NÃO cite nomes de pessoas
- Use "vídeo a seguir" para indicar que o vídeo vem logo depois do texto
- Mencione que é sobre o MPGC ou Mestrado Profissional em Gestão para a Competitividade
""",
        "mpgc_trabalho_aplicado": """
Crie um email sobre o Trabalho Aplicado do MPGC.

CONTEXTO:
- Projeto final focado em problema real da organização do aluno
- Diferente de dissertação tradicional
- Gera valor imediato para a empresa

ESTRUTURA (2 parágrafos curtos):
1. Apresentar o Trabalho Aplicado como diferencial
2. Destacar o impacto real que o aluno pode gerar
""",
        "mpgc_protagonismo_aluno": """
Crie um email sobre o protagonismo do aluno no MPGC.

CONTEXTO:
- Metodologias ativas de aprendizagem
- Aluno como protagonista do desenvolvimento
- Discussões de casos, projetos em grupo

ESTRUTURA (2 parágrafos curtos):
1. Destacar a abordagem de protagonismo
2. Mostrar como o aluno se desenvolve ativamente
""",
    }
    
    prompt_especifico = prompts_por_tipo.get(peca['tipo'], prompts_por_tipo.get('oportunidade'))
    
    system_prompt = f"""
Você é especialista em email marketing educacional para a FGV EAESP, focado no MPGC.

REGRAS CRÍTICAS:
1. Escreva exatamente 2 parágrafos curtos, separados por <br><br>
2. Cada parágrafo deve ter 2-3 linhas (SEJA CONCISO)
3. Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar termos importantes
4. NÃO use bullets, listas ou emojis
5. NÃO inicie com "Olá" (já está no template)
6. Tom profissional, institucional e inspirador
7. Sempre mencione "MPGC" ou "Mestrado Profissional em Gestão para a Competitividade"

FOCO DESTE EMAIL: {foco}

{prompt_especifico}

FORMATO DE SAÍDA:
Retorne APENAS os 2 parágrafos separados por <br><br>, sem saudação, sem assinatura.
"""
    
    user_message = f"Gere o conteúdo do email sobre '{tema}' para o MPGC da FGV EAESP."
    if conteudo_site:
        user_message += f"\n\nConteúdo de referência do site:\n{conteudo_site[:2000]}"
    
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.4,
            max_tokens=1000
        )
        
        conteudo = resp.choices[0].message.content.strip()
        
        # Limpar marcadores de código
        if '```html' in conteudo:
            conteudo = conteudo.split('```html')[1].split('```')[0].strip()
        elif '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].strip()
        
        # Remover travessões
        conteudo = conteudo.replace(' – ', '. ').replace(' — ', '. ')
        
        # Garantir formatação correta
        conteudo = garantir_paragrafos(conteudo)
        
        return conteudo
        
    except Exception as e:
        print(f"    [ERRO] Erro ao gerar conteúdo: {e}")
        return f"""O <font style="color:#002D4B;"><strong>Mestrado Profissional em Gestão para a Competitividade (MPGC)</strong></font> da FGV EAESP é reconhecido como um dos programas mais completos para profissionais que buscam excelência em gestão, com nota máxima na CAPES.<br><br>
Com 8 linhas de atuação especializadas, o MPGC oferece a flexibilidade de escolher a área que mais se alinha aos seus objetivos de carreira. Convidamos você a conhecer mais sobre o programa."""


def gerar_titulo_tema(peca: Dict) -> str:
    """Gera o título do email baseado no tema."""
    titulos = {
        "Oportunidade": "MPGC: Inscrições Abertas",
        "Diferenciais": "MPGC: Diferenciais que Transformam",
        "Flexibilidade": "MPGC: Flexibilidade para sua Carreira",
        "Grade": "MPGC: Grade Curricular de Excelência",
        "Encantamento": "MPGC: Transforme sua Trajetória",
        "Condicoes": "MPGC: Por que a FGV EAESP?",
        "Conhecimento": "MPGC: Áreas de Conhecimento",
        "Linhas": "MPGC: Conheça as 8 Linhas de Atuação",
        "GNAM": "MPGC: Experiência Internacional GNAM",
        "CAPES": "MPGC: Nota Máxima na Avaliação CAPES",
        "Depoimento": "MPGC: Histórias de Transformação",
        "Trabalho": "MPGC: Seu Projeto, Seu Impacto Real",
        "Protagonismo": "MPGC: Você no Centro da Aprendizagem",
    }
    return titulos.get(peca['tema'], f"MPGC: {peca['tema']}")


def gerar_nome_arquivo(peca: Dict, versao: int) -> str:
    """Gera o nome do arquivo seguindo a taxonomia padrão."""
    # MU_MPGC_271_26600_AB-{TEMA}_HUB_V{N}_Controle.html
    return f"MU_MPGC_271_26600_{peca['chave_ab']}_HUB_V{versao}_Controle.html"


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Função principal."""
    print("=" * 80)
    print("AGENTE AB TEST - MPGC HUB")
    print("=" * 80)
    print()
    
    # Configurar cliente OpenAI
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return
    
    # Criar pasta de saída
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída: {PASTA_SAIDA}")
    print()
    
    # Contadores
    sucesso = 0
    erros = 0
    arquivos_gerados = []
    
    # Contadores por versão
    contagem_versao = {1: 0, 2: 0, 3: 0}
    
    # Processar cada peça
    for peca in PECAS_AB_TEST:
        print(f"[INFO] Processando tema: {peca['tema']}")
        print(f"       Chave AB: {peca['chave_ab']}")
        print(f"       Versões: {peca['versoes']}")
        
        # Gerar conteúdo UMA vez (o mesmo para todas as versões)
        try:
            titulo = gerar_titulo_tema(peca)
            conteudo = gerar_conteudo_tema(client, peca)
            print(f"       Título: {titulo}")
            
            # Gerar para cada versão configurada
            for versao in peca['versoes']:
                nome_arquivo = gerar_nome_arquivo(peca, versao)
                
                # Gerar seção de vídeo para tema Depoimento
                secao_video = ""
                if peca['tema'] == "Depoimento":
                    secao_video = gerar_secao_video(URL_VIDEO_DEPOIMENTO, URL_THUMB_GENERICA)
                
                # Gerar HTML com UTMs específicos da versão
                html = gerar_html_template(titulo, conteudo, peca['tema'], versao, secao_video)

                # Usar assunto e preheader predefinidos para o tema
                dados_tema = ASSUNTOS_PREHEADERS.get(peca['tema'], {})
                _assunto = dados_tema.get('assunto', f"FGV | Mestrado em Gestão para a Competitividade - {peca['tema']}")
                _preheader = dados_tema.get('preheader', '')

                # Injetar preheader como texto oculto logo após <body>
                if _preheader:
                    preheader_html = (
                        '<div style="display:none;font-size:1px;color:#ffffff;'
                        'line-height:1px;max-height:0px;max-width:0px;opacity:0;'
                        f'overflow:hidden;">{_preheader}</div>'
                    )
                    html = re.sub(
                        r'(<body[^>]*>)',
                        r'\1\n' + preheader_html,
                        html,
                        count=1,
                        flags=re.IGNORECASE
                    )

                # Injetar meta tag com assunto e anexar rodapé de rastreamento
                html = injetar_meta_assunto(html, _assunto)
                html = anexar_rodape(html)
                print(f"       Assunto V{versao}: {_assunto}")
                print(f"       Preheader V{versao}: {_preheader}")

                # Salvar arquivo
                caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
                
                with open(caminho, 'w', encoding='utf-8') as f:
                    f.write(html)
                
                print(f"       [OK] V{versao}: {nome_arquivo}")
                arquivos_gerados.append(nome_arquivo)
                contagem_versao[versao] += 1
                sucesso += 1
            
        except Exception as e:
            print(f"       [ERRO] {e}")
            erros += 1
        
        print()
    
    # Resumo final
    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de peças: {len(PECAS_AB_TEST)}")
    print(f"Arquivos gerados com sucesso: {sucesso}")
    print(f"Erros: {erros}")
    print()
    print("DISTRIBUIÇÃO POR VERSÃO:")
    print(f"  V1 (Grupo 1): {contagem_versao[1]} arquivos")
    print(f"  V2 (Grupo 2): {contagem_versao[2]} arquivos")
    print(f"  V3 (Grupo 3): {contagem_versao[3]} arquivos")
    print()
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()
    
    if arquivos_gerados:
        print("[INFO] Arquivos HTML gerados:")
        for arquivo in sorted(arquivos_gerados):
            print(f"  - {arquivo}")


if __name__ == "__main__":
    main()
