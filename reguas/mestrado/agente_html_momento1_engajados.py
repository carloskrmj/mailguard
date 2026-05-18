#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - MOMENTO 1 ENGAJADOS
========================================
Gera emails HTML para MOMENTO 1 da régua de Engajados (20 dias iniciais).
Usa campos dinâmicos do Salesforce MC (%%campo%%).

Templates genéricos (4): Abertura, Reforço de Marca, Excelência, Encantamento
Templates por escola (11): Diferencial de cada escola FGV

Taxonomia: MU_M1-Todos_2026_26331_DESCRICAO-CONTEUDO_Engajados_V0_Regular
Header dinâmico: %%SIGLA%%.png
URL botão: %%HashEngajados%% + UTMs + alias

Autor: Agente de Email Marketing - Momento 1 Engajados
Data: 2026
"""

import os
import re
from typing import Dict, Optional
import openai
import requests
from bs4 import BeautifulSoup
import urllib3
from html_utils import processar_html_completo

# Desabilitar avisos de SSL para sites internos
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

PASTA_SAIDA = "HTML_MOMENTO1_ENGAJADOS"

# Header dinâmico por curso (%%SIGLA%% resolvido pelo SFMC)
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/%%SIGLA%%.png"

EMAIL_CONTATO = "faleconosco@fgv.br"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# Campos dinâmicos do Salesforce Marketing Cloud
CAMPO_NOME = "%%Nome%%"
CAMPO_NOME_CURSO = "%%Programa%% em %%Curso%%"
CAMPO_ESCOLA = "%%Escola%%"

# URL base do botão INSCREVA-SE (utm_content será completado por template)
URL_BASE_INSCRICAO = ("https://mestrado-doutorado.fgv.br/curso/%%HashEngajados%%"
                      "?utm_source=salesforce"
                      "&utm_medium=email"
                      "&utm_campaign=br_mestrado-unificado_%%SIGLA%%"
                      "&utm_content=")

# Link do WhatsApp
WHATSAPP_URL = ("https://api.whatsapp.com/send/?phone=5521999144780"
                "&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV."
                "&type=phone_number&app_absent=0")

# Escolas FGV com URLs para buscar conteúdo
ESCOLAS_FGV = [
    {"sigla": "EAESP", "nome": "FGV EAESP", "descricao": "Escola de Administração de Empresas de São Paulo", "url": "https://eaesp.fgv.br/porque-eaesp", "taxonomia": "DIFERENCIAL-EAESP"},
    {"sigla": "EESP", "nome": "FGV EESP", "descricao": "Escola de Economia de São Paulo", "url": "https://eesp.fgv.br/escola-de-economia-de-sao-paulo", "taxonomia": "DIFERENCIAL-EESP"},
    {"sigla": "DIREITO_SP", "nome": "FGV Direito SP", "descricao": "Escola de Direito de São Paulo", "url": "https://direitosp.fgv.br/escola", "taxonomia": "DIFERENCIAL-DIREITO-SP"},
    {"sigla": "RI", "nome": "FGV RI", "descricao": "Escola de Relações Internacionais", "url": "https://ri.fgv.br/relacoes-internacionais-na-fgv", "taxonomia": "DIFERENCIAL-RI"},
    {"sigla": "EPPGE", "nome": "FGV EPPGE", "descricao": "Escola de Pós-Graduação em Economia", "url": "https://eppge.fgv.br/escola", "taxonomia": "DIFERENCIAL-EPPGE"},
    {"sigla": "EBAPE", "nome": "FGV EBAPE", "descricao": "Escola Brasileira de Administração Pública e de Empresas", "url": "https://ebape.fgv.br/escola", "taxonomia": "DIFERENCIAL-EBAPE"},
    {"sigla": "EPGE", "nome": "FGV EPGE", "descricao": "Escola de Pós-Graduação em Economia", "url": "https://epge.fgv.br/pt/escola/avaliacoes-e-rankings", "taxonomia": "DIFERENCIAL-EPGE"},
    {"sigla": "DIREITO_RIO", "nome": "FGV Direito Rio", "descricao": "Escola de Direito do Rio de Janeiro", "url": "https://direitorio.fgv.br/escola", "taxonomia": "DIFERENCIAL-DIREITO-RIO"},
    {"sigla": "EMAP", "nome": "FGV EMAP", "descricao": "Escola de Matemática Aplicada", "url": "https://emap.fgv.br/escola#apresentacao", "taxonomia": "DIFERENCIAL-EMAP"},
    {"sigla": "CPDOC", "nome": "FGV CPDOC", "descricao": "Centro de Pesquisa e Documentação de História Contemporânea do Brasil", "url": "https://cpdoc.fgv.br/sobre", "taxonomia": "DIFERENCIAL-CPDOC"},
    {"sigla": "COMUNICACAO_RIO", "nome": "FGV Comunicação Rio", "descricao": "Escola de Comunicação, Mídia e Informação", "url": "https://comunicacao.fgv.br/escola", "taxonomia": "DIFERENCIAL-COMUNICACAO-RIO"},
]

# Templates genéricos do Momento 1 (sem approach e chamada)
TEMPLATES_MOMENTO1 = [
    {"id": "abertura", "nome": "Abertura / Entrada", "taxonomia": "ABERTURA"},
    {"id": "reforco_marca", "nome": "Reforço de Marca FGV", "taxonomia": "REFORCO-MARCA"},
    {"id": "excelencia", "nome": "Excelência FGV", "taxonomia": "EXCELENCIA"},
    {"id": "encantamento", "nome": "Encantamento", "taxonomia": "ENCANTAMENTO"},
]


# ============================================================================
# HTML TEMPLATE BASE
# ============================================================================

def gerar_html_template(titulo: str, conteudo: str, texto_botao: str = "INSCREVA-SE",
                        url_botao: str = None, alias: str = "Clique_%%Sigla%%") -> str:
    """Gera o template HTML base com campos dinâmicos do SFMC.
    Inclui alias no link do botão para tracking."""
    if url_botao is None:
        url_botao = URL_BASE_INSCRICAO + "geral"

    secao_botao = f'''<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_botao}" alias="{alias}" target="_blank" style="text-decoration: none; color: #FFFFFF;">{texto_botao}</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>'''

    return f'''<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV - {titulo}</title>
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
{secao_botao}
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
<a href="{WHATSAPP_URL}" target="_blank" style="border: 0;"><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png" style="display: block; border: 0;" alt="Graduação FGV" width="150" height="auto"/></a>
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


def buscar_conteudo_site_escola(url: str) -> str:
    """Busca o conteúdo do site da escola para usar como referência."""
    try:
        print(f"[INFO] Buscando conteúdo do site: {url}")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        resp = requests.get(url, headers=headers, timeout=15, verify=False)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')
        for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
            tag.decompose()
        main_content = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile(r'content|main|body', re.I))
        if main_content:
            texto = main_content.get_text(separator=' ', strip=True)
        else:
            texto = soup.body.get_text(separator=' ', strip=True) if soup.body else ""
        texto = re.sub(r'\s+', ' ', texto)
        texto = texto[:5000]
        print(f"[OK] Conteúdo extraído: {len(texto)} caracteres")
        return texto
    except Exception as e:
        print(f"[AVISO] Erro ao buscar site da escola: {e}")
        return ""


def garantir_paragrafos(texto: str) -> str:
    """
    Garante que o texto tenha 2 a 3 parágrafos curtos separados por <br><br>.
    """
    if not texto:
        return texto

    # Normalizar variações de <br>
    if '<br><br>' in texto or '<br/><br/>' in texto:
        texto = texto.replace('<br/><br/>', '<br><br>')
        texto = texto.replace('<br /><br />', '<br><br>')
        texto = texto.replace('<br><br><br>', '<br><br>')
        texto = texto.replace('<br><br><br><br>', '<br><br>')
        return texto

    if '<br>' in texto or '<br/>' in texto:
        texto = texto.replace('<br/>', '<br>')
        texto = texto.replace('<br><br>', '|||BREAK|||')
        texto = texto.replace('<br>', '<br><br>')
        texto = texto.replace('|||BREAK|||', '<br><br>')
        texto = texto.replace('<br><br><br><br>', '<br><br>')
        return texto

    # Se não tem nenhum <br>, dividir por pontos finais
    frases = texto.replace('. ', '.|').split('|')
    if len(frases) < 2:
        return texto

    # Agrupar em 2-3 parágrafos
    total_frases = len(frases)
    num_paragrafos = min(3, max(2, total_frases // 2))
    tamanho = total_frases // num_paragrafos

    paragrafos = []
    for i in range(num_paragrafos):
        inicio = i * tamanho
        fim = (i + 1) * tamanho if i < num_paragrafos - 1 else total_frases
        paragrafos.append(' '.join(frases[inicio:fim]).strip())

    paragrafos = [p for p in paragrafos if p]
    return '<br><br>'.join(paragrafos)


# ============================================================================
# PROMPTS E CONTEÚDOS
# ============================================================================

PROMPTS_MOMENTO1 = {
    "abertura": {
        "titulo": f"Bem-vindo ao {CAMPO_NOME_CURSO}",
        "prompt": f"""
