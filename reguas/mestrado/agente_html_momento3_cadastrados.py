#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - MOMENTO 3 CADASTRADOS
==========================================
Gera emails HTML de URGÊNCIA para MOMENTO 3 - Cadastrados.
CTA: "FINALIZE SUA INSCRIÇÃO"
Templates de conversão com urgência crescente.
Usa campos dinâmicos do Salesforce MC (%%campo%%)
"""

import os
from typing import Dict, Optional, List
import openai
import pandas as pd
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================
PASTA_SAIDA = "HTML_MOMENTO3_CADASTRADOS"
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
CAMPO_NOME_ESCOLA = "%%NomeEscola%%"    # Nome por extenso da escola
CAMPO_SIGLA       = "%%Sigla%%"         # Sigla do processo (Ex: MPA) - usada nos links
CAMPO_DATA_LIMITE = "%%DataFinalEmail%%" # Data final das inscrições
CAMPO_NOME_CURSO  = f"{CAMPO_PROGRAMA} em {CAMPO_CURSO}"  # sequência completa

# Instrução de campos para o prompt (referência rápida)
CAMPOS_SFMC_DOC = """
CAMPOS DINÂMICOS DISPONÍVEIS (use-os LITERALMENTE, incluindo os %%):
- %%Nome%%          → Primeiro nome do candidato
- %%Programa%%      → Tipo do programa (Ex: Mestrado Profissional, Doutorado)
- %%Curso%%         → Nome do curso (Ex: Administração Pública)
- %%Escola%%        → Sigla da escola (Ex: EAESP, EBAPE)
- %%NomeEscola%%    → Nome por extenso da escola
- %%Sigla%%         → Sigla do processo seletivo (Ex: MPA, MPGC)
- %%DataFinalEmail%% → Data final das inscrições (usar em peças de urgência)
EXEMPLO CORRETO: "%%Nome%%, seu %%Programa%% em %%Curso%% da FGV %%Escola%% encerra em %%DataFinalEmail%%."
"""

# URL padrão do CTA para Cadastrados (Momento 3)
CTA_URL = (
    "https://processoseletivo.fgv.br/ACOMPANHAMENTO/%%SIGLA%%"
    "?utm_source=salesforce&utm_medium=email"
    "&utm_campaign=br_mestrado-unificado_%%SIGLA%%"
    "&utm_content={tema}"
)
CTA_ALIAS = "Clique_%%Sigla%%"
CTA_CADASTRADOS = "Finalize sua inscrição"

# Arquivo Excel com dados das escolas
ARQUIVO_ESCOLAS = "Banco_de_videos_e_thumbs_Mestradao.xlsx"
ABA_ESCOLAS = "Escolas"

# Templates do Momento 3 Cadastrados - Urgência + Finalizar Inscrição
TEMPLATES_M3 = [
    {"id": "ultimas_semanas", "nome": "Últimas Semanas", "urgencia": "baixa"},
    {"id": "seu_futuro", "nome": "Seu Futuro na FGV", "urgencia": "baixa"},
    {"id": "sua_chance", "nome": "Sua Chance", "urgencia": "media"},
    {"id": "ultima_semana", "nome": "Última Semana", "urgencia": "media"},
    {"id": "ultimos_dias", "nome": "Últimos Dias", "urgencia": "alta"},
    {"id": "ultimo_dia", "nome": "Último Dia", "urgencia": "maxima"},
    {"id": "approach", "nome": "Approach de Vendas", "urgencia": "alta"},
    {"id": "chamada", "nome": "Chamada para Atendimento", "urgencia": "media"},
]


# ============================================================================
# HTML TEMPLATE
# ============================================================================
def gerar_html_template(titulo: str, conteudo: str, urgencia: str = "media") -> str:
    # Cor padrão do botão sempre azul FGV
    cor_botao = "#002D4D"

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
    <td width="300" height="45" bgcolor="{cor_botao}"><p style="font-family: Arial, sans-serif; font-size: 16px; line-height: 45px; margin: 0; text-align: center;">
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


def carregar_escolas() -> List[Dict]:
    """Carrega dados das escolas do arquivo Excel."""
    try:
        if not os.path.exists(ARQUIVO_ESCOLAS):
            print(f"[AVISO] Arquivo {ARQUIVO_ESCOLAS} não encontrado. Usando dados padrão.")
            return []

        df = pd.read_excel(ARQUIVO_ESCOLAS, sheet_name=ABA_ESCOLAS)
        escolas = []

        # Mapear nomes para siglas
        mapeamento_siglas = {
            "FGV EAESP": "EAESP",
            "FGV RI": "RI",
            "FGV EESP": "EESP",
            "FGV DIREITO SP": "DIREITO_SP",
            "FGV DIREITO RIO": "DIREITO_RIO",
            "FGV EBAPE": "EBAPE",
            "FGV EPGE": "EPGE",
            "FGV EPPGE": "EPPGE",
            "FGV EMAp": "EMAp",
            "FGV CPDOC": "CPDOC",
            "FGV Comunicação Rio": "COMUNICACAO_RIO"
        }

        for _, row in df.iterrows():
            nome = row['Escolas'].strip()
            site = row['Fonte'].strip()
            sigla = mapeamento_siglas.get(nome, nome.replace("FGV ", "").replace(" ", "_").upper())

            escolas.append({
                "sigla": sigla,
                "nome": nome,
                "site": site
            })

        print(f"[OK] {len(escolas)} escolas carregadas do Excel!")
        return escolas
    except Exception as e:
        print(f"[ERRO] Ao carregar escolas do Excel: {e}")
        return []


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


def gerar_conteudo(client, template: Dict, escola: Dict = None) -> Optional[str]:
    contexto_cadastrado = (
        "O candidato já iniciou seu cadastro no processo seletivo mas ainda não o finalizou. "
        "O objetivo é informá-lo sobre a etapa pendente de forma institucional, "
        "convidando-o a concluir a inscrição com linguagem respeitosa e acadêmica."
    )

    prompts_templates = {
        "ultimas_semanas": (
            f"Email informando que o período de inscrições para o {CAMPO_NOME_CURSO} está em fase "
            f"final. Tom institucional e acadêmico. Informar o prazo de forma neutra. "
            f"Valorizar a tradição e excelência da FGV. Convidar o candidato a concluir "
            f"sua inscrição de forma sutil e respeitosa. "
            f"Use referências de https://mestrado-doutorado.fgv.br/ sobre qualidade e tradição FGV."
        ),
        "seu_futuro": (
            f"Email sobre desenvolvimento profissional e acadêmico para o {CAMPO_NOME_CURSO}. "
            f"Destacar como o programa contribui para a trajetória do candidato. "
            f"Tom inspirador e institucional. Mencionar que o candidato já deu o primeiro "
            f"passo ao iniciar seu cadastro e que a FGV está à disposição para orientá-lo. "
            f"Use referências de https://mestrado-doutorado.fgv.br/ sobre transformação de carreira."
        ),
        "sua_chance": (
            f"Email institucional destacando os diferenciais do {CAMPO_NOME_CURSO}. "
            f"Reforçar a relevância acadêmica do programa para a carreira do candidato. "
            f"Mencionar que o cadastro já foi iniciado e orientar sobre os próximos passos. "
            f"Tom sóbrio e informativo. "
            f"Use referências de https://mestrado-doutorado.fgv.br/ sobre diferenciais FGV."
        ),
        "ultima_semana": (
            f"Email informando que o prazo de inscrição para o {CAMPO_NOME_CURSO} se encerrará "
            f"em breve. Comunicar o prazo de forma neutra e objetiva, sem linguagem alarmista. "
            f"Orientar o candidato sobre como acessar e concluir sua inscrição. "
            f"Encerrar com disponibilidade para dúvidas. "
            f"Use referências de https://mestrado-doutorado.fgv.br/."
        ),
        "ultimos_dias": (
            f"Email informando que restam poucos dias para o encerramento das inscrições "
            f"do {CAMPO_NOME_CURSO}. Mencionar a data {CAMPO_DATA_LIMITE} de forma factual e neutra. "
            f"Tom informativo e respeitoso. Orientar o candidato sobre os próximos passos. "
            f"Não utilizar linguagem de escârcidade nem verbos imperativos diretos."
        ),
        "ultimo_dia": (
            f"Email comunicando que a data de encerramento das inscrições do {CAMPO_NOME_CURSO} "
            f"é {CAMPO_DATA_LIMITE}. Tom institucional e objetivo. Informar o prazo de forma "
            f"factual. Orientar sobre como acessar o formulário de inscrição. "
            f"Encerrar de forma cordial e disponibilizável para dúvidas."
        ),
        "approach": (
            f"Email de contato consultivo para o candidato que iniciou inscrição no {CAMPO_NOME_CURSO}. "
            f"Destacar os benefícios concretos do programa de forma institucional. "
            f"Oferecer orientação sobre o processo e disponibilidade para esclarecer dúvidas. "
            f"Use referências de https://mestrado-doutorado.fgv.br/ sobre benefícios concretos."
        ),
        "chamada": (
            f"Email oferecendo suporte ao candidato para concluir sua inscrição no {CAMPO_NOME_CURSO}. "
            f"Tom acolhedor e consultivo. Informar os canais de atendimento disponíveis. "
            f"Reforçar que a equipe da FGV está disponível para orientá-lo."
        ),
    }

    if escola:
        site_escola = escola.get('site', '')
        prompt = (
            f"Email curto e direto sobre os diferenciais da {escola['nome']} "
            f"para candidatos ao {CAMPO_NOME_CURSO} com inscrição pendente. "
            f"Referências do site: {site_escola}. "
            f"2 parágrafos curtos com <br><br>. Cada parágrafo com NO MÁXIMO 3 linhas. Foco nos diferenciais concretos."
        )
        urgencia = "institucional"
    else:
        template_id = template.get("id", "")
        prompt = prompts_templates.get(template_id, "")
        urgencia = template.get("urgencia", "media")

    niveis = {
        "baixa":         "Tom informativo e acolhedor. Valorizar o passo já dado pelo candidato.",
        "media":         "Tom institucional e objetivo. Informar sobre a etapa pendente.",
        "alta":          "Tom informativo com ênfase no prazo. Comunicar de forma factual e respeitosa.",
        "maxima":        "Tom factual sobre encerramento do prazo. Sem pressão. Cordial e disponibilizável.",
        "institucional": "Tom acadêmico e institucional. Sem senso de urgência.",
    }

    system = f"""Você é redator de comunicação institucional da FGV.
