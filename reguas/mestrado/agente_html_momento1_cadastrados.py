#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - MOMENTO 1 CADASTRADOS
==========================================
Gera emails HTML para MOMENTO 1 - Cadastrados com CTA "FINALIZE SUA INSCRIÇÃO"
Usa campos dinâmicos do Salesforce MC (%%campo%%)
"""

import os
from typing import Dict, Optional
import openai
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================
PASTA_SAIDA = "HTML_MOMENTO1_CADASTRADOS"
# Link dinâmico: %%Sigla%% é substituído automaticamente pelo Salesforce MC
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/%%Sigla%%.png"
EMAIL_CONTATO = "faleconosco@fgv.br"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# ============================================================
# CAMPOS DINÂMICOS SFMC (usar LITERALMENTE no conteúdo gerado)
# ============================================================
CAMPO_NOME        = "%%Nome%%"          # Primeiro nome do candidato
CAMPO_PROGRAMA    = "%%Programa%%"      # Tipo do programa (Ex: Mestrado Profissional)
CAMPO_CURSO       = "%%Curso%%"         # Nome do curso (Ex: Administração Pública)
CAMPO_ESCOLA      = "%%Escola%%"        # Sigla da escola (Ex: EAESP)
CAMPO_NOME_ESCOLA = "%%NomeEscola%%"    # Nome por extenso (Ex: Escola de Adm. de SP)
CAMPO_SIGLA       = "%%Sigla%%"         # Sigla do processo (Ex: MPA) - usada nos links
CAMPO_NOME_CURSO  = f"{CAMPO_PROGRAMA} em {CAMPO_CURSO}"  # sequência completa

# Instrução de campos para o prompt (referência rápida)
CAMPOS_SFMC_DOC = """
CAMPOS DINÂMICOS DISPONÍVEIS (use-os LITERALMENTE, incluindo os %%):
- %%Nome%%       → Primeiro nome do candidato
- %%Programa%%   → Tipo do programa (Ex: Mestrado Profissional, Doutorado)
- %%Curso%%      → Nome do curso (Ex: Administração Pública)
- %%Escola%%     → Sigla da escola (Ex: EAESP, EBAPE)
- %%NomeEscola%% → Nome por extenso da escola
- %%Sigla%%      → Sigla do processo seletivo (Ex: MPA, MPGC)
EXEMPLO CORRETO: "Olá, %%Nome%%, seu %%Programa%% em %%Curso%% da FGV %%Escola%% aguarda."
"""

# URL padrão do CTA para Cadastrados (Momento 1)
CTA_URL = (
    "https://processoseletivo.fgv.br/ACOMPANHAMENTO/%%SIGLA%%"
    "?utm_source=salesforce&utm_medium=email"
    "&utm_campaign=br_mestrado-unificado_%%SIGLA%%"
    "&utm_content={tema}"
)
CTA_ALIAS = "Clique_%%Sigla%%"
CTA_CADASTRADOS = "Finalize sua inscrição"

# Escolas FGV com seus sites específicos
ESCOLAS_FGV = [
    {"sigla": "EAESP", "nome": "FGV EAESP", "site": "https://eaesp.fgv.br/porque-eaesp"},
    {"sigla": "EESP", "nome": "FGV EESP", "site": "https://eesp.fgv.br/escola-de-economia-de-sao-paulo"},
    {"sigla": "DIREITO_SP", "nome": "FGV Direito SP", "site": "https://direitosp.fgv.br/escola"},
    {"sigla": "RI", "nome": "FGV RI", "site": "https://ri.fgv.br/relacoes-internacionais-na-fgv"},
    {"sigla": "EPPGE", "nome": "FGV EPPGE", "site": "https://eppge.fgv.br/escola"},
    {"sigla": "EBAPE", "nome": "FGV EBAPE", "site": "https://ebape.fgv.br/escola"},
    {"sigla": "EPGE", "nome": "FGV EPGE", "site": "https://epge.fgv.br/pt/escola/avaliacoes-e-rankings"},
    {"sigla": "DIREITO_RIO", "nome": "FGV Direito Rio", "site": "https://direitorio.fgv.br/escola"},
    {"sigla": "EMAp", "nome": "FGV EMAp", "site": "https://emap.fgv.br/escola#apresentacao"},
    {"sigla": "CPDOC", "nome": "FGV CPDOC", "site": "https://cpdoc.fgv.br/sobre"},
    {"sigla": "COMUNICACAO_RIO", "nome": "FGV Comunicação Rio", "site": "https://comunicacao.fgv.br/escola"},
]

TEMPLATES = ["conclua_inscricao", "reforco_marca", "excelencia", "encantamento", "approach", "chamada"]

# ============================================================================
# HTML TEMPLATE
# ============================================================================
def gerar_html_template(titulo: str, conteudo: str) -> str:
    return f'''<!doctype html>
<html>
<head><meta charset="utf-8"><title>FGV - {titulo}</title></head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td><img src="{NOVA_URL_HEADER}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="50"></td>
    <td width="500"><p style="font-family: Arial, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0; line-height: 21px;">
    <strong style="color: #002D4B; font-size: 18px;">{titulo}</strong><br><br>
    Olá, {CAMPO_NOME},<br><br>{conteudo}</p></td>
    <td width="50"></td>
  </tr>
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="150"></td>
    <td width="300" height="45" bgcolor="#002D4D"><p style="font-family: Arial, sans-serif; font-size: 16px; line-height: 45px; margin: 0; text-align: center;">
    <strong><a href="{{cta_url}}" alias="{CTA_ALIAS}" target="_blank" style="text-decoration: none; color: #FFFFFF;">{CTA_CADASTRADOS}</a></strong></p></td>
    <td width="150"></td>
  </tr>
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50"></td><td width="500" height="1" bgcolor="#002D4D"></td><td width="50"></td></tr>
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">
<tr><td width="50" height="20"></td><td width="320"></td><td width="30"></td><td width="150"></td><td width="50"></td></tr>
<tr>
  <td width="50"></td>
  <td width="300" align="left"><p style="font-family: Arial, sans-serif; color: #003a78; font-size: 16px; line-height: 23px; margin: 0;">
  Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail <a href="mailto:{EMAIL_CONTATO}" style="color: #002d4b;"><strong>{EMAIL_CONTATO}</strong></a> ou pelo telefone <strong style="color: #002d4b;">0800-334-4444</strong></p></td>
  <td width="50"></td>
  <td width="150"><a href="https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0" target="_blank"><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png" width="150" height="auto" style="display: block; border: 0;"/></a></td>
  <td width="50"></td>
</tr>
<tr><td width="50" height="20"></td><td width="320"></td><td width="30"></td><td width="150"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td height="30"></td></tr>
  <tr><td><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/10268_mestrado/DPE/inscricao/images/footer.png" width="600" height="auto" style="display: block; border: 0;"/></td></tr>
</table>
<table width="600" height="53" border="0" cellpadding="0" cellspacing="0" align="center" bgcolor="#ffffff">
  <tr>
    <td><a href="https://portal.fgv.br/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_01.png" width="363" height="53" style="display:block; border:0px"></a></td>
    <td><a href="https://www.linkedin.com/company/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_02.png" width="42" height="53" style="display:block; border:0px"></a></td>
    <td><a href="https://www.facebook.com/FGV/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_03.png" width="26" height="53" style="display:block; border:0px"></a></td>
    <td><a href="https://www.instagram.com/FGV.OFICIAL/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_04.png" width="27" height="53" style="display:block; border:0px"></a></td>
    <td><a href="https://twitter.com/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_05.png" width="26" height="53" style="display:block; border:0px"></a></td>
    <td><a href="https://www.tiktok.com/@fgv.oficial" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_06.png" width="26" height="53" style="display:block; border:0px"></a></td>
    <td><a href="https://www.youtube.com/fgv" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_07.png" width="27" height="53" style="display:block; border:0px"></a></td>
    <td width="30"></td>
  </tr>
</table>
</body>
</html>'''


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


def revisar_portugues(client, conteudo: str) -> str:
    """Revisa o texto gerado para corrigir erros de português (concordância, ortografia, gramática).
    Preserva tokens %%campo%% e tags HTML intactos."""
    system_revisor = """Você é um revisor de textos especialista em português do Brasil.
