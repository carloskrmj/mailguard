#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - VESTIBULAR (CADASTRADOS)
=============================================
Gera emails HTML para a Régua de Cadastrados (7 e-mails).
Contexto: Vestibular FGV.
"""

import os
from typing import Dict, Optional
import openai
from html_utils import processar_html_completo

PASTA_SAIDA = "HTML_VEST_CADASTRADOS"
URL_HEADERS = [
    "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/finalizesuainscricao_v1.png",
    "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/finalizesuainscricao_v2.png",
    "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/finalizesuainscricao_v3.png",
]
URL_FOOTER = "https://www18.fgv.br/mailing/_EXT/2026/Footer/vestibular.png"
URL_TULIO = "https://www18.fgv.br/mailing/_EXT/2025/RJ/VESTIBULAR/21412_vest_te_pd/images/tulio2.png"
URL_WHATSAPP = "https://api.whatsapp.com/send?phone=5521996311936"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# Cursos com inscrições abertas até o momento
CURSOS_ABERTOS = "Administração, Comunicação Digital e Economia"

# Variáveis SFMC que são usadas nessa régua
CAMPO_NOME       = "%%Nome%%"
CAMPO_ESCOLA     = "%%Escola%%"
CAMPO_CURSO      = "%%Curso%%"
CAMPO_NOMEESCOLA = "%%NomeEscola%%"
CAMPO_MODALIDADE = "%%Modalidade%%"

def get_cta_url(tema: str) -> str:
    # A URL do Cadastrados utiliza %%SIGLA%% dinamicamente, além de usa-la no utm_id também.
    return f"https://processoseletivo.fgv.br/Acompanhamento/%%SIGLA%%?utm_source=salesforce&utm_medium=email-mkt&utm_id=%%SIGLA%%&utm_content={tema}"

TEMPLATES = [
    {
        "id": "InscricaoQuaseConcluida",
        "objetivo": "Finalizar inscrição. O lead iniciou inscrição no curso de %%Curso%% na %%NomeEscola%%.",
        "incluir": "Falta pouco para concluir sua inscrição no curso de %%Curso%%, na %%NomeEscola%%. Processo aberto até 27/04. Reforço de continuidade.",
        "cta_text": "FINALIZE SUA INSCRIÇÃO"
    },
    {
        "id": "ComoEstudar",
        "objetivo": "Reacender desejo pelo curso.",
        "incluir": "Diferenciais acadêmicos do curso de %%Curso%% na %%NomeEscola%%. Projetos, professores e networking. Conexão com o mercado da área.",
        "cta_text": "FINALIZE SUA INSCRIÇÃO"
    },
    {
        "id": "OndeCursoLeva",
        "objetivo": "Projetar carreira concreta.",
        "incluir": "Caminhos profissionais para quem se forma em %%Curso%% pela %%NomeEscola%%. Setores e áreas de atuação possíveis.",
        "cta_text": "FINALIZE SUA INSCRIÇÃO"
    },
    {
        "id": "DuvidasPraticas",
        "objetivo": "Remover barreiras.",
        "incluir": "O curso de %%Curso%% aguarda por você. Taxa de inscrição. Etapas do processo na %%NomeEscola%%. Orientação para consulta aos canais oficiais.",
        "cta_text": "FINALIZE SUA INSCRIÇÃO"
    },
    {
        "id": "TurmaSendoFormada",
        "objetivo": "Gerar senso de pertencimento e urgência sobre as vagas.",
        "incluir": "As vagas para o curso de %%Curso%% na %%NomeEscola%% são limitadas. Convite para garantir sua participação. Reforçar que falta pouco para concluir a inscrição. NÃO usar o termo 'turma' — focar em 'vagas' e 'sua vaga'.",
        "cta_text": "FINALIZE SUA INSCRIÇÃO"
    },
    {
        "id": "RetaFinal",
        "objetivo": "Urgência clara.",
        "incluir": "Reta final para concluir a inscrição no curso de %%Curso%% na %%NomeEscola%%. Prazo final 27/04. Frases curtas e diretas.",
        "cta_text": "FINALIZE SUA INSCRIÇÃO"
    },
    {
        "id": "UltimoDia",
        "objetivo": "Últimas horas.",
        "incluir": "Linguagem direta. Prazo final 27/04 para concluir sua inscrição no curso de %%Curso%%. CTA protagonista.",
        "cta_text": "FINALIZE SUA INSCRIÇÃO"
    }
]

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

# Função usa a API da OpenAI (GPT-4o) para fazer revisão gramatical de um texto em português
# A chamada da API envia duas mensagens: o system prompt com as regras e a mensagem do usuário com o texto a ser revisado.
# A função retorna apenas o texto corrigido, sem explicações.

def revisar_portugues(client, conteudo: str) -> str:
    system_revisor = """Você é revisor de textos.
