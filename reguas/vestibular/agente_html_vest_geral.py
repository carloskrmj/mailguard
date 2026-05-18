#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - VESTIBULAR (RÉGUA GERAL)
===================================================
Gera emails HTML para a Régua Geral (9 e-mails).
Contexto: Vestibular FGV.
"""

import os
from typing import Dict, Optional
import openai
from html_utils import processar_html_completo

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================
PASTA_SAIDA = "HTML_VEST_GERAL"
URL_HEADERS = [
    "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/inscrevase_v1.png",
    "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/inscrevase_v2.png",
    "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/inscrevase_v3.png",
]
URL_FOOTER = "https://www18.fgv.br/mailing/_EXT/2026/Footer/vestibular.png"
URL_TULIO = "https://www18.fgv.br/mailing/_EXT/2025/RJ/VESTIBULAR/21412_vest_te_pd/images/tulio2.png"
URL_WHATSAPP = "https://api.whatsapp.com/send?phone=5521996311936"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

CAMPO_NOME = "%%Nome%%"

# Cursos com inscrições abertas neste ciclo
CURSOS_ABERTOS = "Administração, Comunicação Digital e Economia"

# Link Parametrizado
def get_cta_url(tema: str) -> str:
    return f"https://vestibular.fgv.br/cursos?utm_source=salesforce&utm_medium=email-mkt&utm_id=GERAL&utm_content={tema}"

TEMPLATES = [
    {
        "id": "Abertura",
        "objetivo": "Gerar reconhecimento e desejo. Posicionar a FGV como referência nacional. Estimular clique. Levar para cadastro no processo seletivo. Mover para trilha de consideração ativa.",
        "incluir": "Provocação sobre futuro. Formação que prepara líderes. Impacto no mercado e na sociedade.",
        "tom": "Inspiracional e aspiracional.",
        "assunto_sugerido": "%%Nome%%, onde você quer estar daqui a 5 anos?",
        "cta_text": "INSCREVA-SE"
    },
    {
        "id": "ProvaSocial",
        "objetivo": "Marca e Autoridade. Mostrar por que a FGV é referência.",
        "incluir": "Reconhecimento nacional. Excelência acadêmica. Tradição e inovação. Não entrar em curso específico — falar de reputação institucional.",
        "tom": "Institucional.",
        "assunto_sugerido": "O que faz da FGV uma referência nacional?",
        "cta_text": "INSCREVA-SE"
    },
    {
        "id": "CarreiraMercado",
        "objetivo": "Mostrar onde começam as grandes trajetórias profissionais.",
        "incluir": "Mercado financeiro, Grandes empresas, Setor público, Comunicação estratégica. Falar de amplitude de possibilidades. Gatilho: Projeção de futuro.",
        "tom": "Aspiracional e visionário.",
        "assunto_sugerido": "Construa uma carreira de sucesso global com a FGV.",
        "cta_text": "INSCREVA-SE"
    },
    {
        "id": "DiferencialAcademico",
        "objetivo": "Benefício: Uma formação além da sala de aula.",
        "incluir": "Metodologia ativa, Projetos práticos, Conexão com o mercado, Networking qualificado. Mostrar o modelo FGV sem aprofundar por curso.",
        "tom": "Informativo e de excelência.",
        "assunto_sugerido": "Educação prática e networking qualificado para o mercado.",
        "cta_text": "INSCREVA-SE"
    },
    {
        "id": "ProcessoSeletivo",
        "objetivo": "Informar como funciona o processo seletivo.",
        "incluir": "Inscrições abertas. Período 23/03 a 27/04. Etapas simplificadas.",
        "tom": "Informativo. Urgência: Moderada.",
        "assunto_sugerido": "Inscrições Abertas: Entenda o processo seletivo.",
        "cta_text": "INSCREVA-SE"
    },
    {
        "id": "MovimentoMercado",
        "objetivo": "Diferenciais: As inscrições já estão acontecendo.",
        "incluir": "Outros candidatos já garantiram participação. Processo em andamento. Não deixar para depois.",
        "tom": "Social + leve pressão. Urgência: Média.",
        "assunto_sugerido": "Aja antes que seja tarde. Faça parte desse grupo.",
        "cta_text": "INSCREVA-SE"
    },
    {
        "id": "ContagemRegressiva",
        "objetivo": "Últimos dias: O prazo está se aproximando.",
        "incluir": "Menos de 10 dias para se inscrever. Evite imprevistos. Planeje sua inscrição.",
        "tom": "Direto. Urgência: Alta.",
        "assunto_sugerido": "Faltam menos de 10 dias. Planeje seu futuro agora.",
        "cta_text": "INSCREVA-SE"
    },
    {
        "id": "Escassez",
        "objetivo": "Últimos dias para participar (vagas acabando).",
        "incluir": "Última semana. Vagas limitadas. Processo encerrando em breve.",
        "tom": "Forte e objetivo. Urgência: Muito alta.",
        "assunto_sugerido": "Nossa última semana de inscrições.",
        "cta_text": "INSCREVA-SE"
    },
    {
        "id": "UltimoDia",
        "objetivo": "Última chance, inscrições encerram hoje.",
        "incluir": "Texto direto e objetivo. Exemplo de tom: 'O prazo para se inscrever no Processo Seletivo de Graduação FGV termina em 27/04. Esta é sua última chance de garantir sua participação.' Não enrolar. Ir direto ao ponto. Máximo 2 parágrafos curtos.",
        "tom": "Direto e curto. Urgência: Máxima. Sem rodeios.",
        "assunto_sugerido": "%%Nome%%, inscrições encerram hoje.",
        "cta_text": "INSCREVA-SE"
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
    <td width="600" height="auto"><a href="{cta_url}" target="_blank" style="border: 0;" alias="Header"><img src="{url_header}" style="display: block; border: 0;" alt="Graduação FGV" width="600" height="auto"></a></td>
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
      <a href="{cta_url}" target="_blank" style="text-decoration: none; color: #FFFFFF; display: block; padding: 10px 0;" alias="CTA">{cta_text}</a>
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

def revisar_portugues(client, conteudo: str) -> str:
    system_revisor = """Você é um revisor de textos especialista em português do Brasil.
