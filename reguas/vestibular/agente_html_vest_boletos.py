#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - VESTIBULAR (BOLETOS)
=============================================
Gera emails HTML para a Régua de Boletos (Resgate e Lembrete).
Contexto: Vestibular FGV.
"""

import os
from typing import Dict, Optional
import openai
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================
PASTA_SAIDA = "HTML_VEST_BOLETOS"
URL_HEADERS = [
    "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/finalizesuainscricao_v1.png",
    "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/finalizesuainscricao_v2.png",
]
URL_FOOTER = "https://www18.fgv.br/mailing/_EXT/2026/Footer/vestibular.png"
URL_TULIO = "https://www18.fgv.br/mailing/_EXT/2025/RJ/VESTIBULAR/21412_vest_te_pd/images/tulio2.png"
URL_WHATSAPP = "https://api.whatsapp.com/send?phone=5521996311936"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# Variáveis SFMC disponíveis nesta régua
CAMPO_NOME       = "%%Nome%%"
CAMPO_ESCOLA     = "%%Escola%%"
CAMPO_CURSO      = "%%Curso%%"
CAMPO_NOMEESCOLA = "%%NomeEscola%%"
CAMPO_MODALIDADE = "%%Modalidade%%"

def get_cta_url(tema: str) -> str:
    # A URL da taxinomia utiliza o tema
    return f"https://processoseletivo.fgv.br/Acompanhamento/%%SIGLA%%?utm_source=salesforce&utm_medium=email-mkt&utm_id=%%SIGLA%%&utm_content={tema}"

TEMPLATES = [
    {
        "id": "ResgateBoleto",
        "objetivo": "Recuperar boleto vencido.",
        "incluir": "Diga OBRIGATORIAMENTE uma variação próxima de: 'Perdeu o prazo para finalizar a sua inscrição na Graduação em %%Curso%%, modalidade %%Modalidade%%? A boa notícia é que você ainda tem uma nova chance de seguir com o processo' no primeiro parágrafo. No segundo parágrafo diga que ao clicar no botão abaixo, o candidato pode atualizar o boleto e concluir sua inscrição de forma rápida. Aproveite a chance de estudar em uma das instituições mais respeitadas do mundo.",
        "cta_text": "GERAR NOVO BOLETO"
    },
    {
        "id": "LembreteBoleto",
        "objetivo": "Lembrar de boleto que vence amanhã.",
        "incluir": "Diga OBRIGATORIAMENTE uma variação próxima de: 'Vimos que você iniciou sua inscrição para a Graduação em %%Curso%%, modalidade %%Modalidade%%, mas o pagamento ainda não foi concluído.' no primeiro parágrafo. Logo após esse parágrafo, inclua OBRIGATORIAMENTE a frase de alerta EM NEGRITO: '<strong>⚠ Seu boleto vence amanhã.</strong>' (com o emoji de alerta). No segundo parágrafo diga: 'Você pode emitir a segunda via do boleto rapidamente pelo botão abaixo. Finalize sua inscrição.' Encerre com a frase EM NEGRITO: '<strong>Faça sua história. Faça FGV.</strong>'",
        "cta_text": "ATUALIZE SEU BOLETO"
    }
]

# ============================================================================
# HTML TEMPLATE
# ============================================================================
def gerar_html_template(conteudo: str, cta_text: str, cta_url: str, header_url: str = "") -> str:
    url_header = header_url or URL_HEADERS[0]
    return f'''<!DOCTYPE html>
<html>
<head>
<meta http-equiv="Content-Type" content="text/html;" charset="utf-8">
<title>VESTIBULAR FGV</title>
</head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">

<!--Topo/Header-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="600" height="auto"><a href="{cta_url}" target="_blank" style="border: 0;" alias="Header_%%Sigla%%"><img src="{url_header}" style="display: block; border: 0;" alt="Graduação FGV" width="600" height="auto"></a></td>
  </tr>
  <tr>
    <td width="600" height="30"></td>
  </tr>
</table>
<!--Topo/Header--> 

<!--Conteudo/Texto-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="30"></td>
    <td width="540" align="left" style="font-family: Arial, Verdana, sans-serif; font-size: 15px; line-height: 22px; color: #072a4f; letter-spacing: -0.2px;">
      Olá, <strong>{CAMPO_NOME}</strong>, <br/><br/>
      {conteudo}
    </td>
    <td width="30"></td>
  </tr>
</table>

<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="150" height="30"></td>
    <td width="300" height="auto"></td>
    <td width="150" height="auto"></td>
  </tr>
  <tr>
    <td width="150" height="40"></td>
    <td width="300" height="40" align="center" bgcolor="#072a4f" style="font-family: Arial, Verdana, sans-serif; font-size: 16px; line-height: 22px; color: #FFFFFF; font-weight: bold;">
      <a href="{cta_url}" target="_blank" style="text-decoration: none; color: #FFFFFF; display: block; padding: 10px 0;" alias="CTA_%%Sigla%%">{cta_text}</a>
    </td>
    <td width="150" height="40"></td>
  </tr>
  <tr>
    <td width="150" height="30"></td>
    <td width="300" height="auto"></td>
    <td width="150" height="auto"></td>
  </tr>
</table>
<!--Conteudo/Texto--> 

<!--Consideracao Final-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
        <td width="30" height="40"></td>
        <td width="540" height="40"></td>
        <td width="30" height="40"></td>
    </tr><tr>
    <td width="30"></td>
    <td width="540" align="center" style="font-family: Arial, Verdana, sans-serif; font-size: 15px; line-height: 22px; color: #072a4f; letter-spacing: -0.2px;"><strong>Se você já efetuou o pagamento, pedimos que desconsidere esta mensagem.</strong></td>
    <td width="30"></td>
  </tr>
</table>
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="30"></td>
    <td width="540" height="40"></td>
    <td width="30"></td>
  </tr>
</table>
<!--Consideracao Final--> 

<!--Tulio/Contato-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">
  <tr>
    <td width="20" height="auto"></td>
    <td width="280" height="20"></td>
    <td width="20" height="20"></td>
    <td width="250" height="20"></td>
    <td width="30" height="auto"></td>
  </tr>
  <tr>
    <td width="20"></td>
    <td width="280" align="left">
      <p style="font-family: Arial, verdana, sans-serif; color: #4D9AD6; font-size: 18px; line-height: 24px; margin: 0px; letter-spacing: 0.3px">Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail <a href="mailto:processoseletivo@fgv.br" target="_blank" style="color: #4D9AD6; text-decoration: none;"><strong>processoseletivo@fgv.br</strong></a> ou pelos telefones <strong style="color: #4D9AD6;">(11) 3799-7711</strong> (São Paulo e Grande São Paulo) ou <strong style="color: #4D9AD6;">0800 770 0423</strong> (demais localidades)</p>
    </td>
    <td width="20"></td>
    <td width="250">
      <a href="{URL_WHATSAPP}" target="_blank" style="border: 0;"><img src="{URL_TULIO}" style="display: block; border: 0;" alt="WhatsApp FGV" width="250" height="auto"/></a>
    </td>
    <td width="30"></td>
  </tr>
  <tr>
    <td width="20" height="auto"></td>
    <td width="280" height="20"></td>
    <td width="20" height="20"></td>
    <td width="250" height="20"></td>
    <td width="30" height="auto"></td>
  </tr>
</table>
<!--Tulio/Contato-->

<!--Rodape/Footer-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="600" height="auto"><img src="{URL_FOOTER}" style="display: block; border: 0;" alt="GRADUAÇÃO FGV" width="600" height="auto"></td>
  </tr>
</table>
<!--Rodape/Footer--> 

<!-- INÍCIO BARRA DICOM -->
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="600" height="1" bgcolor="#002d4d"></td></tr>
</table>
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
<!-- FIM BARRA DICOM -->
</body>
</html>'''

def configurar_cliente_openai() -> Optional[openai.OpenAI]:
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            return None
        with open(CAMINHO_CHAVE_OPENAI, 'r') as f:
            api_key = f.read().strip()
        client = openai.OpenAI(api_key=api_key)
        return client
    except Exception as e:
        print(f"[ERRO] OpenAI: {e}")
        return None

def revisar_portugues(client, conteudo: str) -> str:
    system_revisor = """Você é revisor de textos.
