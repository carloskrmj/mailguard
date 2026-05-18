#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - MOMENTO 3 ENGAJADOS
========================================
Gera emails HTML de URGÊNCIA para MOMENTO 3 - Engajados (20 dias finais).
Usa campos dinâmicos do Salesforce MC (%%campo%%).

Templates genéricos (6): Últimas Semanas, Seu Futuro, Sua Chance, Última Semana, Últimos Dias, Último Dia
Templates por escola (11): Escola de cada unidade FGV

Taxonomia: MU_M3-Todos_2026_26331_DESCRICAO-CONTEUDO_Engajados_V0_Regular
Header dinâmico: %%SIGLA%%.png
URL botão: %%HashEngajados%% + UTMs + alias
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
PASTA_SAIDA = "HTML_MOMENTO3_ENGAJADOS"

# Header dinâmico por curso (%%SIGLA%% resolvido pelo SFMC)
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/%%SIGLA%%.png"

EMAIL_CONTATO = "faleconosco@fgv.br"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# Campos SFMC
CAMPO_NOME = "%%Nome%%"
CAMPO_NOME_CURSO = "%%Programa%% em %%Curso%%"
CAMPO_ESCOLA = "%%Escola%%"
CAMPO_DATA_LIMITE = "%%DataFinalEmail%%"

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
    {"sigla": "EAESP", "nome": "FGV EAESP", "url": "https://eaesp.fgv.br/porque-eaesp", "taxonomia": "ESCOLA-EAESP"},
    {"sigla": "EESP", "nome": "FGV EESP", "url": "https://eesp.fgv.br/escola-de-economia-de-sao-paulo", "taxonomia": "ESCOLA-EESP"},
    {"sigla": "DIREITO_SP", "nome": "FGV Direito SP", "url": "https://direitosp.fgv.br/escola", "taxonomia": "ESCOLA-DIREITO-SP"},
    {"sigla": "RI", "nome": "FGV RI", "url": "https://ri.fgv.br/relacoes-internacionais-na-fgv", "taxonomia": "ESCOLA-RI"},
    {"sigla": "EPPGE", "nome": "FGV EPPGE", "url": "https://eppge.fgv.br/escola", "taxonomia": "ESCOLA-EPPGE"},
    {"sigla": "EBAPE", "nome": "FGV EBAPE", "url": "https://ebape.fgv.br/escola", "taxonomia": "ESCOLA-EBAPE"},
    {"sigla": "EPGE", "nome": "FGV EPGE", "url": "https://epge.fgv.br/pt/escola/avaliacoes-e-rankings", "taxonomia": "ESCOLA-EPGE"},
    {"sigla": "EMAP", "nome": "FGV EMAP", "url": "https://emap.fgv.br/escola#apresentacao", "taxonomia": "ESCOLA-EMAP"},
    {"sigla": "DIREITO_RIO", "nome": "FGV Direito Rio", "url": "https://direitorio.fgv.br/escola", "taxonomia": "ESCOLA-DIREITO-RIO"},
    {"sigla": "COMUNICACAO_RIO", "nome": "FGV Comunicação Rio", "url": "https://comunicacao.fgv.br/escola", "taxonomia": "ESCOLA-COMUNICACAO-RIO"},
    {"sigla": "CPDOC", "nome": "FGV CPDOC", "url": "https://cpdoc.fgv.br/sobre", "taxonomia": "ESCOLA-CPDOC"},
]

# Templates do Momento 3 - Urgência crescente (sem approach e chamada)
TEMPLATES_M3 = [
    {"id": "ultimas_semanas", "nome": "Últimas Semanas", "urgencia": "baixa", "taxonomia": "ULTIMAS-SEMANAS"},
    {"id": "seu_futuro", "nome": "Seu Futuro na FGV", "urgencia": "baixa", "taxonomia": "SEU-FUTURO"},
    {"id": "sua_chance", "nome": "Sua Chance", "urgencia": "media", "taxonomia": "SUA-CHANCE"},
    {"id": "ultima_semana", "nome": "Última Semana", "urgencia": "media", "taxonomia": "ULTIMA-SEMANA"},
    {"id": "ultimos_dias", "nome": "Últimos Dias", "urgencia": "alta", "taxonomia": "ULTIMOS-DIAS"},
    {"id": "ultimo_dia", "nome": "Último Dia", "urgencia": "maxima", "taxonomia": "ULTIMO-DIA"},
]