Seu objetivo é redigir emails curtos e objetivos para candidatos com inscrição pendente em programa de Mestrado/Doutorado da FGV.

CONTEXTO: {contexto_cadastrado}
TOM DESTE EMAIL: {niveis.get(urgencia, niveis['institucional'])}

{CAMPOS_SFMC_DOC}

REGRAS ABSOLUTAS SOBRE OS CAMPOS DINÂMICOS:
1. NUNCA substitua %%Programa%%, %%Curso%%, %%Escola%%, %%NomeEscola%%, %%Nome%%, %%Sigla%% por texto real.
2. SEMPRE escreva esses tokens EXATAMENTE como estão, com os %% duplos.
3. Incorreto: "Mestrado Profissional em Administração" → Correto: "%%Programa%% em %%Curso%%"
4. Incorreto: "FGV EAESP" → Correto: "FGV %%Escola%%" ou "%%NomeEscola%%"
5. Mencione %%DataFinalEmail%% apenas quando o prompt pedir prazo (ultimos_dias, ultimo_dia).
6. O sistema de CRM substituirá esses campos automaticamente para cada destinatário.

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
- NÃO usar tom urgente ou pressionador.
- NÃO usar verbos imperativos diretos.
- NUNCA mencionar equipes específicas como "equipe de admissões", "secretaria acadêmica",
  "coordenação da escola", "equipe da %%NomeEscola%%", "time de admissões" ou similares.
  O template já possui um banner de contato (Contact Center) logo abaixo do texto.
  Se precisar mencionar suporte/contato, use frases genéricas como:
  "entre em contato conosco pelos canais abaixo", "estamos à disposição através dos canais abaixo",
  "conte com nosso suporte pelos canais indicados abaixo".
  NUNCA direcione para uma equipe ou departamento específico de uma escola.

