#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - MPGC Temas Específicos
==========================================

Este script gera 6 peças de email HTML específicas para o MPGC
(Mestrado Profissional em Gestão para a Competitividade) da FGV EAESP.

Temas:
1. Linhas de Pesquisa
2. Imersão GNAM
3. Nota Máxima na CAPES
4. Depoimento de Aluno
5. Trabalho Aplicado
6. Protagonismo do Aluno

Autor: Agente de Email Marketing - MPGC Temas
Data: 2026
"""

import os
import re
from typing import Dict, Optional
import openai
import requests
from bs4 import BeautifulSoup
import urllib3

# Importar módulo MPGC
from mpgc_module import gerar_quadro_mpgc_linhas
from html_utils import processar_html_completo

# Desabilitar avisos de SSL para sites internos
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================
PASTA_SAIDA = "HTML_MPGC_TEMAS"
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/MPGC.png"
EMAIL_CONTATO = "faleconosco@fgv.br"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# Campos SFMC
CAMPO_NOME = "%%Nome%%"

# URL de inscrição do MPGC
URL_INSCRICAO_MPGC = "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade"

# Link do WhatsApp
WHATSAPP_URL = "https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0"

# URL da thumbnail genérica para vídeos
URL_THUMB_GENERICA = "https://www18.fgv.br/mailing/IA_e_Inovacao/Comite_de_IA/thumb_generico.png"

# URL do vídeo de depoimento do aluno
URL_VIDEO_DEPOIMENTO = "https://www.youtube.com/shorts/qThqVhRnXyI"

# ============================================================================
# TEMAS MPGC
# ============================================================================

TEMAS_MPGC = [
    {
        "id": "linhas_pesquisa",
        "nome": "Linhas de Pesquisa",
        "url_fonte": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade",
        "foco": "Destacar as 8 linhas de atuação e suas áreas de pesquisa",
        "usar_quadro_mpgc": True,  # Usar o quadro com as 8 linhas
    },
    {
        "id": "imersao_gnam",
        "nome": "Imersão GNAM",
        "url_fonte": "https://eaesp.fgv.br/fgv-eaesp-gnam",
        "foco": "Destacar que alunos do MPGC podem se candidatar às imersões do GNAM Week, uma rede global de escolas de negócios",
        "usar_quadro_mpgc": True,
    },
    {
        "id": "nota_capes",
        "nome": "Nota Máxima na CAPES",
        "url_fonte": "https://eaesp.fgv.br/cursos/mestrado-profissional-gestao-para-competitividade-mpgc",
        "foco": "Destacar a nota 5 (máxima para mestrado profissional) na avaliação CAPES, selo de excelência acadêmica",
        "usar_quadro_mpgc": True,
    },
    {
        "id": "depoimento_aluno",
        "nome": "Depoimento de Aluno",
        "url_fonte": "https://eaesp.fgv.br/cursos/mestrado-profissional-gestao-para-competitividade-mpgc",
        "foco": "Apresentar a experiência de alunos e egressos do programa, destacando transformação de carreira",
        "usar_quadro_mpgc": True,
    },
    {
        "id": "trabalho_aplicado",
        "nome": "Trabalho Aplicado",
        "url_fonte": "https://www18.fgv.br/mailing/2023/eaesp/Catalogo_Mestrado_Profissional_Gestao_Competitividade/",
        "foco": "Destacar o Trabalho Aplicado como diferencial prático do programa, aplicando conhecimento em problemas reais da organização do aluno",
        "usar_quadro_mpgc": True,
    },
    {
        "id": "protagonismo_aluno",
        "nome": "Protagonismo do Aluno",
        "url_fonte": "https://eaesp.fgv.br/cursos/mestrado-profissional-gestao-para-competitividade-mpgc",
        "foco": "Destacar o protagonismo do aluno no processo de aprendizagem, metodologias ativas e desenvolvimento de competências de liderança",
        "usar_quadro_mpgc": True,
    },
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
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, verify=False, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remover scripts, styles e elementos desnecessários
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            element.decompose()
        
        # Extrair texto principal
        texto = soup.get_text(separator=' ', strip=True)
        
        # Limpar espaços extras
        texto = re.sub(r'\s+', ' ', texto)
        
        # Limitar tamanho
        return texto[:5000]
    except Exception as e:
        print(f"    [AVISO] Erro ao buscar conteúdo do site: {e}")
        return ""


def garantir_paragrafos(texto: str) -> str:
    """Garante divisão em 2 parágrafos proporcionais com <br><br>."""
    if not texto:
        return texto
    
    # Remover tags <p> extras
    texto = re.sub(r'</?p[^>]*>', '', texto)
    
    # Normalizar breaks
    texto = texto.replace('<br/>', '<br>')
    texto = texto.replace('<br />', '<br>')
    texto = texto.replace('\n', ' ')
    
    # Se já tem <br><br>, verificar estrutura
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
    
    # Remover <br> simples
    texto = texto.replace('<br>', ' ')
    texto = re.sub(r'\s+', ' ', texto).strip()
    
    # Dividir em frases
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
    
    # Dividir frases em 2 grupos
    metade = len(frases) // 2
    
    p1 = ' '.join(frases[:metade]).strip()
    p2 = ' '.join(frases[metade:]).strip()
    
    if p1 and p2:
        return f"{p1}<br><br>{p2}"
    
    return texto


# ============================================================================
# HTML TEMPLATE
# ============================================================================

def gerar_secao_video(url_video: str, url_thumb: str, titulo_video: str = "") -> str:
    """Gera a seção HTML de vídeo com thumbnail clicável e chamada personalizada."""
    if not url_video:
        return ""
    
    # Gerar chamada para o vídeo
    chamada_video = ""
    if titulo_video and titulo_video.strip():
        chamada_video = f'''<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="auto" align="center">
      <p style="font-family: Arial, verdana, sans-serif; color: #002D4B; font-size: 16px; line-height: 21px; margin: 0; text-align: center;"><strong>{titulo_video.strip()}</strong></p>
    </td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="15"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
'''
    
    return f'''{chamada_video}<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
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


def gerar_html_template(titulo: str, conteudo: str, usar_quadro_mpgc: bool = False, secao_video: str = "", tema_id: str = "") -> str:
    """Gera o template HTML base para emails MPGC."""
    
    # Seção de botão ou quadro MPGC
    if usar_quadro_mpgc:
        secao_botoes = gerar_quadro_mpgc_linhas(tema_id)
    else:
        secao_botoes = f'''<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{URL_INSCRICAO_MPGC}" target="_blank" style="text-decoration: none; color: #FFFFFF;">INSCREVA-SE</a></strong></p></td>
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
# GERAÇÃO DE CONTEÚDO
# ============================================================================

def gerar_conteudo_tema(client, tema: Dict) -> str:
    """Gera conteúdo específico para cada tema do MPGC."""
    
    nome_tema = tema['nome']
    foco = tema['foco']
    url_fonte = tema['url_fonte']
    
    # Tentar buscar conteúdo do site como referência
    conteudo_site = buscar_conteudo_site(url_fonte)
    
    # Prompts específicos por tema
    prompts_temas = {
        "linhas_pesquisa": """