# ============================================================================
# HTML TEMPLATE
# ============================================================================
def gerar_html_template(titulo: str, conteudo: str, urgencia: str = "media",
                        texto_botao: str = "INSCREVA-SE", url_botao: str = None,
                        alias: str = "Clique_%%Sigla%%") -> str:
    """Gera o template HTML base - cor azul padrão (#002D4D).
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
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            return None
        with open(CAMINHO_CHAVE_OPENAI, 'r') as f:
            api_key = f.read().strip()
        client = openai.OpenAI(api_key=api_key)
        client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": "Teste"}], max_tokens=10)
        print("[OK] Cliente OpenAI configurado!")
        return client
    except Exception as e:
        print(f"[ERRO] OpenAI: {e}")
        return None


def buscar_conteudo_site_escola(url: str) -> str:
    """Busca o conteúdo do site da escola para usar como referência."""
    try:
        print(f"[INFO] Buscando conteúdo: {url}")
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        resp = requests.get(url, headers=headers, timeout=15, verify=False)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')
        for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
            tag.decompose()
        main_content = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile(r'content|main|body', re.I))
        texto = main_content.get_text(separator=' ', strip=True) if main_content else (soup.body.get_text(separator=' ', strip=True) if soup.body else "")
        texto = re.sub(r'\s+', ' ', texto)[:4000]
        print(f"[OK] Conteúdo extraído: {len(texto)} caracteres")
        return texto
    except Exception as e:
        print(f"[AVISO] Erro ao buscar site: {e}")
        return ""


def garantir_paragrafos(texto: str) -> str:
    """
    Garante 2 a 3 parágrafos separados por <br><br>.
    Limpa tags HTML inválidas e mantém apenas as permitidas.
    """
    if not texto:
        return texto

    # Preservar tags permitidas temporariamente
    texto = texto.replace('<strong>', '[[STRONG]]').replace('</strong>', '[[/STRONG]]')
    texto = texto.replace('<b>', '[[STRONG]]').replace('</b>', '[[/STRONG]]')
    texto = texto.replace('<u>', '[[U]]').replace('</u>', '[[/U]]')

    # Preservar tags de destaque FGV
    texto = re.sub(r'<font[^>]*style="color:#002D4B;"[^>]*>', '[[FONTFGV]]', texto, flags=re.IGNORECASE)
    texto = texto.replace('</font>', '[[/FONTFGV]]')

    # Normalizar quebras de linha
    texto = texto.replace('<br/>', '\n').replace('<br />', '\n').replace('<br>', '\n')
    texto = texto.replace('<p>', '\n').replace('</p>', '\n')

    # Remover TODAS as outras tags HTML
    texto = re.sub(r'<[^>]+>', '', texto)

    # Restaurar tags permitidas
    texto = texto.replace('[[STRONG]]', '<font style="color:#002D4B;"><strong>')
    texto = texto.replace('[[/STRONG]]', '</strong></font>')
    texto = texto.replace('[[U]]', '<u>').replace('[[/U]]', '</u>')
    texto = texto.replace('[[FONTFGV]]', '<font style="color:#002D4B;"><strong>')
    texto = texto.replace('[[/FONTFGV]]', '</strong></font>')

    # Limpar espaços múltiplos e quebras de linha
    texto = re.sub(r'\n\s*\n\s*\n+', '\n\n', texto)
    texto = re.sub(r' +', ' ', texto)

    # Separar em blocos
    blocos = [b.strip() for b in texto.split('\n\n') if b.strip()]
    if len(blocos) < 2:
        blocos = [b.strip() for b in texto.split('\n') if b.strip()]

    # Se ainda não tiver o mínimo, dividir por pontos finais
    if len(blocos) < 2:
        texto_limpo = ' '.join(blocos)
        frases = texto_limpo.replace('. ', '.|').split('|')
        frases = [f.strip() for f in frases if f.strip()]
        if len(frases) >= 2:
            tamanho = max(1, len(frases) // 3)
            blocos = [
                ' '.join(frases[:tamanho]),
                ' '.join(frases[tamanho:tamanho*2]),
                ' '.join(frases[tamanho*2:])
            ]
            blocos = [b.strip() for b in blocos if b.strip()]

    # Se temos mais de 3, consolidar em 3
    if len(blocos) > 3:
        total = len(blocos)
        tamanho = total // 3
        resto = total % 3
        idx1 = tamanho + (1 if resto > 0 else 0)
        idx2 = idx1 + tamanho + (1 if resto > 1 else 0)
        p1 = ' '.join(blocos[:idx1])
        p2 = ' '.join(blocos[idx1:idx2])
        p3 = ' '.join(blocos[idx2:])
        blocos = [p1.strip(), p2.strip(), p3.strip()]
        blocos = [b for b in blocos if b]

    return '<br><br>'.join(blocos[:3])


def gerar_conteudo(client, template: Dict, escola: Dict = None) -> Optional[str]:
    """Gera conteúdo do email. Para templates genéricos usa urgência, para escolas usa o site."""

    prompts_urgencia = {
        "ultimas_semanas": f"ÚLTIMAS SEMANAS para inscrição no {CAMPO_NOME_CURSO}. Tom de oportunidade, sem pressão. Destacar que o prazo está se aproximando de forma elegante.",
        "seu_futuro": f"SEU FUTURO NA FGV. Conectar o curso {CAMPO_NOME_CURSO} com os sonhos do candidato. Tom inspirador e motivador.",
        "sua_chance": f"SUA CHANCE de fazer parte do {CAMPO_NOME_CURSO}. Destacar a oportunidade única. Tom motivador com senso de oportunidade.",
        "ultima_semana": f"ÚLTIMA SEMANA para inscrição no {CAMPO_NOME_CURSO}. Tom urgente mas elegante e profissional. Destacar que o tempo está passando.",
        "ultimos_dias": f"ÚLTIMOS DIAS para inscrição no {CAMPO_NOME_CURSO}. Tom urgente mas sem desespero. Usar {CAMPO_DATA_LIMITE}. Incentivar ação.",
        "ultimo_dia": f"ÚLTIMO DIA para inscrição no {CAMPO_NOME_CURSO}. Urgência alta mas elegante. Usar {CAMPO_DATA_LIMITE}. Convidar para garantir a vaga.",
    }

    referencia_site = ""
    if escola:
        url_escola = escola.get('url', '')
        if url_escola:
            conteudo_site = buscar_conteudo_site_escola(url_escola)
            if conteudo_site:
                referencia_site = f"""