SUA TAREFA:
Corrigir apenas erros gramaticais, de concordância e ortografia.
REGRAS ABSOLUTAS — NUNCA VIOLAR:
1. PRESERVE intactos todos os tokens: %%Nome%%, %%Curso%%, %%Escola%%, %%NomeEscola%%, %%Modalidade%%.
2. PRESERVE todas as tags HTML exatamente como estão: <br>, <br><br>, <strong>, </strong>, <em>, </em>.
3. NÃO remova nem comprima as tags <br><br> — elas separam parágrafos e são obrigatórias.
4. A frase "Faça sua história. Faça FGV." deve ser preservada EXATAMENTE assim — "FGV" nunca deve ser substituído por uma tag ou outro nome.
5. NÃO reescreva o texto — corrija apenas erros pontuais.
6. NÃO adicione pontos de exclamação.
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
Jovens de 18 a 23 anos que iniciaram uma inscrição no processo seletivo mas ainda não finalizaram.
Escreva como quem conversa com esse jovem de igual para igual: direto, claro e sem rodeios.

LINGUAGEM — REGRAS DE VOCABULÁRIO
Use palavras simples e do dia a dia. Esse público acabou de sair do colégio — nada de termos rebuscados ou corporativos.
EVITE: "aspiracional", "trajetória profissional", "networking qualificado", "excelência acadêmica", "corroborar", "oportunidade ímpar", "renomada", "amplitude de possibilidades", "capital humano"
PREFIRA: "futuro", "carreira", "contatos", "ensino de qualidade", "confirmar", "chance", "conhecida", "possibilidades", "pessoas"
Frases curtas. Se precisar reler uma frase para entender, ela está complexa demais — simplifique.

TOM
SEM exclamações. NENHUM ponto de exclamação é permitido.

FIDELIDADE AO TEMA
O texto DEVE ser especificamente sobre o tema: {tpl['id']}.
Objetivo: {tpl['objetivo']}
Cada email deve ter identidade própria — NÃO escreva texto genérico que poderia servir para qualquer email.

EMOJIS
Use 1 a 2 emojis estratégicos que combinem com o tema do email (ex: 🎓 📚 🚀 ✨ 🏆 📅 🌟).
Posicione os emojis no início ou fim de frases/parágrafos, nunca no meio de palavras.

CURSOS DISPONÍVEIS NESTE CICLO
Os únicos cursos com inscrições abertas neste momento são: {CURSOS_ABERTOS}.
NUNCA mencione outros cursos da FGV que não estejam nessa lista.
A tag %%Curso%% será preenchida pelo CRM com um desses três cursos.

VOCABULÁRIO — REGRAS DE TERMO
NUNCA use o termo "turma" nas comunicações do Processo Seletivo — o candidato ainda não fez prova.
Use sempre: "vagas", "sua vaga", "inscrições", "sua participação", "candidatos".
NUNCA chame de "Vestibular FGV" — use "Processo Seletivo de Graduação FGV" ou "Graduação FGV".