SUA TAREFA:
Corrigir apenas erros gramaticais, de concordância e ortografia.
REGRAS ABSOLUTAS — NUNCA VIOLAR:
1. PRESERVE intactos todos os tokens: %%Nome%%, %%Curso%%, %%Escola%%, %%NomeEscola%%, %%Modalidade%%.
2. PRESERVE todas as tags HTML exatamente como estão: <br>, <br><br>, <strong>, </strong>, <em>, </em>.
3. NÃO remova nem comprima as tags <br><br> — elas separam parágrafos e são obrigatórias.
4. NÃO reescreva o texto — corrija apenas erros pontuais.
5. NÃO adicione pontos de exclamação.
Retorne APENAS o texto corrigido, sem explicações."""
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_revisor},
                {"role": "user", "content": f"Revise:\n\n{conteudo}"}
            ],
            temperature=0.0
        )
        return resp.choices[0].message.content.strip()
    except:
        return conteudo

def gerar_conteudo(client, tpl: dict) -> str:
    system = f"""Você é redator da FGV responsável por criar e-mails para o Processo Seletivo de Graduação FGV.

PÚBLICO-ALVO
Jovens que iniciaram a inscrição mas possuem boletos pendentes (vencendo amanhã ou já vencido).
Escreva de forma direta. Sem linguagem rebuscada.

