#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - NÍVEL 0: RÉGUA AVISE-ME (SEM CURSO ABERTO)
==============================================================

Este script gera emails HTML de NUTRIÇÃO para leads que se inscreveram
na régua "Avise-me" quando não há curso aberto no momento.
Usa campos dinâmicos do Salesforce Marketing Cloud (%%campo%%).

Templates gerados:
1. Diferencial FGV
2. Transforme sua Carreira
3. Internacionalização
4. Guia Stricto Sensu

Autor: Agente de Email Marketing - Nível 0 Avise-me
Data: 2026
"""

import os
from datetime import datetime
from typing import Dict, List, Optional
import openai
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_NIVEL0_AVISEME"

# Nova URL da imagem header
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"

# Email de contato
EMAIL_CONTATO = "faleconosco@fgv.br"

# Caminho do arquivo de chave OpenAI
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# Campos dinâmicos do Salesforce Marketing Cloud
CAMPO_NOME = "%%Nome%%"
CAMPO_AREA_INTERESSE = "%%AreaInteresse%%"

# Templates do Nível 0 - Avise-me
TEMPLATES_NIVEL0 = [
    {"id": "diferencial_fgv", "nome": "Diferencial FGV", "desc": "Diferencial"},
    {"id": "transforme_carreira", "nome": "Transforme sua Carreira", "desc": "Transforme"},
    {"id": "internacionalizacao", "nome": "Internacionalização", "desc": "Internacionalizacao"},
    {"id": "guia_stricto_sensu", "nome": "Guia Stricto Sensu", "desc": "Guia"},
]


# ============================================================================
# HTML TEMPLATE BASE
# ============================================================================

def gerar_html_template(titulo: str, conteudo: str, url_botao: str, texto_botao: str = "QUERO SABER MAIS") -> str:
    """Gera o template HTML base com campos dinâmicos do SFMC."""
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
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_botao}" target="_blank" style="text-decoration: none; color: #FFFFFF;">{texto_botao}</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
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
</html>'''


def gerar_html_template_guia_stricto(titulo: str, conteudo_intro: str, conteudo_bullets: str, url_guia: str, url_botao: str) -> str:
    """Gera o template HTML especial para Guia Stricto Sensu com imagem e botão de download.
    
    A estrutura é:
    1. Header e título
    2. Saudação + parágrafos introdutórios (conteudo_intro)
    3. Imagem do Guia + Botão de Download
    4. Bullet points e parágrafo final (conteudo_bullets)
    5. Botão "Quero Saber Mais" + Footer
    """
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
<!-- PARTE 1: Título e Parágrafos Introdutórios -->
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
    {conteudo_intro}
    </p></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="30"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<!-- Imagem do Guia Stricto Sensu -->
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="auto" align="center">
      <img src="https://www18.fgv.br/mailing/IA_e_Inovacao/guia_stricto_sensu.png" width="500" height="auto" alt="Guia Stricto Sensu FGV" style="display: block; border: 0;">
    </td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="20"></td>
    <td width="500" height="20"></td>
    <td width="50" height="20"></td>
  </tr>
</table>
<!-- Botão de Download do E-book -->
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="150" height="auto"></td>
    <td width="300" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_guia}" target="_blank" style="text-decoration: none; color: #FFFFFF;">BAIXAR E-BOOK GRATUITO</a></strong></p></td>
    <td width="150" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<!-- PARTE 2: Bullet Points e Parágrafo Final -->
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="auto"><p style="font-family: Arial, verdana, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;">
    {conteudo_bullets}
    </p></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="30"></td>
    <td width="500" height="auto"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_botao}" target="_blank" style="text-decoration: none; color: #FFFFFF;">QUERO SABER MAIS</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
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
</html>'''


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


# ============================================================================
# PROMPTS E CONTEÚDOS
# ============================================================================

PROMPTS_NIVEL0 = {
    "diferencial_fgv": {
        "titulo": "Descubra o Diferencial FGV",
        "prompt": f"""
Crie o conteúdo de um email de DIFERENCIAL FGV para um lead na régua "Avise-me".

CONTEXTO:
- O lead se inscreveu para ser avisado quando houver curso aberto
- NÃO há curso específico aberto no momento
- O objetivo é nutrir o lead com informações sobre a FGV
- Foco em destacar por que a FGV é a melhor escolha