CONJUNÇÃO DAS TAGS DINÂMICAS — REGRA CRÍTICA
Ao usar as tags %%Curso%%, %%Escola%% e %%NomeEscola%%, ajuste SEMPRE o texto ao redor para uma leitura fluida, pois a tag será substituída por um nome real (ex: %%Curso%% → "Administração de Empresas").
INCORRETO: "inscrição para o %%Curso%%"  →  resultaria em: "inscrição para o Administração de Empresas"
CORRETO: "inscrição para o curso de %%Curso%%"  →  resultaria em: "inscrição para o curso de Administração de Empresas"
INCORRETO: "diferenciais do %%Curso%%"  →  CORRETO: "diferenciais do curso de %%Curso%%"
INCORRETO: "vagas em %%Curso%%"  →  CORRETO: "vagas no curso de %%Curso%%"
INCORRETO: "na %%Escola%%"  →  CORRETO: "na %%NomeEscola%%"
Nunca deixe artigo ou preposição solto diretamente antes de uma tag de curso ou escola.

TAGS DINÂMICAS
Mantenha rigorosamente as tags %%Curso%%, %%Escola%%, %%NomeEscola%% e %%Modalidade%% exatamente como estão — são variáveis do CRM.
NUNCA substitua por nomes reais de cursos ou escolas. Preserve sempre as porcentagens duplas (%%).
Use <strong>%%Curso%%</strong> e <strong>%%NomeEscola%%</strong> para destacar os campos chave.

FRASE DE FECHAMENTO — REGRA ABSOLUTA
A frase de fechamento é SEMPRE e INVARIAVELMENTE:
<strong>Faça sua história. Faça FGV.</strong>
"FGV" nesta frase é o nome da instituição — NUNCA substitua por %%NomeEscola%%, %%Escola%% ou qualquer outra tag.
A frase deve vir em parágrafo próprio, separada do corpo por <br><br>.

FORMATAÇÃO — ESTRUTURA OBRIGATÓRIA
Devolva APENAS o corpo do email em HTML simples, respeitando EXATAMENTE esta estrutura (com <br><br> separando cada bloco):

[texto do parágrafo 1]<br><br>[texto do parágrafo 2]<br><br><strong>Faça sua história. Faça FGV.</strong>

Use <strong> para destacar datas (ex: <strong>27/04</strong>), %%Curso%% e %%NomeEscola%%.
NÃO use <p>, <div> ou qualquer outra tag de bloco — apenas <br><br> para separar parágrafos.
NÃO coloque saudações (o template já abre com "Olá, %%Nome%%").
NÃO coloque despedidas formais. Não encerre com "atenciosamente".
Sem botões ou links no texto.

TAMANHO
O e-mail DEVE ser curto. Escreva EXATAMENTE 2 parágrafos de conteúdo (+ a frase de fechamento).
CADA parágrafo DEVE ter NO MÁXIMO 3 linhas. Seja extremamente conciso.