LINGUAGEM
SEM exclamações. NENHUM ponto de exclamação é permitido.
Frases curtas. Máximo de 3 linhas por parágrafo.

FIDELIDADE AO TEMA
Objetivo: {tpl['objetivo']}
Conteúdo obrigatório: {tpl['incluir']}

TAGS DINÂMICAS — REGRA CRÍTICA
Mantenha rigorosamente as tags %%Curso%%, %%Escola%%, %%NomeEscola%% e %%Modalidade%% exatamente como estão.
DESTAQUE com <strong>%%Curso%%</strong> e <strong>%%Modalidade%%</strong> quando citadas.
Exemplo: "Graduação em <strong>%%Curso%%</strong>, modalidade <strong>%%Modalidade%%</strong>"

FORMATAÇÃO — REGRA ABSOLUTA
Devolva APENAS os parágrafos do corpo do email, sem saudação, sem despedida, sem aviso de pagamento.
CADA parágrafo deve ser separado por <br><br>.
Use SOMENTE texto e tags inline: <strong>, <em>, <br>.
NÃO use <p>, <div>, <ul>, <li> ou qualquer tag de bloco.
NÃO inclua botões ou links.

ESTRUTURA EXIGIDA (escreva EXATAMENTE assim, com 2 a 4 parágrafos):

[parágrafo 1]<br><br>[parágrafo 2]<br><br>[parágrafo 3]<br><br>[parágrafo 4 — opcional]

Exemplo de saída correta para Resgate (2 parágrafos):
Perdeu o prazo para finalizar a sua inscrição na Graduação em <strong>%%Curso%%</strong>, modalidade <strong>%%Modalidade%%</strong>? A boa notícia é que você ainda tem uma nova chance de seguir com o processo.<br><br>Ao clicar no botão abaixo, você pode atualizar o boleto e concluir sua inscrição de forma rápida. Aproveite a chance de estudar em uma das instituições mais respeitadas do mundo.