ATENÇÃO: A saudação "Olá, %%Nome%%," JÁ ESTÁ NO TEMPLATE HTML.
NÃO inclua saudação no conteúdo. Comece diretamente com o primeiro parágrafo.

ESTRUTURA DO CONTEÚDO (3 parágrafos separados por <br><br>):
IMPORTANTE: Cada parágrafo deve ser bem separado com <br><br> entre eles para melhor legibilidade.

Parágrafo 1 - Tradição e Excelência (2-4 linhas):
- Destacar a trajetória de excelência da FGV
- Mencionar reconhecimento nacional e internacional
- Criar conexão inicial
<br><br>

Parágrafo 2 - Por que FGV (2-4 linhas):
- Rankings e posicionamento global
- Corpo docente de excelência
- Metodologia inovadora
<br><br>

Parágrafo 3 - Convite para Conhecer (2-4 linhas):
- Manter o interesse do lead
- Indicar que em breve haverá novidades
- Tom acolhedor e profissional

REGRAS:
- NÃO INCLUA SAUDAÇÃO - ela já existe no template HTML
- OBRIGATÓRIO: Use <br><br> entre CADA parágrafo para separação visual clara
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar elementos importantes
- NÃO use travessões (–) no texto
- NÃO mencione cursos específicos (não há curso aberto)
- Tom informativo, de nutrição
- Máximo 3 parágrafos BEM SEPARADOS com <br><br>
"""
    },
    
    "transforme_carreira": {
        "titulo": "Transforme sua Carreira com a FGV",
        "prompt": f"""
Crie o conteúdo de um email de TRANSFORME SUA CARREIRA para um lead na régua "Avise-me".

CONTEXTO:
- O lead quer ser avisado sobre cursos stricto sensu da FGV
- NÃO há curso específico aberto no momento
- O objetivo é nutrir o lead sobre o impacto de um mestrado/doutorado
- Foco nos benefícios da educação continuada de alto nível

ATENÇÃO: A saudação "Olá, %%Nome%%," JÁ ESTÁ NO TEMPLATE HTML.
NÃO inclua saudação no conteúdo. Comece diretamente com o primeiro parágrafo.

ESTRUTURA DO CONTEÚDO (3 parágrafos separados por <br><br>):
IMPORTANTE E CRÍTICO: Cada parágrafo DEVE SER EXTREMAMENTE CURTO. No máximo absoluto de 2 a 3 linhas de texto (aproximadamente 20 a 30 palavras por parágrafo). Seja direto.

Parágrafo 1 - O Poder da Educação (MÁXIMO 3 LINHAS):
- Falar sobre transformação de carreira através da educação
- Destacar como um stricto sensu muda trajetórias
<br><br>

Parágrafo 2 - Benefícios de um Mestrado/Doutorado FGV (MÁXIMO 3 LINHAS):
- Desenvolvimento de competências estratégicas
- Networking de alto nível
<br><br>

Parágrafo 3 - Prepare-se para o Próximo Passo (MÁXIMO 2 LINHAS):
- Incentivar a reflexão sobre objetivos
- Convite aspiracional

REGRAS:
- NÃO INCLUA SAUDAÇÃO - ela já existe no template HTML
- OBRIGATÓRIO: Use <br><br> entre CADA parágrafo para separação visual clara
- MÁXIMO ABSOLUTO de 3 a 4 frases TOTAL no email inteiro.
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar
- NÃO use travessões (–)
- NÃO mencione cursos específicos
- Tom motivacional e inspirador
"""
    },
    
    "internacionalizacao": {
        "titulo": "FGV: Uma Visão Global para sua Carreira",
        "prompt": f"""
Crie o conteúdo de um email de INTERNACIONALIZAÇÃO para um lead na régua "Avise-me".

CONTEXTO:
- O lead está na régua de nutrição sem curso aberto
- O objetivo é destacar o aspecto internacional da FGV
- Foco em parcerias globais, intercâmbios e visão internacional

ATENÇÃO: A saudação "Olá, %%Nome%%," JÁ ESTÁ NO TEMPLATE HTML.
NÃO inclua saudação no conteúdo. Comece diretamente com o primeiro parágrafo.

ESTRUTURA DO CONTEÚDO (3 parágrafos separados por <br><br>):
IMPORTANTE: Cada parágrafo deve ser bem separado com <br><br> entre eles para melhor legibilidade.