Crie o conteúdo de um email de ABERTURA/ENTRADA para um programa de Mestrado/Doutorado da FGV.

CONTEXTO:
- Primeiro email que o lead engajado recebe
- O lead demonstrou interesse no curso {CAMPO_NOME_CURSO} da {CAMPO_ESCOLA}
- Objetivo: primeira conexão calorosa e apresentar a oportunidade

VARIÁVEIS DINÂMICAS (use exatamente assim):
- Nome do Curso: {CAMPO_NOME_CURSO}
- Escola: {CAMPO_ESCOLA}

ESTRUTURA (2 a 3 parágrafos curtos, MÁXIMO 3 linhas cada):
- Parágrafo 1: Reconhecer interesse no curso e criar conexão inicial
- Parágrafo 2: Destacar brevemente a excelência da FGV e o diferencial do programa
- Parágrafo 3 (opcional): Convidar para conhecer mais, tom acolhedor

REGRAS:
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques
- NÃO use travessões (–)
- Tom acolhedor e profissional
- Texto CURTO e DIRETO
"""
    },

    "reforco_marca": {
        "titulo": f"Por que escolher a FGV para seu {CAMPO_NOME_CURSO}?",
        "prompt": f"""
Crie o conteúdo de um email de REFORÇO DE MARCA FGV para Mestrado/Doutorado.