Exemplo de saída correta para Lembrete (4 parágrafos):
Vimos que você iniciou sua inscrição para a Graduação em <strong>%%Curso%%</strong>, modalidade <strong>%%Modalidade%%</strong>, mas o pagamento ainda não foi concluído.<br><br><strong>⚠ Seu boleto vence amanhã.</strong><br><br>Você pode emitir a segunda via do boleto rapidamente pelo botão abaixo. Finalize sua inscrição.<br><br><strong>Faça sua história. Faça FGV.</strong>"""
    
    import time
    for attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": (
                        f"Gere o texto HTML do email para '{tpl['id']}'.\n\n"
                        "REGRA CRÍTICA DE FORMATAÇÃO:\n"
                        "- Retorne EXATAMENTE 2 a 4 parágrafos separados por <br><br>.\n"
                        "- NÃO junte todos os parágrafos em um bloco único.\n"
                        "- NÃO use <p> nem <div>.\n"
                        "- Use SOMENTE <br><br> para separar parágrafos.\n\n"
                        "Formato esperado:\n"
                        "[parágrafo 1]<br><br>[parágrafo 2]<br><br>[parágrafo 3]<br><br>[parágrafo 4 opcional]"
                    )}
                ],
                temperature=0.3
            )
            conteudo = resp.choices[0].message.content.strip()
            
            # Limpezas
            if '```html' in conteudo: conteudo = conteudo.replace('```html', '')
            if '```' in conteudo: conteudo = conteudo.replace('```', '')
            conteudo = conteudo.replace('Olá, %%Nome%%', '').replace('Olá %%Nome%%', '').strip()
            if conteudo.startswith(','): conteudo = conteudo[1:].strip()
            if conteudo.startswith('<br>'): conteudo = conteudo.replace('<br>', '', 1).strip()
            
            conteudo = revisar_portugues(client, conteudo)

            import re

            conteudo = re.sub(r'<p[^>]*>', '', conteudo)
            conteudo = re.sub(r'</p>', '<br><br>', conteudo)
            conteudo = re.sub(r'<div[^>]*>', '', conteudo)
            conteudo = re.sub(r'</div>', '', conteudo)
            conteudo = re.sub(r'(<br\s*/?>){3,}', '<br><br>', conteudo, flags=re.IGNORECASE)

            return conteudo
        except Exception as e:
            print(f"Erro ao gerar conteúdo (tentativa {attempt + 1}/3): {e}")
            time.sleep(2)
    return ""

def main():
    print("=" * 60)
    print("AGENTE EMAIL HTML - VESTIBULAR (BOLETOS)")
    print("=" * 60)
    
    client = configurar_cliente_openai()
    if not client: return
    
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    
    for idx, tpl in enumerate(TEMPLATES):
        tema_id = tpl["id"]
        header_url = URL_HEADERS[idx % len(URL_HEADERS)]
        conteudo = gerar_conteudo(client, tpl)
        if conteudo:
            cta_url = get_cta_url(tema_id.upper())
            html = gerar_html_template(conteudo, tpl["cta_text"], cta_url, header_url=header_url)
            
            # Gera assunto e anexa rodapé padrão SFMC
            html, assunto = processar_html_completo(html, client, tema=tema_id.replace("_", " "))
            print(f"[OK] {tema_id} - Assunto gerado: {assunto}")
            
            # Formatos de saída: GRADUAÇÃO_TODOS_262_27741_RESGATEBOLETO_CADASTRADOS_V0_REGULAR
            nome_arquivo = f"GRADUAÇÃO_TODOS_262_27741_{tema_id.upper()}_CADASTRADOS_V0_REGULAR.html"
            with open(os.path.join(PASTA_SAIDA, nome_arquivo), 'w', encoding='utf-8') as f:
                f.write(html)
            print(f"     Salvo: {nome_arquivo}")

if __name__ == "__main__":
    main()