Sua ÚNICA tarefa é corrigir erros gramaticais, de concordância (gênero, número, verbal),
ortografia e pontuação no texto recebido.

REGRAS ABSOLUTAS:
1. PRESERVAR todos os tokens entre %% (ex: %%Nome%%, %%Programa%%, %%Curso%%, %%Escola%%,
   %%NomeEscola%%, %%Sigla%%, %%DataFinalEmail%%). NÃO altere, remova ou substitua nenhum deles.
2. PRESERVAR todas as tags HTML exatamente como estão (<br><br>, <strong>, <font>, etc.).
3. NÃO reescrever o texto. Apenas corrigir erros.
4. NÃO alterar o tom, o estilo ou a estrutura do texto.
5. NÃO adicionar pontos de exclamação.
6. NÃO adicionar saudações, despedidas ou qualquer conteúdo novo.
7. Manter a mesma quantidade de parágrafos e separadores <br><br>.

ATENÇÃO ESPECIAL — CONCORDÂNCIA COM CAMPOS DINÂMICOS:
- %%Programa%% pode ser "Mestrado", "Doutorado", "Mestrado Profissional" (MASCULINO).
- %%Curso%% pode ser qualquer nome de curso.
- Ao se referir à INSCRIÇÃO ou ao CADASTRO do candidato, use concordância FEMININA para "inscrição"
  e MASCULINA para "cadastro". Ex: "Sua inscrição está pendente" / "Seu cadastro está pendente".