## REFERÊNCIA DO SITE DA ESCOLA ##
Use as informações reais do site oficial para criar o email:
{conteudo_site}
"""
        prompt = f"Email da {escola['nome']} no MOMENTO 3 - Inscrições encerrando. Destacar diferenciais da escola (baseado no site) e urgência para inscrição no {CAMPO_NOME_CURSO}. Tom de URGÊNCIA elegante, sem desespero."
        urgencia = "alta"
    else:
        template_id = template.get("id", "")
        prompt = prompts_urgencia.get(template_id, "")
        urgencia = template.get("urgencia", "media")

    niveis_urgencia = {
        "baixa": "Tom motivador com leve senso de oportunidade. Elegante e profissional.",
        "media": "Tom urgente mas elegante. Criar senso de urgência sem desespero ou pânico.",
        "alta": "Tom urgente e direto, mas profissional. Destacar que o tempo está passando. Sem exclamações excessivas.",
        "maxima": "Urgência alta mas elegante. Momento decisivo. Convidar para garantir a vaga. Sem pânico."
    }

    # Para escola: não usar %%Escola%%, só %%Programa%% em %%Curso%%
    campos_dinamicos = f"{CAMPO_NOME}, {CAMPO_NOME_CURSO}, {CAMPO_DATA_LIMITE}"
    if not escola:
        campos_dinamicos = f"{CAMPO_NOME}, {CAMPO_NOME_CURSO}, {CAMPO_ESCOLA}, {CAMPO_DATA_LIMITE}"

    system = f"""Especialista em email marketing de CONVERSÃO para FGV.
NÍVEL DE URGÊNCIA: {urgencia.upper()} - {niveis_urgencia.get(urgencia, '')}
{referencia_site}

Use campos dinâmicos: {campos_dinamicos}.

## FORMATO DE SAÍDA OBRIGATÓRIO ##
Retorne APENAS o conteúdo HTML do corpo do email.
OBRIGATÓRIO: O conteúdo DEVE ter de 2 a 3 parágrafos CURTOS.
OBRIGATÓRIO: Cada parágrafo DEVE ter NO MÁXIMO 3 linhas.
OBRIGATÓRIO: Cada parágrafo DEVE ser separado por <br><br>.