CONTEXTO:
- Reforçar a força da marca FGV
- O lead já demonstrou interesse no curso {CAMPO_NOME_CURSO}
- Fortalecer a percepção de valor

VARIÁVEIS DINÂMICAS:
- Nome do Curso: {CAMPO_NOME_CURSO}
- Escola: {CAMPO_ESCOLA}

ESTRUTURA (2 a 3 parágrafos curtos, MÁXIMO 3 linhas cada):
- Parágrafo 1: Tradição, reconhecimento e prestígio da FGV
- Parágrafo 2: Rankings, corpo docente, rede de alumni
- Parágrafo 3 (opcional): Convite para fazer parte

REGRAS:
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques
- NÃO use travessões (–)
- Tom institucional e envolvente
- Texto CURTO e DIRETO
"""
    },

    "excelencia": {
        "titulo": f"Excelência Acadêmica: {CAMPO_NOME_CURSO}",
        "prompt": f"""
Crie o conteúdo de um email de EXCELÊNCIA FGV para Mestrado/Doutorado.

CONTEXTO:
- Destacar a excelência acadêmica da FGV
- O lead considera o curso {CAMPO_NOME_CURSO}
- Mostrar padrão de qualidade

VARIÁVEIS DINÂMICAS:
- Nome do Curso: {CAMPO_NOME_CURSO}
- Escola: {CAMPO_ESCOLA}

ESTRUTURA (2 a 3 parágrafos curtos, MÁXIMO 3 linhas cada):
- Parágrafo 1: Padrão acadêmico, metodologia e rigor
- Parágrafo 2: Corpo docente renomado e impacto na carreira
- Parágrafo 3 (opcional): Convite para conhecer mais

REGRAS:
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques
- NÃO use travessões (–)
- Tom acadêmico e acessível
- Texto CURTO e DIRETO
"""
    },

    "encantamento": {
        "titulo": f"Transforme sua Trajetória com o {CAMPO_NOME_CURSO}",
        "prompt": f"""
Crie o conteúdo de um email de ENCANTAMENTO para Mestrado/Doutorado.

CONTEXTO:
- Encantar e criar conexão emocional
- O lead está engajado com o curso {CAMPO_NOME_CURSO}
- Despertar o desejo de fazer parte

VARIÁVEIS DINÂMICAS:
- Nome do Curso: {CAMPO_NOME_CURSO}
- Escola: {CAMPO_ESCOLA}

ESTRUTURA (2 a 3 parágrafos curtos, MÁXIMO 3 linhas cada):
- Parágrafo 1: Transformação de carreira e poder do conhecimento
- Parágrafo 2: Comunidade FGV, networking e oportunidades
- Parágrafo 3 (opcional): Impacto pessoal, convite inspirador

