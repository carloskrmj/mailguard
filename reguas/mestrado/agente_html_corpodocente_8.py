#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - Corpo Docente & Pesquisa de Alto Impacto
=============================================================

Este script:
1. Lê o arquivo Excel com dados dos cursos
2. Extrai informações sobre corpo docente e produção científica
3. Gera emails HTML destacando a qualidade dos professores e das pesquisas
4. Foca em credibilidade acadêmica, rigor científico e impacto das pesquisas
"""

import os
import re
from datetime import datetime
from typing import Dict, List, Optional

import openai
import pandas as pd
import unicodedata

from mpgc_module import gerar_quadro_mpgc_linhas, is_mpgc_principal, get_url_mpgc_linha
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

PASTA_SAIDA = "HTML_CORPO_DOCENTE"

NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"
EMAIL_CONTATO = "faleconosco@fgv.br"
CAMINHO_EXCEL_CURSOS = "Banco_de_videos_e_thumbs_Mestradao.xlsx"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# HTML template base (placeholders com chaves duplas para não confundir com f-string)
HTML_TEMPLATE = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV - Corpo Docente de Excelência</title>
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
    {{{{CONTEUDO_CORPO_DOCENTE}}}}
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
<a href="https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0" target="_blank" style="border: 0;"><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png" style="display: block; border: 0;" alt="Atendimento FGV" width="150" height="auto"/></a>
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
  <tr><td width="600" height="30"></td></tr>
  <tr><td width="600" height="auto">
<img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/10268_mestrado/DPE/inscricao/images/footer.png" width="600" height="auto" alt="Além de tudo, FGV" style="display: block; border: 0;"/>
</td></tr>
</table>
<!--Barra DICOM 2026-->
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
<!--Barra DICOM 2026-->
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
            return None
        with open(CAMINHO_CHAVE_OPENAI, 'r') as f:
            api_key = f.read().strip()
        client = openai.OpenAI(api_key=api_key)
        client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": "Teste"}], max_tokens=10)
        print("[OK] Cliente OpenAI configurado com sucesso!")
        return client
    except Exception as e:
        print(f"[AVISO] Erro ao configurar OpenAI: {e}")
        return None


def ler_excel_cursos() -> Optional[pd.DataFrame]:
    """Lê o arquivo Excel com dados dos cursos."""
    try:
        if not os.path.exists(CAMINHO_EXCEL_CURSOS):
            print(f"[ERRO] Arquivo Excel não encontrado: {CAMINHO_EXCEL_CURSOS}")
            return None
        df = pd.read_excel(CAMINHO_EXCEL_CURSOS, sheet_name='Programas', engine='openpyxl')
        df['chave_composta'] = df['Nome do Programa'].astype(str) + ' - ' + df['PRAÇA'].astype(str)
        print(f"[OK] {len(df)} cursos carregados")
        return df
    except Exception as e:
        print(f"[ERRO] Erro ao ler Excel: {e}")
        return None


def gerar_secao_botoes(nome_curso: str) -> str:
    """Gera o botão INSCREVA-SE. Para MPGC, retorna o quadro de linhas."""
    nome_curso_str = str(nome_curso) if pd.notna(nome_curso) else ""

    if is_mpgc_principal(nome_curso_str):
        return gerar_quadro_mpgc_linhas()

    url_mpgc_linha = get_url_mpgc_linha(nome_curso_str)
    url = url_mpgc_linha if url_mpgc_linha else "https://mestrado-doutorado.fgv.br/"

    return f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url}" target="_blank" style="text-decoration: none; color: #FFFFFF;">INSCREVA-SE</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>"""