Sua ÚNICA tarefa é corrigir erros gramaticais e ortográficos.
REGRAS ABSOLUTAS:
1. PRESERVAR todos os tokens como %%Nome%% intactos.
2. PRESERVAR todas as tags HTML (como <br>, <strong>).
3. NÃO reescrever o texto, apenas corrigir erros pontuais.
4. NÃO adicionar pontos de exclamação. Em hipótese alguma.
5. Manter as quebras de linha com <br>.
Retorne APENAS o texto corrigido, sem explicações."""
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_revisor},
                {"role": "user", "content": f"Revise o texto abaixo:\n\n{conteudo}"}
            ],
            temperature=0.0
        )
        return resp.choices[0].message.content.strip()
    except:
        return conteudo

def gerar_conteudo(client, tpl: dict) -> str:
    system = f"""Você é redator da FGV responsável por criar e-mails para o Processo Seletivo de Graduação FGV.

PÚBLICO-ALVO
Jovens de 18 a 23 anos que acabaram de sair do colégio e estão escolhendo onde fazer sua graduação.
Escreva como quem conversa com esse jovem de igual para igual: direto, claro e sem rodeios.

LINGUAGEM — REGRAS DE VOCABULÁRIO
Use palavras simples e do dia a dia. Esse público acabou de sair do colégio — nada de termos rebuscados ou corporativos.
EVITE: "aspiracional", "trajetória profissional", "networking qualificado", "excelência acadêmica", "corroborar", "oportunidade ímpar", "renomada", "amplitude de possibilidades", "capital humano"
PREFIRA: "futuro", "carreira", "contatos", "ensino de qualidade", "confirmar", "chance", "conhecida", "possibilidades", "pessoas"
Frases curtas. Se precisar reler uma frase para entender, ela está complexa demais — simplifique.

TOM
O tom específico deste email deve ser: {tpl['tom']}
SEM exclamações. NENHUM ponto de exclamação é permitido.

CURSOS DISPONÍVEIS NESTE CICLO
Os únicos cursos com inscrições abertas neste momento são: {CURSOS_ABERTOS}.
NUNCA mencione outros cursos da FGV que não estejam nessa lista.
Quando citar cursos de forma genérica, use apenas estes três como exemplos.

VOCABULÁRIO — REGRAS DE TERMO
NUNCA chame de "Vestibular FGV" — use "Processo Seletivo de Graduação FGV" ou "Graduação FGV".
O vestibular é apenas uma das formas de ingresso (junto com Enem e Exames Internacionais).

FIDELIDADE AO TEMA
O texto DEVE ser especificamente sobre o tema: {tpl['id']}.
Objetivo: {tpl['objetivo']}
Cada email deve ter identidade própria — NÃO escreva texto genérico que poderia servir para qualquer email.
Se o email é de Abertura, ele DEVE tratar da abertura das inscrições. Se é de Escassez, DEVE falar sobre urgência de vagas. E assim por diante.