Incluir OBRIGATORIAMENTE os seguintes tópicos: {tpl['incluir']}"""
    
    import time
    for attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": (
                        f"Escreva o corpo do e-mail para o tema '{tpl['id']}'.\n"
                        "Use OBRIGATORIAMENTE esta estrutura, com <br><br> separando cada bloco:\n\n"
                        "[parágrafo 1 — máx. 3 linhas]<br><br>"
                        "[parágrafo 2 — máx. 3 linhas]<br><br>"
                        "<strong>Faça sua história. Faça FGV.</strong>"
                    )}
                ],
                temperature=0.3
            )
            conteudo = resp.choices[0].message.content.strip()
            
            # Limpeza de texto. Remove caracteres especiais e tags HTML.
            if '```html' in conteudo: conteudo = conteudo.replace('```html', '')
            if '```' in conteudo: conteudo = conteudo.replace('```', '')
            conteudo = conteudo.replace('Olá, %%Nome%%', '').replace('Olá %%Nome%%', '').strip()
            if conteudo.startswith(','): conteudo = conteudo[1:].strip()
            if conteudo.startswith('<br>'): conteudo = conteudo.replace('<br>', '', 1).strip()
            
            conteudo = revisar_portugues(client, conteudo)

            import re

            # 1. Corrigir frase de fechamento corrompida (%%tag%% no lugar de FGV)
            conteudo = re.sub(
                r'<strong>Faça sua história\. Faça %%\w+%%\.<\/strong>',
                '<strong>Faça sua história. Faça FGV.</strong>',
                conteudo
            )
            conteudo = re.sub(
                r'<strong>É para a vida toda, é %%\w+%%\.<\/strong>',
                '<strong>É para a vida toda, é FGV.</strong>',
                conteudo
            )

            # 2. Normalizar tags de bloco (<p>, <div>) em <br><br>
            conteudo = re.sub(r'<p[^>]*>', '', conteudo)
            conteudo = re.sub(r'</p>', '<br><br>', conteudo)
            conteudo = re.sub(r'<div[^>]*>', '', conteudo)
            conteudo = re.sub(r'</div>', '', conteudo)

            # 3. Garantir <br><br> antes da frase de fechamento
            FRASES_FECHAMENTO = [
                r'(<strong>Faça sua história\. Faça FGV\.<\/strong>)',
                r'(<strong>É para a vida toda, é FGV\.<\/strong>)',
            ]
            for padrao in FRASES_FECHAMENTO:
                conteudo = re.sub(
                    r'(?<!<br><br>)(?<!<br>)(\s*)' + padrao,
                    r'<br><br>\2',
                    conteudo
                )

            # 4. Se o corpo (antes do fechamento) não tiver nenhum <br><br>,
            #    inserir uma quebra no primeiro ponto final seguido de maiúscula/emoji
            #    que esteja depois de 30% do comprimento do corpo.
            FECHAMENTO_RE = re.compile(
                r'<br><br><strong>(?:Faça sua história\. Faça FGV\.|É para a vida toda, é FGV\.)<\/strong>',
                re.IGNORECASE
            )
            m_fech = FECHAMENTO_RE.search(conteudo)
            corpo = conteudo[:m_fech.start()] if m_fech else conteudo
            if '<br><br>' not in corpo:
                limite = max(1, int(len(corpo) * 0.35))
                # Procurar fim de frase após o limite
                m_break = re.search(r'\.\s+(?=[A-ZÁÉÍÓÚÂÊÎÔÛÃÕÇ\U0001F300-\U0001FAFF])', corpo[limite:])
                if m_break:
                    pos = limite + m_break.start() + 1  # Coloca o cursor logo após o ponto
                    corpo = corpo[:pos].rstrip() + '<br><br>' + corpo[pos:].lstrip()
                if m_fech:
                    conteudo = corpo + conteudo[m_fech.start():]
                else:
                    conteudo = corpo

            # 5. Colapsar três ou mais <br> seguidos
            conteudo = re.sub(r'(<br\s*/?>){3,}', '<br><br>', conteudo, flags=re.IGNORECASE)

            return conteudo
        except Exception as e:
            print(f"Erro ao gerar conteúdo (tentativa {attempt + 1}/3): {e}")
            time.sleep(2)
    return ""

def main():
    print("=" * 60)
    print("AGENTE EMAIL HTML - VESTIBULAR (CADASTRADOS)")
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
            
            # Formato do nome comum para todos os cursos: GRADUAÇÃO_TODOS_262_27741_CONTEÚDO_CADASTRADOS_V0_REGULAR.html
            nome_arquivo = f"GRADUACAO_TODOS_262_27741_{tema_id.upper()}_CADASTRADOS_V0_REGULAR.html"
            with open(os.path.join(PASTA_SAIDA, nome_arquivo), 'w', encoding='utf-8') as f:
                f.write(html)
            print(f"     Salvo: {nome_arquivo}")

if __name__ == "__main__":
    main()