REGRAS:
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques
- NÃO use travessões (–)
- Tom ENCANTADOR e inspirador
- SEM apelo comercial direto
- Texto CURTO e DIRETO
"""
    },
}


def gerar_conteudo_template(client, template_id: str) -> Optional[str]:
    """Gera o conteúdo de um template usando a IA."""
    if template_id not in PROMPTS_MOMENTO1:
        print(f"[ERRO] Template '{template_id}' não encontrado")
        return None

    config = PROMPTS_MOMENTO1[template_id]

    system_prompt = f"""
## PERSONA ##
Você é um especialista em email marketing para instituições de ensino superior premium.

## TAREFA ##
{config['prompt']}

## FORMATO DE SAÍDA OBRIGATÓRIO ##
Retorne APENAS o conteúdo HTML do corpo do email.
OBRIGATÓRIO: O conteúdo DEVE ter de 2 a 3 parágrafos CURTOS.
OBRIGATÓRIO: Cada parágrafo DEVE ter NO MÁXIMO 3 linhas.
OBRIGATÓRIO: Cada parágrafo DEVE ser separado por <br><br>.
NÃO inclua o template HTML completo, apenas o conteúdo interno.
NÃO inicie com "Olá" pois a saudação já está no template HTML.

## VALIDAÇÕES CRÍTICAS ##
- DEVE haver de 2 a 3 parágrafos SEPARADOS por <br><br>
- Cada parágrafo tem NO MÁXIMO 3 linhas (curtas e objetivas)
- NUNCA retorne texto longo - seja CONCISO e DIRETO
- Verifique se usou os campos dinâmicos corretamente
- Verifique se não há travessões (–)
- Verifique se usou as tags de destaque corretamente
"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Gere o conteúdo do email de {config['titulo']}"}
            ],
            temperature=0.4,
            max_tokens=800
        )
        conteudo = resp.choices[0].message.content.strip()
        if '```html' in conteudo:
            conteudo = conteudo.split('```html')[1].split('```')[0].strip()
        elif '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].strip()
        conteudo = conteudo.replace(' – ', '. ')
        conteudo = conteudo.replace(' — ', '. ')
        conteudo = garantir_paragrafos(conteudo)
        return conteudo
    except Exception as e:
        print(f"[ERRO] Erro ao gerar conteúdo: {e}")
        return None