EMOJIS
Use 1 a 2 emojis estratégicos que combinem com o tema do email (ex: 🎓 📚 🚀 ✨ 🏆 📅 🌟).
Posicione os emojis no início ou fim de frases/parágrafos, nunca no meio de palavras.

FRASE DE FECHAMENTO
Feche SEMPRE o email com a frase conceito em negrito, em parágrafo próprio separado do corpo:
<strong>Faça sua história. Faça FGV.</strong>
Alternativa aceita: <strong>É para a vida toda, é FGV.</strong>

FORMATAÇÃO
Sem botões de link no texto.
Use <strong> para destacar pontos essenciais, datas (ex: <strong>23/03 a 27/04</strong>) e a frase de fechamento.
Devolva APENAS o corpo do email em HTML simples. Siga rigorosamente esta estrutura:

[Parágrafo 1 — ideia principal do tema]<br><br>
[Parágrafo 2 — desenvolvimento / chamada para ação]<br><br>
<strong>Faça sua história. Faça FGV.</strong>

NÃO coloque saudações (o template já abre com "Olá, %%Nome%%").
NÃO coloque despedidas formais longas.
Não invente informações.

TAMANHO
O e-mail DEVE ser curto. Escreva EXATAMENTE de 2 a 3 parágrafos no máximo.
CADA parágrafo DEVE ter NO MÁXIMO 3 linhas. Seja extremamente conciso.

Incluir OBRIGATORIAMENTE os seguintes tópicos/elementos: {tpl['incluir']}
"""
    
    import time
    for attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "system", "content": system}, {"role": "user", "content": "Escreva o corpo de e-mail agora."}],
                temperature=0.3
            )
            conteudo = resp.choices[0].message.content.strip()
            
            # Limpezas
            if '```html' in conteudo: conteudo = conteudo.replace('```html', '')
            if '```' in conteudo: conteudo = conteudo.replace('```', '')
            conteudo = conteudo.replace('Olá, %%Nome%%', '').replace('Olá, **%%Nome%%**', '').replace('Olá %%Nome%%', '').strip()
            if conteudo.startswith(','): conteudo = conteudo[1:].strip()
            if conteudo.startswith('<br>'): conteudo = conteudo.replace('<br>', '', 1).strip()
            
            conteudo = revisar_portugues(client, conteudo)
            return conteudo
        except Exception as e:
            print(f"Erro ao gerar conteúdo (tentativa {attempt + 1}/3): {e}")
            time.sleep(2)
    return ""

def main():
    print("=" * 60)
    print("AGENTE EMAIL HTML - VESTIBULAR (RÉGUA GERAL)")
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
            # Vamos deixar o HTML sem emojis e garantindo apenas o texto puro do CTA no botão
            html = gerar_html_template(conteudo, tpl["cta_text"], cta_url, header_url=header_url)
            
            # Usar o assunto sugerido ou deixar o utilitário gerar/revisar combinando
            # Como a FGV pode querer explicitamente os assuntos fornecidos na tabela, vamos garantir a injeção do meta assunto.
            assunto_escolhido = tpl.get("assunto_sugerido", tema_id)
            
            # Chama o processar html (que formata subject tag, rodape sfmc, etc) forçando recriação do subject se for muito genérico
            # Porém o html_utils por padrao *gera* via gpt. Vamos pular a geracao via gpt e forçar o `assunto_sugerido`.
            # A função html_utils infelizmente nao recebe o subject pronto, gera internamente.
            # Vamos passar o HTML sem assunto gerado por ela.
            html, assunto_gerado = processar_html_completo(html, client, tema=assunto_escolhido)
            
            # Se for Ultimo dia / Abertura vamos garantir que %%Nome%% se mantenha no título:
            if "%%Nome%%" in assunto_escolhido:
                # Vamos injetar manualmente, ignorando o do script
                from html_utils import injetar_meta_assunto
                html = injetar_meta_assunto(html, assunto_escolhido)
                assunto_final = assunto_escolhido
            else:
                # Deixar o do GPT da utils mas pelo menos o base
                assunto_final = assunto_gerado

            print(f"[OK] {tema_id} - Assunto gerado: {assunto_final}")
            
            # Formato do nome: GRADUAÇÃO_TODOS_262_27741_CONTEÚDO_GERAL_V0_REGULAR.html
            nome_arquivo = f"GRADUACAO_TODOS_262_27741_{tema_id.upper()}_GERAL_V0_REGULAR.html"
            with open(os.path.join(PASTA_SAIDA, nome_arquivo), 'w', encoding='utf-8') as f:
                f.write(html)
            print(f"     Salvo: {nome_arquivo}")

if __name__ == "__main__":
    main()