- Ao se referir ao PROGRAMA (%%Programa%%), trate como MASCULINO.
  Ex: "Seu %%Programa%% em %%Curso%%" (correto) / "Sua %%Programa%% em %%Curso%%" (ERRADO).
- Ao usar "o" ou "a" antes de %%Programa%%, use "o" (masculino).
- Ao se referir a "FGV %%Escola%%" como sujeito, trate como feminina ("a FGV %%Escola%%").

Retorne APENAS o texto corrigido, sem explicações, comentários ou formatação extra."""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_revisor},
                {"role": "user", "content": f"Revise o texto abaixo:\n\n{conteudo}"}
            ],
            temperature=0.1, max_tokens=800
        )
        revisado = resp.choices[0].message.content.strip()
        if '```' in revisado:
            revisado = revisado.split('```')[1].split('```')[0].replace('html', '').strip()
        # Validar que os tokens SFMC não foram removidos
        tokens_obrigatorios = ['%%']
        if '%%' in conteudo and '%%' not in revisado:
            print("[AVISO] Revisão removeu tokens SFMC. Usando conteúdo original.")
            return conteudo
        print("[OK] Revisão linguística concluída.")
        return revisado
    except Exception as e:
        print(f"[AVISO] Falha na revisão linguística: {e}. Usando conteúdo original.")
        return conteudo


def gerar_conteudo(client, template_id: str, escola: Dict = None) -> Optional[str]:
    contexto = (
        "O lead ACABOU DE SE CADASTRAR mas ainda não finalizou a inscrição. "
        "Estamos nos primeiros 20 dias — é o momento de maior impulso do candidato. "
        "O objetivo é aproveitar essa energia para converter. Seja direto e objetivo."
    )

    if escola:
        site_escola = escola.get('site', '')
        prompt = (
            f"Email curto e direto sobre os diferenciais da {escola['nome']} "
            f"para candidatos ao {CAMPO_NOME_CURSO} que acabaram de se cadastrar. "
            f"Referências do site: {site_escola}. "
            f"2 parágrafos curtos com <br><br>. Cada parágrafo com NO MÁXIMO 3 linhas. Foco nos diferenciais concretos."
        )
        titulo = f"Diferencial {escola['nome']}"
    else:
        prompts = {
            "conclua_inscricao": f"Email direto reconhecendo o cadastro iniciado e convidando a finalizar. Sem rodeios. 2 parágrafos curtos de no máximo 3 linhas cada.",
            "reforco_marca": f"Email curto reforçando a marca FGV como diferencial competitivo para quem acabou de se cadastrar. 2 parágrafos de no máximo 3 linhas cada.",
            "excelencia": f"Email curto sobre o padrão acadêmico e corpo docente da FGV. Direto ao ponto. 2 parágrafos de no máximo 3 linhas cada.",
            "encantamento": f"Email curto sobre a rede de contatos e comunidade FGV. Objetivo e prático. 2 parágrafos de no máximo 3 linhas cada.",
            "approach": f"Email curto e consultivo sobre os benefícios concretos do programa. Direto. 2 parágrafos de no máximo 3 linhas cada.",
            "chamada": f"Email curto oferecendo suporte para finalizar a inscrição. Acolhedor e objetivo. 2 parágrafos de no máximo 3 linhas cada."
        }
        prompt = prompts.get(template_id, "")
        titulo = template_id.replace("_", " ").title()

    system = f"""Você é redator de email marketing da FGV. {contexto}

{CAMPOS_SFMC_DOC}