FORMATO DO CONTEÚDO:
- NÃO inclua NENHUMA forma de saudação inicial: sem "Olá", "Caro(a)", "Prezado(a)", "Dear", "Estimado(a)" ou qualquer cumprimento. A saudação "Olá, %%Nome%%," já existe no template HTML e será inserida automaticamente antes do seu texto.
- NÃO inclua botões, links ou CTAs no texto (já há botão separado no template).
- NÃO inclua despedidas ou assinaturas.
- Escreva EXATAMENTE 2 parágrafos curtos, cada um com 2 a 3 frases no máximo.
- REGRA CRÍTICA DE COMPRIMENTO: cada parágrafo deve ter NO MÁXIMO 3 LINHAS. Se ultrapassar 3 linhas, reescreva de forma mais concisa. Nenhum parágrafo pode ter 4 ou mais linhas.
- SEPARE os parágrafos com <br><br> entre eles.
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destaques importantes.
- Tom: direto, objetivo e profissional. Poucas palavras, máximo impacto.
- CONTEXTO M3: o processo está terminando. Comunique a urgência de forma factual e concisa.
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
    print("AGENTE EMAIL HTML - MOMENTO 3 CADASTRADOS (URGÊNCIA)")
    print("=" * 60)

    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] OpenAI não configurado.")
        return

    escolas = carregar_escolas()
    if not escolas:
        print("[AVISO] Nenhuma escola carregada. Templates por escola não serão gerados.")

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    gerados = 0
    
    # Templates de urgência
    for t in TEMPLATES_M3:
        print(f"[INFO] Gerando: {t['nome']} (urgência: {t['urgencia']})")
        conteudo = gerar_conteudo(client, t)
        if conteudo:
            titulos = {
                "ultimas_semanas": f"Últimas semanas de inscrição para o {CAMPO_NOME_CURSO}",
                "seu_futuro": f"Seu futuro acadêmico no {CAMPO_NOME_CURSO}",
                "sua_chance": f"Inscrições abertas por tempo limitado: {CAMPO_NOME_CURSO}",
                "ultima_semana": f"Última semana de inscrição para o {CAMPO_NOME_CURSO}",
                "ultimos_dias": f"Últimos dias para finalizar: {CAMPO_NOME_CURSO}",
                "ultimo_dia": f"Encerramento hoje: {CAMPO_NOME_CURSO}",
                "approach": f"Sua inscrição no {CAMPO_NOME_CURSO} aguarda finalização",
                "chamada": f"Suporte disponível para sua inscrição no {CAMPO_NOME_CURSO}",
            }
            titulo = titulos.get(t['id'], t['nome'])
            cta_url_final = CTA_URL.format(tema=t['id'].replace('_', '-'))
            html = gerar_html_template(titulo, conteudo, t['urgencia']).replace("{cta_url}", cta_url_final)
            html, _assunto = processar_html_completo(html, client, tema=t['id'])
            print(f"[OK] Assunto: {_assunto}")
            # Taxonomia: MU_M3-Todos_2026_26331_DESCRICAO-CONTEUDO_Cadastrados_V0_Regular
            nome_arquivo = f"MU_M3-Todos_2026_26331_{t['id'].replace('_', '-').upper()}_Cadastrados_V0_Regular.html"
            with open(f"{PASTA_SAIDA}/{nome_arquivo}", 'w', encoding='utf-8') as f:
                f.write(html)
            gerados += 1
            print(f"[OK] Salvo: {nome_arquivo}")

    # Templates por escola (diferenciais com urgência)
    if escolas:
        print("\n" + "=" * 60)
        print("GERANDO TEMPLATES DE DIFERENCIAIS POR ESCOLA")
        print("=" * 60)
        for escola in escolas:
            print(f"[INFO] Gerando: Diferencial {escola['nome']} (com urgência)")
            conteudo = gerar_conteudo(client, {"id": "diferencial_escola", "urgencia": "media"}, escola)
            if conteudo:
                titulo = f"Por que a {escola['nome']} é a escolha certa para o {CAMPO_NOME_CURSO}"
                cta_url_final = CTA_URL.format(tema="diferencial")
                html = gerar_html_template(titulo, conteudo, "media").replace("{cta_url}", cta_url_final)
                html, _assunto = processar_html_completo(html, client, tema=escola['nome'])
                print(f"[OK] Assunto: {_assunto}")
                # Taxonomia: MU_M3-Todos_2026_26331_DIFERENCIAL-ESCOLA_Cadastrados_V0_Regular
                nome_arquivo = f"MU_M3-Todos_2026_26331_DIFERENCIAL-{escola['sigla']}_Cadastrados_V0_Regular.html"
                with open(f"{PASTA_SAIDA}/{nome_arquivo}", 'w', encoding='utf-8') as f:
                    f.write(html)
                gerados += 1
                print(f"[OK] Salvo: {nome_arquivo}")
    else:
        print("[AVISO] Pulando templates por escola (nenhuma escola carregada).")
    
    print(f"\n[CONCLUÍDO] {gerados} templates gerados em {PASTA_SAIDA}")


if __name__ == "__main__":
    main()