Parágrafo 1 - FGV Global (2-4 linhas):
- Destacar a presença internacional da FGV
- Mencionar parcerias com universidades renomadas
- Criar senso de prestígio global
<br><br>

Parágrafo 2 - Oportunidades Internacionais (2-4 linhas):
- Intercâmbios e dupla titulação
- Professores internacionais visitantes
- Metodologia alinhada com padrões globais
<br><br>

Parágrafo 3 - Seu Futuro sem Fronteiras (2-4 linhas):
- Conectar internacionalização com carreira
- Perspectivas globais para os egressos
- Convite para continuar acompanhando

REGRAS:
- NÃO INCLUA SAUDAÇÃO - ela já existe no template HTML
- OBRIGATÓRIO: Use <br><br> entre CADA parágrafo para separação visual clara
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar
- NÃO use travessões (–)
- NÃO mencione cursos específicos
- Tom global e aspiracional
"""
    },
    
    "guia_stricto_sensu": {
        "titulo": "Guia Stricto Sensu: Tudo que Você Precisa Saber",
        "prompt": f"""
Crie o conteúdo de um email de GUIA STRICTO SENSU para um lead na régua "Avise-me".

CONTEXTO:
- O lead está interessado em mestrado/doutorado na FGV
- NÃO há curso específico aberto no momento
- O objetivo é educar sobre o que é stricto sensu e apresentar o e-book/guia gratuito
- Foco em esclarecer dúvidas e preparar o lead com informações abrangentes

ATENÇÃO: A saudação "Olá, %%Nome%%," JÁ ESTÁ NO TEMPLATE HTML.
NÃO inclua saudação no conteúdo. Comece diretamente com o primeiro parágrafo.

IMPORTANTE - ESTRUTURA ESPECIAL:
O conteúdo será dividido em DUAS PARTES separadas pelo marcador <<<SEPARADOR_IMAGEM>>>.
Depois da PARTE 1 (parágrafos introdutórios), uma imagem do guia e botão de download serão inseridos automaticamente.
Depois da imagem, virá a PARTE 2 (bullet points e parágrafo final).

=== PARTE 1 (ANTES DA IMAGEM) ===
IMPORTANTE: Os 2 parágrafos abaixo DEVEM ser separados por <br><br> para aparecerem como parágrafos distintos!

Parágrafo 1 - Introdução ao Stricto Sensu (2-3 linhas):
- Apresentar o conceito de pós-graduação stricto sensu
- Destacar que a FGV preparou um guia completo para ajudar na decisão
- Criar interesse no material
- TERMINE ESTE PARÁGRAFO COM <br><br>

Parágrafo 2 - Valor do Guia (2-3 linhas):
- Explicar o que o lead encontrará no guia
- Destacar que é um material exclusivo e gratuito
- Preparar para o que vem abaixo
- NÃO coloque <br><br> no final deste parágrafo

<<<SEPARADOR_IMAGEM>>>

=== PARTE 2 (DEPOIS DA IMAGEM E BOTÃO) ===

CRIE UMA LISTA DE BULLET POINTS com o seguinte formato:
<font style="color:#002D4B;"><strong>No Guia Stricto Sensu FGV você vai encontrar:</strong></font><br><br>

USE o seguinte formato para cada bullet point:
• <font style="color:#002D4B;"><strong>Título do tópico:</strong></font> descrição breve do tópico<br>

INCLUA PELO MENOS 5-6 BULLET POINTS cobrindo:
• Diferença entre mestrado acadêmico e profissional
• Diferença entre mestrado e doutorado
• Benefícios para carreira acadêmica
• Benefícios para carreira corporativa
• Processo seletivo e requisitos
• Por que escolher a FGV
<br><br>

Parágrafo Final (1-2 linhas):
- Convite para acessar o guia e conhecer mais
- Tom acolhedor

REGRAS:
- NÃO INCLUA SAUDAÇÃO - ela já existe no template HTML
- OBRIGATÓRIO: Inclua <<<SEPARADOR_IMAGEM>>> após os 2 parágrafos iniciais
- OBRIGATÓRIO: Use <br><br> entre CADA seção para separação visual clara
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar títulos e elementos importantes
- Use • (bullet point) para cada item da lista
- NÃO use travessões (–)
- NÃO mencione cursos específicos
- Tom educativo e informativo
"""
    },
}


def gerar_conteudo_template(client, template_id: str) -> Optional[str]:
    """Gera o conteúdo de um template usando a IA."""
    if template_id not in PROMPTS_NIVEL0:
        print(f"[ERRO] Template '{template_id}' não encontrado")
        return None
    
    config = PROMPTS_NIVEL0[template_id]
    
    system_prompt = f"""