Crie um email apresentando as Linhas de Pesquisa do MPGC (Mestrado Profissional em Gestão para a Competitividade) da FGV EAESP.

CONTEXTO:
- O MPGC possui 8 linhas de atuação: Gestão da Saúde, Gestão de Supply Chain, Gestão de Pessoas, Gestão de Marketing, Tecnologia da Informação, Finanças e Controladoria, Sustentabilidade e Inovação Corporativa.
- Cada linha oferece especialização profunda em uma área estratégica.
- O email terá um quadro visual com as 8 linhas logo após o texto.

ESTRUTURA (2 parágrafos curtos e diretos):
1. Apresentar o MPGC e a diversidade de suas linhas de atuação
2. Convidar a conhecer as 8 linhas e como elas podem impulsionar a carreira
""",
        "imersao_gnam": """
Crie um email apresentando a oportunidade de Imersão GNAM para alunos do MPGC.

CONTEXTO:
- GNAM (Global Network for Advanced Management) é uma rede global de escolas de negócios de elite
- A FGV EAESP faz parte dessa rede global
- Alunos do MPGC podem se candidatar às imersões do GNAM Week
- As imersões acontecem em diferentes países e escolas da rede
- É uma oportunidade única de networking internacional e experiência global

ESTRUTURA (2 parágrafos curtos e diretos):
1. Apresentar o GNAM e a participação da FGV nessa rede global de elite
2. Destacar os benefícios da experiência internacional e convidar a participar
""",
        "nota_capes": """
Crie um email destacando a Nota Máxima na CAPES do MPGC.

CONTEXTO:
- O MPGC possui nota 5 na avaliação da CAPES (nota máxima para mestrado profissional)
- Isso representa um selo de excelência acadêmica
- Poucos programas atingem essa nota máxima
- Demonstra qualidade do corpo docente, pesquisa e formação

ESTRUTURA (2 parágrafos curtos e diretos):
1. Destacar a conquista da nota 5 na CAPES e o que isso significa
2. Convidar a fazer parte de um programa de excelência reconhecida
""",
        "depoimento_aluno": """
Crie um email com foco em depoimentos e experiências de alunos do MPGC.

CONTEXTO:
- Alunos e egressos do MPGC relatam transformação significativa na carreira
- O programa combina teoria e prática de forma aplicável
- A rede de networking é um diferencial valorizado
- Muitos alcançaram promoções e mudanças de carreira
- Há um vídeo de depoimento logo abaixo do texto

ESTRUTURA (2 parágrafos curtos e diretos):
1. Destacar as transformações de carreira e a experiência prática do MPGC
2. IMPORTANTE: Finalizar convidando a assistir o depoimento no vídeo abaixo. Use frases como "Confira o depoimento a seguir" ou "Assista ao vídeo com o relato" ou "Veja a seguir a história de...", de forma natural e integrada ao texto.
""",
        "trabalho_aplicado": """