REGRAS ABSOLUTAS SOBRE OS CAMPOS DINÂMICOS:
1. NUNCA substitua %%Programa%%, %%Curso%%, %%Escola%%, %%NomeEscola%%, %%Nome%%, %%Sigla%% por texto real.
2. SEMPRE escreva esses tokens EXATAMENTE como estão, com os %% duplos.
3. Incorreto: "Mestrado Profissional em Administração" → Correto: "%%Programa%% em %%Curso%%"
4. Incorreto: "FGV EAESP" → Correto: "FGV %%Escola%%" ou "%%NomeEscola%%"
5. O sistema de CRM irá substituir esses campos automaticamente para cada destinatário.

REGRA CRÍTICA — SIGLAS DE ESCOLA (TOLERÂNCIA ZERO):
- JAMAIS escreva o nome de qualquer escola por extenso ou sua sigla literalmente no texto.
- Use SEMPRE os campos dinâmicos: %%Escola%% (sigla) ou %%NomeEscola%% (nome por extenso).
- ATENÇÃO ESPECIAL: EPGE e EPPGE são escolas DIFERENTES. NUNCA as confunda.
  • %%Escola%% = EPGE → FGV EPGE (Escola de Pós-Graduação em Economia)
  • %%Escola%% = EPPGE → FGV EPPGE (Escola de Políticas Públicas e Governo)
  • A sigla correta virá sempre do campo %%Escola%% ou %%Sigla%% — confie no campo, nunca invente.

REGRA OBRIGATÓRIA — NEGRITO PARA NOME/SIGLA DA ESCOLA:
- Toda menção ao nome ou sigla da escola DEVE estar em negrito azul FGV.
- Use exatamente: <font style="color:#002D4B;"><strong>%%NomeEscola%%</strong></font> ou <font style="color:#002D4B;"><strong>FGV %%Escola%%</strong></font>
- Nunca mencione a escola sem o negrito azul.

REGRA OBRIGATÓRIA — NEGRITO PARA NOME DO CURSO:
- Toda menção ao nome do curso DEVE estar em negrito azul FGV.
- Use exatamente: <font style="color:#002D4B;"><strong>%%Programa%% em %%Curso%%</strong></font>
- Nunca mencione o curso sem o negrito azul.

REGRA CRÍTICA — CONCORDÂNCIA DE GÊNERO COM CAMPOS DINÂMICOS:
- %%Programa%% será substituído por um substantivo MASCULINO (Mestrado, Doutorado, etc.).
- Sempre use artigos e adjetivos MASCULINOS ao se referir ao programa: "Seu %%Programa%%", "o %%Programa%%".
- "Inscrição" é FEMININA: "Sua inscrição", "a inscrição".
- "Cadastro" é MASCULINO: "Seu cadastro", "o cadastro".
- NUNCA misture gêneros. Ex: "Sua %%Programa%%" está ERRADO. O correto é "Seu %%Programa%%".

PROIBIÇÕES ABSOLUTAS:
- ZERO pontos de exclamação. Nenhum. Em hipótese alguma.
- NUNCA usar frases como: "não perca essa oportunidade", "garanta sua vaga",
  "última chance", "não deixe passar", "aproveite agora", "corra", "é agora ou nunca".
- NÃO use travessões (–) ou traços (—). Use pontos finais.
- NUNCA mencionar equipes específicas como "equipe de admissões", "secretaria acadêmica",
  "coordenação da escola", "equipe da %%NomeEscola%%", "time de admissões" ou similares.
  O template já possui um banner de contato (Contact Center) logo abaixo do texto.
  Se precisar mencionar suporte/contato, use frases genéricas como:
  "entre em contato conosco pelos canais abaixo", "estamos à disposição através dos canais abaixo",
  "conte com nosso suporte pelos canais indicados abaixo".
  NUNCA direcione para uma equipe ou departamento específico de uma escola.