def gerar_conteudo_diferencial_escola(client, escola: Dict) -> Optional[str]:
    """Gera o conteúdo específico para uma escola FGV baseado no site da escola."""
    url_escola = escola.get('url', '')
    conteudo_site = ""
    if url_escola:
        conteudo_site = buscar_conteudo_site_escola(url_escola)

    referencia_site = ""
    if conteudo_site:
        referencia_site = f"""
## REFERÊNCIA DO SITE DA ESCOLA ##
Use as informações do site oficial como BASE para o conteúdo:
{conteudo_site}
"""

    system_prompt = f"""
## PERSONA ##
Você é um especialista em email marketing para a {escola['nome']}.

## TAREFA ##
Crie o conteúdo de um email de DIFERENCIAL DA ESCOLA para a {escola['nome']} ({escola['descricao']}).

CONTEXTO:
- Destacar os diferenciais específicos da {escola['nome']}
- O lead está interessado em um curso desta escola
- Usar somente o campo dinâmico de curso (sem campo de escola)
{referencia_site}

VARIÁVEIS DINÂMICAS (use exatamente assim):
- Nome do Curso: {CAMPO_NOME_CURSO}

ESTRUTURA (2 a 3 parágrafos curtos, MÁXIMO 3 linhas cada):
- Parágrafo 1: História, tradição e reconhecimento da {escola['nome']}
- Parágrafo 2: Diferenciais únicos, corpo docente, metodologia
- Parágrafo 3 (opcional): Conexão com o curso e convite

## FORMATO DE SAÍDA ##
Retorne APENAS o conteúdo HTML (2 a 3 parágrafos curtos).
NÃO inclua template HTML completo.
Use <br><br> entre parágrafos.
NÃO inicie com "Olá".

REGRAS CRÍTICAS:
- Cada parágrafo NO MÁXIMO 3 linhas - seja CONCISO
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques
- NÃO use travessões (–)
- BASE o conteúdo nas informações reais do site da escola
- Texto CURTO e DIRETO
"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Gere o conteúdo do email de diferencial da {escola['nome']}"}
            ],
            temperature=0.4,
            max_tokens=800
        )
        conteudo = resp.choices[0].message.content.strip()
        if '```html' in conteudo:
            conteudo = conteudo.split('```html')[1].split('```')[0].strip()
        elif '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].strip()
        conteudo = conteudo.replace(' – ', '. ')
        conteudo = conteudo.replace(' — ', '. ')
        conteudo = garantir_paragrafos(conteudo)
        return conteudo
    except Exception as e:
        print(f"[ERRO] Erro ao gerar conteúdo: {e}")
        return None


def salvar_html(nome_arquivo: str, conteudo_html: str) -> bool:
    """Salva o conteúdo HTML em um arquivo."""
    try:
        caminho_completo = os.path.join(PASTA_SAIDA, nome_arquivo)
        with open(caminho_completo, 'w', encoding='utf-8') as f:
            f.write(conteudo_html)
        print(f"[OK] Arquivo salvo: {nome_arquivo}")
        return True
    except Exception as e:
        print(f"[ERRO] Erro ao salvar arquivo {nome_arquivo}: {e}")
        return False


def main():
    """Função principal do script."""
    print("=" * 80)
    print("AGENTE EMAIL HTML - MOMENTO 1 ENGAJADOS")
    print("=" * 80)
    print()

    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída criada/verificada: {PASTA_SAIDA}")
    print()

    total_templates = len(TEMPLATES_MOMENTO1) + len(ESCOLAS_FGV)
    templates_gerados = 0
    templates_com_erro = 0

    # ========================================================================
    # GERAR TEMPLATES GENÉRICOS
    # ========================================================================
    print("=" * 80)
    print("GERANDO TEMPLATES GENÉRICOS")
    print("=" * 80)
    print()

    for template in TEMPLATES_MOMENTO1:
        template_id = template['id']
        template_nome = template['nome']
        taxonomia = template['taxonomia']

        print(f"[INFO] Gerando template: {template_nome}")

        config = PROMPTS_MOMENTO1.get(template_id, {})
        titulo = config.get('titulo', template_nome)

        conteudo = gerar_conteudo_template(client, template_id)

        if conteudo:
            # URL com utm_content específico do template
            url_botao = URL_BASE_INSCRICAO + taxonomia.lower()
            html_completo = gerar_html_template(titulo, conteudo, url_botao=url_botao)

            # Processar HTML: gerar assunto, injetar meta e anexar rodapé
            html_completo, _assunto = processar_html_completo(html_completo, client, tema=template_nome)
            print(f"[OK] Assunto: {_assunto}")

            # Nome com taxonomia: MU_M1-Todos_2026_26331_DESCRICAO_Engajados_V0_Regular
            nome_arquivo = f"MU_M1-Todos_2026_26331_{taxonomia}_Engajados_V0_Regular.html"

            if salvar_html(nome_arquivo, html_completo):
                templates_gerados += 1
            else:
                templates_com_erro += 1
        else:
            print(f"[ERRO] Não foi possível gerar conteúdo para {template_nome}")
            templates_com_erro += 1

        print()

    # ========================================================================
    # GERAR TEMPLATES DE DIFERENCIAL POR ESCOLA
    # ========================================================================
    print("=" * 80)
    print("GERANDO TEMPLATES DE DIFERENCIAL POR ESCOLA")
    print("=" * 80)
    print()

    for escola in ESCOLAS_FGV:
        escola_nome = escola['nome']
        taxonomia = escola['taxonomia']

        print(f"[INFO] Gerando template: Diferencial {escola_nome}")

        conteudo = gerar_conteudo_diferencial_escola(client, escola)

        if conteudo:
            titulo = f"Por que escolher a {escola_nome}?"
            url_botao = URL_BASE_INSCRICAO + taxonomia.lower()
            html_completo = gerar_html_template(titulo, conteudo, url_botao=url_botao)

            html_completo, _assunto = processar_html_completo(html_completo, client, tema=escola_nome)
            print(f"[OK] Assunto: {_assunto}")

            nome_arquivo = f"MU_M1-Todos_2026_26331_{taxonomia}_Engajados_V0_Regular.html"

            if salvar_html(nome_arquivo, html_completo):
                templates_gerados += 1
            else:
                templates_com_erro += 1
        else:
            print(f"[ERRO] Não foi possível gerar conteúdo para {escola_nome}")
            templates_com_erro += 1

        print()

    # Resumo final
    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de templates: {total_templates}")
    print(f"Templates gerados com sucesso: {templates_gerados}")
    print(f"Templates com erro: {templates_com_erro}")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()

    if templates_gerados > 0:
        print("[INFO] Arquivos HTML gerados:")
        for arquivo in sorted(os.listdir(PASTA_SAIDA)):
            if arquivo.endswith('.html'):
                print(f"  - {arquivo}")


if __name__ == "__main__":
    main()