## PERSONA ##
Você é um especialista em email marketing para instituições de ensino superior premium.

## TAREFA ##
{config['prompt']}

## FORMATO DE SAÍDA ##
Retorne APENAS o conteúdo HTML do corpo do email (os 3 parágrafos).
NÃO inclua o template HTML completo, apenas o conteúdo interno.
Use <br><br> entre os parágrafos.

## VALIDAÇÕES ##
- Verifique se há exatamente 3 parágrafos
- Verifique se usou os campos dinâmicos corretamente
- Verifique se não há travessões (–)
- Verifique se usou as tags de destaque corretamente
- NÃO mencione cursos específicos
"""
    
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Gere o conteúdo do email de {config['titulo']} para a régua Avise-me"}
            ],
            temperature=0.4,
            max_tokens=2000
        )
        
        conteudo = resp.choices[0].message.content.strip()
        
        # Limpar possíveis marcadores de código
        if '```html' in conteudo:
            conteudo = conteudo.split('```html')[1].split('```')[0].strip()
        elif '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].strip()
        
        # Remover travessões
        conteudo = conteudo.replace(' – ', '. ')
        conteudo = conteudo.replace(' — ', '. ')
        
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
    print("AGENTE EMAIL HTML - NÍVEL 0: RÉGUA AVISE-ME (NUTRIÇÃO)")
    print("=" * 80)
    print()
    
    # Configurar cliente OpenAI
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return
    
    # Criar pasta de saída
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída criada/verificada: {PASTA_SAIDA}")
    print()
    
    total_templates = len(TEMPLATES_NIVEL0)
    templates_gerados = 0
    templates_com_erro = 0
    
    # Gerar templates
    print("=" * 80)
    print("GERANDO TEMPLATES DE NUTRIÇÃO")
    print("=" * 80)
    print()
    
    for template in TEMPLATES_NIVEL0:
        template_id = template['id']
        template_nome = template['nome']
        
        print(f"[INFO] Gerando template: {template_nome}")
        
        config = PROMPTS_NIVEL0.get(template_id, {})
        titulo = config.get('titulo', template_nome)
        
        conteudo = gerar_conteudo_template(client, template_id)
        
        if conteudo:
            desc = template.get('desc', 'Avise-me')
            url_botao = f"https://mestrado-doutorado.fgv.br/?utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_TODOS&utm_content={desc}"
            url_guia = f"https://mestrado-doutorado.fgv.br/blog/ebook/guia-stricto-sensu-fgv?utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_TODOS&utm_content={desc}"
            
            # Usar template especial para Guia Stricto Sensu (com imagem e botão de download)
            if template_id == "guia_stricto_sensu":
                # Separar o conteúdo em duas partes usando o marcador
                if "<<<SEPARADOR_IMAGEM>>>" in conteudo:
                    partes = conteudo.split("<<<SEPARADOR_IMAGEM>>>")
                    conteudo_intro = partes[0].strip()
                    conteudo_bullets = partes[1].strip() if len(partes) > 1 else ""
                else:
                    # Fallback: se não tiver o marcador, tenta dividir após os 2 primeiros parágrafos
                    print("[AVISO] Marcador <<<SEPARADOR_IMAGEM>>> não encontrado. Usando fallback.")
                    conteudo_intro = conteudo
                    conteudo_bullets = ""
                html_completo = gerar_html_template_guia_stricto(titulo, conteudo_intro, conteudo_bullets, url_guia, url_botao)
            else:
                html_completo = gerar_html_template(titulo, conteudo, url_botao)
            # Processar HTML: gerar assunto, injetar meta e anexar rodapé
            html_completo, _assunto = processar_html_completo(html_completo, client, tema=template_nome)
            print(f"[OK] Assunto: {_assunto}")
            nome_arquivo = f"MU_TODOS_2026-AVISEME_26331_{desc}_Avise-me_V0_Regular.html"

            if salvar_html(nome_arquivo, html_completo):
                templates_gerados += 1
            else:
                templates_com_erro += 1
        else:
            print(f"[ERRO] Não foi possível gerar conteúdo para {template_nome}")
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