FORMATO DO CONTEÚDO:
- NÃO inclua saudação inicial (sem "Olá", "Prezado", etc). A saudação já existe no template.
- NÃO inclua botões, links ou CTAs no texto (já há botão separado no template).
- NÃO inclua despedidas ou assinaturas.
- Escreva EXATAMENTE 2 parágrafos curtos, cada um com 2 a 3 frases no máximo.
- REGRA CRÍTICA DE COMPRIMENTO: cada parágrafo deve ter NO MÁXIMO 3 LINHAS. Se ultrapassar 3 linhas, reescreva de forma mais concisa. Nenhum parágrafo pode ter 4 ou mais linhas.
- SEPARE os parágrafos com <br><br> entre eles.
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques importantes.
- Tom: direto, objetivo e profissional. Poucas palavras, máximo impacto.
- CONTEXTO M1: o lead acabou de se cadastrar. Aproveite o impulso — seja conciso.
Formato esperado: Parágrafo1<br><br>Parágrafo2"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            temperature=0.4, max_tokens=800
        )
        conteudo = resp.choices[0].message.content.strip()
        if '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].replace('html', '').strip()

        # Remover possíveis saudações que ainda possam vir
        conteudo = conteudo.replace('Olá,', '').replace('Prezado(a)', '').replace('Prezado', '').replace('Prezada', '')
        conteudo = conteudo.replace(' – ', '. ').replace(' — ', '. ').strip()

        # Garantir que os parágrafos estejam bem separados
        # Se não houver <br><br>, tentar detectar quebras de linha e converter
        if '<br><br>' not in conteudo and '\n\n' in conteudo:
            conteudo = conteudo.replace('\n\n', '<br><br>')
        elif '<br><br>' not in conteudo and '\n' in conteudo:
            conteudo = conteudo.replace('\n', '<br><br>')

        # Etapa de revisão linguística obrigatória
        conteudo = revisar_portugues(client, conteudo)

        return conteudo
    except Exception as e:
        print(f"[ERRO] {e}")
        return None


def main():
    print("=" * 60)
    print("AGENTE EMAIL HTML - MOMENTO 1 CADASTRADOS")
    print("=" * 60)
    
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] OpenAI não configurado.")
        return
    
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    gerados = 0
    
    # Templates genéricos com títulos específicos
    titulos_templates = {
        "conclua_inscricao": f"Sua inscrição no {CAMPO_NOME_CURSO} está pendente",
        "reforco_marca": f"FGV: referência que faz diferença no {CAMPO_NOME_CURSO}",
        "excelencia": f"Excelência acadêmica no {CAMPO_NOME_CURSO}",
        "encantamento": f"A comunidade FGV no {CAMPO_NOME_CURSO}",
        "approach": f"Próximos passos para o {CAMPO_NOME_CURSO}",
        "chamada": f"Suporte disponível para sua inscrição no {CAMPO_NOME_CURSO}"
    }

    for t in TEMPLATES:
        print(f"[INFO] Gerando: {t}")
        conteudo = gerar_conteudo(client, t)
        if conteudo:
            titulo = titulos_templates.get(t, f"Finalize sua inscrição no {CAMPO_NOME_CURSO}")
            cta_url_final = CTA_URL.format(tema=t.replace("_", "-"))
            html = gerar_html_template(titulo, conteudo).replace("{cta_url}", cta_url_final)
            html, _assunto = processar_html_completo(html, client, tema=t)
            print(f"[OK] Assunto: {_assunto}")
            # Taxonomia: MU_M1-Todos_2026_26331_DESCRICAO-CONTEUDO_Cadastrados_V0_Regular
            nome_arquivo = f"MU_M1-Todos_2026_26331_{t.replace('_', '-').upper()}_Cadastrados_V0_Regular.html"
            with open(f"{PASTA_SAIDA}/{nome_arquivo}", 'w', encoding='utf-8') as f:
                f.write(html)
            gerados += 1
            print(f"[OK] Salvo: {nome_arquivo}")

    # Templates por escola
    for escola in ESCOLAS_FGV:
        print(f"[INFO] Gerando: Diferencial {escola['nome']}")
        conteudo = gerar_conteudo(client, "diferencial", escola)
        if conteudo:
            titulo = f"Por que a {escola['nome']} é a escolha certa"
            cta_url_final = CTA_URL.format(tema="diferencial")
            html = gerar_html_template(titulo, conteudo).replace("{cta_url}", cta_url_final)
            html, _assunto = processar_html_completo(html, client, tema=escola['nome'])
            print(f"[OK] Assunto: {_assunto}")
            # Taxonomia: MU_M1-Todos_2026_26331_DIFERENCIAL-ESCOLA_Cadastrados_V0_Regular
            nome_arquivo = f"MU_M1-Todos_2026_26331_DIFERENCIAL-{escola['sigla']}_Cadastrados_V0_Regular.html"
            with open(f"{PASTA_SAIDA}/{nome_arquivo}", 'w', encoding='utf-8') as f:
                f.write(html)
            gerados += 1
            print(f"[OK] Salvo: {nome_arquivo}")
    
    print(f"\n[CONCLUÍDO] {gerados} templates gerados em {PASTA_SAIDA}")


if __name__ == "__main__":
    main()