Crie um email destacando o Trabalho Aplicado do MPGC.

CONTEXTO:
- O Trabalho Aplicado é o projeto final do MPGC
- Diferente de uma dissertação tradicional, é focado em resolver um problema real da organização do aluno
- Permite aplicar imediatamente o conhecimento adquirido
- É desenvolvido ao longo do curso com orientação de professores
- Gera valor real para a empresa do aluno

ESTRUTURA (2 parágrafos curtos e diretos):
1. Apresentar o Trabalho Aplicado como diferencial prático do programa
2. Destacar o valor de gerar impacto real e convidar a conhecer mais
""",
        "protagonismo_aluno": """
Crie um email destacando o Protagonismo do Aluno no MPGC.

CONTEXTO:
- O MPGC utiliza metodologias ativas de aprendizagem
- O aluno é protagonista do próprio desenvolvimento
- Discussões de casos reais, projetos em grupo, workshops
- Desenvolvimento de competências de liderança
- Troca de experiências entre profissionais de diferentes áreas

ESTRUTURA (2 parágrafos curtos e diretos):
1. Apresentar a abordagem de protagonismo e metodologias ativas do MPGC
2. Convidar a fazer parte de uma experiência de aprendizado transformadora
""",
    }
    
    prompt_especifico = prompts_temas.get(tema['id'], "")
    
    system_prompt = f"""
Você é especialista em email marketing educacional para a FGV EAESP, focado no MPGC (Mestrado Profissional em Gestão para a Competitividade).

REGRAS CRÍTICAS:
1. Escreva exatamente 2 parágrafos curtos e diretos, separados por <br><br>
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
    
    user_message = f"Gere o conteúdo do email sobre '{nome_tema}' para o MPGC da FGV EAESP."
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
O foco em {foco} é um dos diferenciais que fazem do MPGC uma escolha estratégica para sua carreira. Convidamos você a conhecer mais sobre o programa e descobrir como ele pode transformar sua trajetória profissional."""


def gerar_titulo_tema(tema: Dict) -> str:
    """Gera o título do email baseado no tema."""
    titulos = {
        "linhas_pesquisa": "MPGC: Conheça as 8 Linhas de Atuação",
        "imersao_gnam": "MPGC: Experiência Internacional com o GNAM",
        "nota_capes": "MPGC: Nota Máxima na Avaliação CAPES",
        "depoimento_aluno": "MPGC: Histórias de Transformação",
        "trabalho_aplicado": "MPGC: Seu Projeto, Seu Impacto Real",
        "protagonismo_aluno": "MPGC: Você no Centro da Aprendizagem",
    }
    return titulos.get(tema['id'], f"MPGC: {tema['nome']}")


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Função principal."""
    print("=" * 80)
    print("AGENTE EMAIL HTML - MPGC TEMAS ESPECÍFICOS")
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
    
    # Processar cada tema
    for tema in TEMAS_MPGC:
        print(f"[INFO] Processando tema: {tema['nome']}")
        print(f"       Foco: {tema['foco']}")
        
        try:
            # Gerar título
            titulo = gerar_titulo_tema(tema)
            print(f"       Título: {titulo}")
            
            # Gerar conteúdo
            conteudo = gerar_conteudo_tema(client, tema)
            
            # Gerar seção de vídeo para depoimento_aluno (sem título - chamada está no texto)
            secao_video = ""
            if tema['id'] == 'depoimento_aluno':
                secao_video = gerar_secao_video(URL_VIDEO_DEPOIMENTO, URL_THUMB_GENERICA, "")
            
            # Gerar HTML
            html = gerar_html_template(titulo, conteudo, tema.get('usar_quadro_mpgc', False), secao_video, tema['id'])

            # Processar HTML: gerar assunto, injetar meta e anexar rodapé
            html, _assunto = processar_html_completo(html, client, tema=tema['nome'])
            print(f"       Assunto: {_assunto}")

            # Salvar arquivo
            nome_arquivo = f"MPGC_{tema['id'].upper()}.html"
            caminho = os.path.join(PASTA_SAIDA, nome_arquivo)

            with open(caminho, 'w', encoding='utf-8') as f:
                f.write(html)
            
            print(f"       [OK] Salvo: {nome_arquivo}")
            sucesso += 1
            
        except Exception as e:
            print(f"       [ERRO] {e}")
            erros += 1
        
        print()
    
    # Resumo final
    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de temas: {len(TEMAS_MPGC)}")
    print(f"Sucesso: {sucesso}")
    print(f"Erros: {erros}")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()
    
    if sucesso > 0:
        print("[INFO] Arquivos HTML gerados:")
        for arquivo in sorted(os.listdir(PASTA_SAIDA)):
            if arquivo.endswith('.html'):
                print(f"  - {arquivo}")


if __name__ == "__main__":
    main()