REGRAS CRÍTICAS:
- NÃO inicie com "Olá", "Prezado(a)" ou qualquer saudação - a saudação já está no template HTML!
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques importantes.
- NÃO use travessões (–).
- Cada parágrafo NO MÁXIMO 3 linhas - seja CONCISO e DIRETO.
- EVITE exclamações excessivas (!) - use no máximo 1 por parágrafo.
- Mantenha tom PROFISSIONAL e ELEGANTE - sem desespero ou pânico.
- Texto CURTO e DIRETO - não enrole."""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            temperature=0.4, max_tokens=800
        )
        conteudo = resp.choices[0].message.content.strip()
        if '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].replace('html', '').strip()

        conteudo = conteudo.replace(' – ', '. ').replace(' — ', '. ')
        conteudo = garantir_paragrafos(conteudo)
        return conteudo
    except Exception as e:
        print(f"[ERRO] {e}")
        return None


def main():
    print("=" * 60)
    print("AGENTE EMAIL HTML - MOMENTO 3 ENGAJADOS (URGÊNCIA)")
    print("=" * 60)

    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] OpenAI não configurado.")
        return

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    gerados = 0

    # ====================================================================
    # TEMPLATES DE URGÊNCIA (genéricos)
    # ====================================================================
    print("\n" + "=" * 60)
    print("GERANDO TEMPLATES DE URGÊNCIA")
    print("=" * 60)

    for t in TEMPLATES_M3:
        print(f"\n[INFO] Gerando: {t['nome']} (urgência: {t['urgencia']})")
        conteudo = gerar_conteudo(client, t)
        if conteudo:
            titulos = {
                "ultimas_semanas": f"Últimas semanas: {CAMPO_NOME_CURSO}",
                "seu_futuro": f"Seu futuro na FGV começa agora",
                "sua_chance": f"Sua chance: {CAMPO_NOME_CURSO}",
                "ultima_semana": f"Última semana para inscrição: {CAMPO_NOME_CURSO}",
                "ultimos_dias": f"Últimos dias para garantir sua vaga: {CAMPO_NOME_CURSO}",
                "ultimo_dia": f"Último dia de inscrição: {CAMPO_NOME_CURSO}",
            }
            titulo = titulos.get(t['id'], t['nome'])
            taxonomia = t['taxonomia']
            url_botao = URL_BASE_INSCRICAO + taxonomia.lower()

            html = gerar_html_template(titulo, conteudo, t['urgencia'], url_botao=url_botao)
            html, _assunto = processar_html_completo(html, client, tema=t['id'])
            print(f"[OK] Assunto: {_assunto}")

            nome_arquivo = f"MU_M3-Todos_2026_26331_{taxonomia}_Engajados_V0_Regular.html"
            with open(f"{PASTA_SAIDA}/{nome_arquivo}", 'w', encoding='utf-8') as f:
                f.write(html)
            gerados += 1
            print(f"[OK] Salvo: {nome_arquivo}")

    # ====================================================================
    # TEMPLATES POR ESCOLA
    # ====================================================================
    print("\n" + "=" * 60)
    print("GERANDO TEMPLATES POR ESCOLA")
    print("=" * 60)

    for escola in ESCOLAS_FGV:
        print(f"\n[INFO] Gerando: Escola {escola['nome']}")
        conteudo = gerar_conteudo(client, {"id": "escola", "urgencia": "media"}, escola)
        if conteudo:
            titulo = f"{escola['nome']}: Últimas semanas para inscrição"
            taxonomia = escola['taxonomia']
            url_botao = URL_BASE_INSCRICAO + taxonomia.lower()

            html = gerar_html_template(titulo, conteudo, "media", url_botao=url_botao)
            html, _assunto = processar_html_completo(html, client, tema=escola['nome'])
            print(f"[OK] Assunto: {_assunto}")

            nome_arquivo = f"MU_M3-Todos_2026_26331_{taxonomia}_Engajados_V0_Regular.html"
            with open(f"{PASTA_SAIDA}/{nome_arquivo}", 'w', encoding='utf-8') as f:
                f.write(html)
            gerados += 1
            print(f"[OK] Salvo: {nome_arquivo}")

    print(f"\n[CONCLUÍDO] {gerados} templates gerados em {PASTA_SAIDA}")


if __name__ == "__main__":
    main()