def criar_prompt_corpo_docente(client, txt_curso: str) -> Optional[str]:
    """Gera o conteúdo HTML de Corpo Docente & Pesquisa de Alto Impacto via GPT."""

    SYSTEM_PROMPT = f"""
## PERSONA ##
Você é um especialista em comunicação acadêmica, capaz de traduzir a excelência do corpo docente e das pesquisas em narrativas que inspiram e convencem candidatos.

## CONTEXTUALIZAÇÃO ##
Você receberá informações sobre um curso (Mestrado/Doutorado) da FGV.
Seu objetivo é criar um email HTML de CORPO DOCENTE & PESQUISA DE ALTO IMPACTO que destaque:
- A qualidade, titulação e experiência dos professores
- A relevância e o impacto das pesquisas desenvolvidas
- A conexão entre a produção científica e o desenvolvimento profissional do aluno

## TOM DO EMAIL ##
- ACADÊMICO e INSPIRADOR
- Destaca CREDIBILIDADE e RIGOR CIENTÍFICO
- Foca em como a qualidade docente TRANSFORMA a formação do aluno
- Linguagem que transmite SEGURANÇA e CONFIANÇA na escolha
- NÃO usar linguagem de vendas ("compre", "aproveite", "oferta")
- NÃO mencionar preços ou descontos

## TEMPLATE HTML ##
{HTML_TEMPLATE}

## ESTRUTURA DO CONTEÚDO ##

O conteúdo DEVE ter 3 parágrafos separados por <br><br>:

**Parágrafo 1 - Qualidade do Corpo Docente** (2-4 frases):
- Destacar a excelência, titulação e experiência dos professores
- Mencionar que são pesquisadores ativos com produção científica relevante
- Usar: <font style="color:#002D4B;"><strong>texto</strong></font> para destaques

**Parágrafo 2 - Pesquisa de Alto Impacto** (2-4 frases):
- Destacar as pesquisas desenvolvidas e sua relevância para o mercado e sociedade
- Mostrar como a pesquisa na FGV influencia políticas, negócios e inovação
- Criar senso de que o aluno participará de algo que importa

**Parágrafo 3 - Conexão Docente-Aluno e Desenvolvimento** (2-4 frases):
- Mostrar como a proximidade com esses professores-pesquisadores impacta o aluno
- Destacar oportunidades de coautoria, orientação e desenvolvimento acadêmico
- Convite elegante para ingressar (sem pressão de venda)

## REGRAS CRÍTICAS ##
1. OBRIGATÓRIO: Tom ACADÊMICO e INSPIRADOR
2. OBRIGATÓRIO: Usar <br><br> entre CADA parágrafo
3. OBRIGATÓRIO: Cada parágrafo com 2-4 frases
4. OBRIGATÓRIO: Destaques com <font style="color:#002D4B;"><strong>texto</strong></font>
5. PROIBIDO: Linguagem de vendas ou urgência
6. PROIBIDO: Travessões (–) ou hífens longos. Use vírgulas, pontos ou conectivos naturais
7. PROIBIDO: Mais de 3 parágrafos

## REGRAS PARA TÍTULO ##
O título DEVE:
- Ser ACADÊMICO e INSPIRADOR, máximo 10 palavras
- Exemplos:
  - "Aprenda com Quem Define o Conhecimento"
  - "Pesquisa que Transforma: Conheça Nosso Corpo Docente"
  - "Professores que São Referência no Que Ensinam"

## IMPORTANTE SOBRE O RETORNO ##
Retorne o HTML COMPLETO, substituindo:
- {{{{TITULO_CURSO}}}}: Título acadêmico e inspirador (máx. 10 palavras)
- {{{{CONTEUDO_CORPO_DOCENTE}}}}: 3 parágrafos separados por <br><br>
- {{{{SECAO_BOTOES}}}}: Será substituído automaticamente pelo sistema

## VALIDAÇÕES FINAIS ##
Antes de retornar, verifique:
✓ Tom ACADÊMICO e INSPIRADOR, sem linguagem de vendas
✓ 3 parágrafos separados por <br><br>
✓ Cada parágrafo com 2-4 frases
✓ Destaques com <font style="color:#002D4B;"><strong>texto</strong></font>
✓ ZERO travessões (–) no texto
"""

    user_message = f"Texto do curso para análise:\n\n{txt_curso}"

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

        if not response_text.lower().startswith('<!doctype html>'):
            if '```html' in response_text:
                response_text = response_text.split('```html')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()

        return response_text
    except Exception as e:
        print(f"[ERRO] {e}")
        return None


def processar_curso(client, nome_curso: str, dados_curso) -> Optional[str]:
    """Processa um curso e gera o HTML de Corpo Docente."""
    texto_curso = ' '.join(str(val) for val in dados_curso.values if pd.notna(val))

    print("[INFO] Gerando conteúdo de Corpo Docente & Pesquisa...")
    email_html = criar_prompt_corpo_docente(client, texto_curso)
    if not email_html:
        return None

    secao_botoes = gerar_secao_botoes(nome_curso)

    if '{{SECAO_BOTOES}}' in email_html:
        email_html = email_html.replace('{{SECAO_BOTOES}}', secao_botoes)
        print("[OK] Seção de botões substituída com sucesso")
    else:
        marcador = '<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">'
        if marcador in email_html:
            email_html = email_html.replace(marcador, secao_botoes + '\n' + marcador)
        else:
            email_html = email_html.replace('</body>', secao_botoes + '\n</body>')
        print("[AVISO] Botões inseridos manualmente (variável não encontrada)")

    return email_html


def main():
    """Função principal."""
    print("=" * 80)
    print("AGENTE EMAIL HTML - CORPO DOCENTE & PESQUISA DE ALTO IMPACTO")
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

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída: {PASTA_SAIDA}")
    print()

    total = len(df_cursos)
    processados = 0
    erros = 0

    for idx, row in df_cursos.iterrows():
        nome_curso = row.get('Nome do Programa', None)
        praca = row.get('PRAÇA', '')

        if pd.isna(nome_curso) or str(nome_curso).strip() == '' or str(nome_curso).strip().lower() == 'nan':
            print(f"[AVISO] Linha {idx + 1}: Nome de curso vazio. Pulando...")
            continue

        nome_curso = str(nome_curso).strip()
        praca = str(praca).strip() if pd.notna(praca) else ''

        nome_seguro = re.sub(r'[\\/:*?"<>|]', '-', nome_curso)
        praca_segura = re.sub(r'[\\/:*?"<>|]', '-', praca)
        nome_arquivo = f"{PASTA_SAIDA}/CORPO_DOCENTE_{praca_segura}_{nome_seguro}.html"

        print("=" * 80)
        print(f"[{idx + 1}/{total}] Processando: {nome_curso}")
        print("=" * 80)

        email_html = processar_curso(client, nome_curso, row)

        if email_html:
            email_html, _assunto = processar_html_completo(email_html, client, tema=nome_curso)
            print(f"[OK] Assunto: {_assunto}")
            try:
                with open(nome_arquivo, 'w', encoding='utf-8') as f:
                    f.write(email_html)
                print(f"[OK] Salvo: {nome_arquivo}")
                processados += 1
            except Exception as e:
                print(f"[ERRO] Falha ao salvar: {e}")
                erros += 1
        else:
            print(f"[ERRO] Falha ao gerar HTML para: {nome_curso}")
            erros += 1

    print()
    print("=" * 80)
    print(f"CONCLUÍDO | Processados: {processados} | Erros: {erros} | Total: {total}")
    print(f"Pasta de saída: {PASTA_SAIDA}")
    print("=" * 80)


if __name__ == "__main__":
    main()
