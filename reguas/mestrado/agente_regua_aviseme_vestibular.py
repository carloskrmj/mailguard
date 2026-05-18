#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - RÉGUA AVISE-ME (VESTIBULAR FGV)
====================================================

Este script lê a planilha 'temas_regua_avisime.xlsx' e gera peças de email
HTML para a régua "Avise-me" do Vestibular FGV.

Para cada linha da planilha, o agente:
1. Identifica o tema e a fonte de conteúdo (URL ou texto)
2. Se for URL, faz web scraping para extrair conteúdo de referência
3. Gera o texto do email usando OpenAI (gpt-4o)
4. Monta o HTML seguindo a estrutura padrão do Vestibular FGV
5. Inclui vídeo com thumbnail quando disponível
6. Processa o HTML com assunto automático e rodapé SFMC

Autor: Agente de Email Marketing - Régua Avise-me Vestibular
Data: 2026
"""

import os
import re
import sys
from typing import Dict, List, Optional
import openpyxl
import openai
import requests
from bs4 import BeautifulSoup
import urllib3

# Importar utilitários compartilhados
from html_utils import processar_html_completo

# Desabilitar avisos de SSL para sites internos
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída dos HTMLs gerados
PASTA_SAIDA = "HTML_REGUA_AVISEME_VEST"

# Caminho da planilha de temas (relativo ao diretório de trabalho)
CAMINHO_PLANILHA = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "HTML_VESTIBULAR", "temas_regua_avisime.xlsx"
)

# Caminho do arquivo de chave OpenAI
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# URL base para headers que são apenas nome de arquivo
URL_BASE_HEADER = "http://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/"

# Header padrão (fallback)
HEADER_PADRAO = "http://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/vest_header1_regua_aviseme_ap1.jpg"

# Footer padrão do vestibular
FOOTER_PADRAO = "https://www18.fgv.br/mailing/_EXT/2025/RJ/VESTIBULAR/21412_vest_te_pd/images/footer.png"

# Imagem do Túlio (WhatsApp) padrão
TULIO_PADRAO = "https://www18.fgv.br/mailing/_EXT/2025/RJ/VESTIBULAR/21412_vest_te_pd/images/tulio2.png"

# Email de contato
EMAIL_CONTATO = "processoseletivo@fgv.br"

# Campo dinâmico SFMC
CAMPO_NOME = "%%Nome%%"

# Cor temática do Vestibular FGV
COR_PRIMARIA = "#4D9AD6"

# WhatsApp do Vestibular
WHATSAPP_URL = "https://api.whatsapp.com/send?phone=5521996311936"


# ============================================================================
# INSTRUÇÕES ESPECIAIS E OVERRIDES POR TEMA
# ============================================================================
# Chave = fragmento do tema_id gerado (busca por substring)
# "instrucao" => texto extra injetado no prompt
# "cta"       => sobrescreve o texto do botão CTA

INSTRUCOES_ESPECIAIS = {
    "abertura": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- Informe que as inscrições abrem de 30/03 a 30/04\n"
            "- Liste apenas os cursos que terão abertura neste momento (coloque os nomes dos cursos em negrito): **Administração de Empresas** (Rio de Janeiro ou São Paulo), **Economia** (Rio de Janeiro) ou **Comunicação Digital** (Rio de Janeiro).\n"
            "- Convide o leitor a conhecer os cursos disponíveis usando o link:\n"
            '  <a href="https://vestibular.fgv.br/cursos" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>cursos disponíveis</strong></a>\n'
            "- Transmita antecipação e urgência sobre a abertura em breve"
        ),
    },
    "carreira": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- Dedique um parágrafo SEPARADO exclusivamente ao Guia Salarial 2026 da Robert Half (deve ser uma frase isolada entre <br><br>)\n"
            "- A penúltima frase DEVE ser: 'Prepare-se para transformar seu potencial em realizações concretas e alcançar seus objetivos profissionais.'\n"
            "- A ÚLTIMA frase do email DEVE ser o mote: 'É para a vida toda, é FGV.' (nunca coloque nada depois dele)"
        ),
    },
    "sorbonne": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- Use SEMPRE 'O Programa Sorbonne' (artigo masculino), NUNCA 'A Experiência Sorbonne'\n"
            "- O termo deve aparecer SEMPRE em negrito (use <strong>O Programa Sorbonne</strong>)\n"
            "- Explique o que o programa oferece e como o aluno se beneficia"
        ),
    },
    "cursos_gratuitos": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- Fale sobre se preparar para o vestibular utilizando conteúdos fáceis de acessar.\n"
            "- Sugira que o aluno se aprofunde em temas que caem nas provas (como redação, língua portuguesa, atualidades, e atualidades mundiais).\n"
            "- Inclua uma frase convidando o leitor a acessar a página.\n"
            '  Use o link assim: <a href="https://educacao-executiva.fgv.br/cursos/Gratuitos" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>cursos e conteúdos da FGV</strong></a>\n'
            "- O tom do email deve focar fortemente na prova e no vestibular, evitando linguagem executiva."
        ),
    },
    "instituicao_lider": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- Mencione que a FGV é consistentemente avaliada entre as melhores instituições do país\n"
            '- Inclua uma frase com o link: <a href="https://portal.fgv.br/sobre-fgv/ranking-e-avaliacoes" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>rankings e avaliações da FGV</strong></a>'
        ),
    },
    "inscricoes_abertas": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- Transmita urgência: as inscrições estão abertas agora\n"
            "- Mencione as modalidades de ingresso (vestibular, ENEM, exame internacional)"
        ),
        "cta": "Inscreva-se",
    },
    "institucional": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- NÃO faça referência a conquistas ou fatos de 2025 (evita impressão de conteúdo antigo)\n"
            "- Foque no presente e no futuro: o que a FGV oferece HOJE ao candidato\n"
            "- Convide o leitor a assistir ao vídeo de forma natural"
        ),
    },
    "mitos_e_verdades": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- Use o formato de mitos e verdades REAIS sobre a FGV:\n"
            "  MITO: Na FGV só se aprende dentro da sala de aula.\n"
            "  VERDADE: A FGV valoriza teoria e prática, com projetos em empresas reais, estudos de caso e vivências de mercado.\n"
            "  MITO: O único jeito de entrar na FGV é pelo vestibular.\n"
            "  VERDADE: Também é possível ingressar via ENEM, Exames Internacionais e Vestibular por Demanda Social e Diversidade (válido apenas para o curso de Administração de Empresas, em São Paulo).\n"
            "  IMPORTANTÍSSIMO: A frase acima sobre ingresso por outras rotas deve incluir EXATAMENTE essa ressalva entre parênteses no final da frase.\n"
            "  VERDADE: Com exceção da EPGE, na FGV é possível fazer duas graduações juntas e estudar no exterior.\n"
            "- Ao final, convide o leitor a ler o artigo completo usando o link:\n"
            '  <a href="https://vestibular.fgv.br/blog/mitos-e-verdades-sobre-graduacao-da-fgv" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>artigo completo sobre mitos e verdades da FGV</strong></a>'
        ),
    },
    "think_tank": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- Explique o que é um Think Tank (centro de pesquisa e reflexão que propõe soluções para problemas complexos da sociedade)\n"
            "- Explique como o aluno se beneficia ao ingressar no ecossistema FGV: acesso a pesquisa de ponta, professores-referência, rede de contatos global e impacto real\n"
            "- NÃO mencione 'Diretoria Internacional' em nenhuma hipótese"
        ),
    },
    "treineiros": {
        "instrucao": (
            "INSTRUÇÕES ESPECÍFICAS PARA ESTE TEMA:\n"
            "- A PRIMEIRA frase do texto deve ser EXTAMENTE E OBRIGATORIAMENTE assim: 'As inscrições para o Vestibular da FGV abrem em breve e você pode participar como treineiro. Este é o momento de se preparar para o futuro.'\n"
            "- Oriente o leitor a ficar de olho no site usando o link:\n"
            '  <a href="https://vestibular.fgv.br" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>vestibular.fgv.br</strong></a>\n'
            "- Explique os benefícios de participar como treineiro (conhecer o formato da prova, ganhar confiança)"
        ),
    },
}


def buscar_instrucoes_especiais(tema_id: str) -> dict:
    """Retorna as instruções especiais para o tema, se existirem."""
    tema_id_lower = tema_id.lower()
    for chave, instrucoes in INSTRUCOES_ESPECIAIS.items():
        if chave in tema_id_lower:
            return instrucoes
    return {}


# ============================================================================
# FUNÇÕES DE LEITURA DA PLANILHA
# ============================================================================

def ler_planilha(caminho: str) -> List[Dict]:
    """Lê a planilha de temas e retorna uma lista de dicionários."""
    if not os.path.exists(caminho):
        print(f"[ERRO] Planilha não encontrada: {caminho}")
        return []

    wb = openpyxl.load_workbook(caminho)
    ws = wb.active

    # Ler cabeçalhos
    headers = [cell.value for cell in ws[1]]

    # Ler dados
    temas = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        dados = {}
        for i, val in enumerate(row):
            if i < len(headers) and headers[i]:
                chave = headers[i].strip()
                dados[chave] = str(val).strip() if val else None
        # Só adiciona se tiver Tema
        if dados.get("Tema"):
            temas.append(dados)

    wb.close()
    print(f"[OK] Planilha lida com sucesso: {len(temas)} temas encontrados")
    return temas


def gerar_tema_id(tema_nome: str) -> str:
    """Gera um ID normalizado a partir do nome do tema."""
    # Remover acentos simples e caracteres especiais
    substituicoes = {
        "á": "a", "à": "a", "ã": "a", "â": "a",
        "é": "e", "ê": "e",
        "í": "i",
        "ó": "o", "ô": "o", "õ": "o",
        "ú": "u", "ü": "u",
        "ç": "c",
    }
    resultado = tema_nome.lower()
    for acento, sem_acento in substituicoes.items():
        resultado = resultado.replace(acento, sem_acento)

    # Substituir espaços e caracteres especiais por underscore
    resultado = re.sub(r'[^a-z0-9]+', '_', resultado)
    resultado = resultado.strip('_')
    return resultado


# ============================================================================
# FUNÇÕES DE CONTEÚDO
# ============================================================================

def configurar_cliente_openai() -> Optional[openai.OpenAI]:
    """Configura o cliente OpenAI."""
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            # Tentar caminho alternativo
            caminho_alt = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "..", "HTML_VESTIBULAR", "Chave_openAI.txt"
            )
            if os.path.exists(caminho_alt):
                caminho = caminho_alt
            else:
                print(f"[AVISO] Arquivo de chave OpenAI não encontrado")
                return None
        else:
            caminho = CAMINHO_CHAVE_OPENAI

        with open(caminho, 'r') as f:
            api_key = f.read().strip()

        client = openai.OpenAI(api_key=api_key)

        # Teste de conexão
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


def eh_url(texto: str) -> bool:
    """Verifica se o texto é uma URL."""
    if not texto:
        return False
    return texto.startswith("http://") or texto.startswith("https://")


def buscar_conteudo_site(url: str) -> str:
    """Busca o conteúdo de um site para usar como referência."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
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
        print(f"    [AVISO] Erro ao buscar conteúdo de '{url}': {e}")
        return ""


def resolver_header(header_valor: str) -> str:
    """Resolve o valor da coluna Header para uma URL de imagem."""
    if not header_valor:
        return HEADER_PADRAO

    # Se já é uma URL completa
    if eh_url(header_valor):
        return header_valor

    # Se é um nome de arquivo (possivelmente com dimensões)
    # Limpar dimensões tipo "(1920×1080)"
    nome_limpo = re.sub(r'\s*\([\d×x]+\)\s*', '', header_valor).strip()

    if nome_limpo:
        return URL_BASE_HEADER + nome_limpo

    return HEADER_PADRAO


def gerar_conteudo_email(client, tema_dados: Dict) -> Optional[str]:
    """Gera o conteúdo do email usando OpenAI baseado nos dados do tema."""

    tema = tema_dados.get("Tema", "")
    fonte = tema_dados.get("Fonte", "")
    mote = tema_dados.get("Mote de Campanha", "Faça sua história. É para a vida toda, é FGV.")
    thumb = tema_dados.get("Thumb")
    tem_video = thumb is not None and thumb.strip() != "" if thumb else False

    # Determinar conteúdo de referência
    conteudo_referencia = ""
    if eh_url(fonte):
        print(f"    [INFO] Buscando conteúdo da URL: {fonte}")
        conteudo_referencia = buscar_conteudo_site(fonte)
        if conteudo_referencia:
            print(f"    [OK] Conteúdo extraído ({len(conteudo_referencia)} caracteres)")
        else:
            print(f"    [AVISO] Não foi possível extrair conteúdo da URL")
    else:
        conteudo_referencia = fonte if fonte else ""
        print(f"    [INFO] Usando texto fornecido como base ({len(conteudo_referencia)} caracteres)")

    # Orientação sobre vídeo
    orientacao_video = ""
    if tem_video:
        orientacao_video = """
IMPORTANTE - ESTE EMAIL TEM VÍDEO:
- Logo abaixo do texto haverá uma thumbnail de vídeo clicável.
- O segundo parágrafo DEVE terminar convidando o leitor a assistir o vídeo/conteúdo abaixo.
- Use frases como "Confira a seguir", "Assista ao vídeo abaixo", "Veja o conteúdo no vídeo a seguir", de forma natural.
"""

    # Buscar instruções especiais para este tema
    tema_id = gerar_tema_id(tema)
    instrucoes_especiais = buscar_instrucoes_especiais(tema_id)
    bloco_instrucoes_especiais = ""
    if instrucoes_especiais.get("instrucao"):
        bloco_instrucoes_especiais = f"\n{instrucoes_especiais['instrucao']}\n"

    system_prompt = f"""Você é um especialista em email marketing educacional para o Vestibular da FGV (Fundação Getulio Vargas).
Você cria textos para emails da régua "Avise-me", direcionados a jovens interessados na graduação FGV.

REGRAS CRÍTICAS:
1. Escreva entre 4 e 6 frases curtas e diretas. Cada frase deve estar em sua própria linha, separada das demais por <br><br>, criando respiro visual no email
2. Cada frase deve ser curta e objetiva (máximo 2 linhas). Não agrupe várias ideias em uma mesma frase
3. Use <strong>texto</strong> para destacar termos importantes. NÃO aplique cores no texto. O texto normal do email usará a cor padrão, deixando cores mais claras apenas para os botões.
4. NÃO use bullets, listas ou emojis
5. NÃO inicie com "Olá" ou qualquer saudação (já está no template HTML)
6. Tom jovem mas profissional, inspirador e institucional
7. Sempre relacione o tema com o Vestibular FGV e a oportunidade de estudar na FGV
8. PROIBIDO usar travessões (– ou —) em qualquer hipótese. Substitua por vírgula, ponto ou reescreva a frase sem o travessão
9. O mote da campanha é: "{mote}"
10. LINKS: NUNCA exiba URLs cruas no texto. Todo link deve ser clicável com texto-âncora descritivo e em negrito, usando o formato (Use o azul escuro padrão, independente da URL):
    <a href="URL" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>texto descritivo</strong></a>
    Exemplos corretos:
    - "Acesse a página de <a href="https://educacao-executiva.fgv.br/cursos/Gratuitos" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>cursos gratuitos</strong></a> e comece sua jornada."
    - "Confira o <a href="https://vestibular.fgv.br/blog/mitos-e-verdades" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>artigo completo sobre mitos e verdades</strong></a>."
    - "Conheça os <a href="https://vestibular.fgv.br/cursos" target="_blank" style="color:#003f7b; text-decoration:underline;"><strong>cursos disponíveis</strong></a> e encontre o que combina com você."
    Exemplos ERRADOS (NUNCA faça isso):
    - "Acesse https://vestibular.fgv.br/cursos" (URL crua exposta)
    - "Saiba mais em vestibular.fgv.br/blog" (URL sem tag de link)
    - "Clique aqui: https://educacao-executiva.fgv.br/cursos/Gratuitos" (URL exposta após dois-pontos)
{orientacao_video}{bloco_instrucoes_especiais}
FORMATO DE SAÍDA:
Retorne APENAS as frases separadas por <br><br>, sem saudação, sem assinatura, sem marcadores de código.

EXEMPLO CORRETO DE FORMATO:
A abertura das inscrições para o Vestibular FGV está chegando, e com ela a chance de transformar seu futuro.<br><br>Prepare-se para dar o primeiro passo rumo a uma formação de excelência em uma das instituições mais renomadas do país.<br><br>Fique atento: essa é a oportunidade de começar a fazer sua história em um ambiente que valoriza o conhecimento e a inovação.
"""

    user_message = f"Gere o conteúdo do email sobre o tema '{tema}' para a régua Avise-me do Vestibular FGV."
    if conteudo_referencia:
        user_message += f"\n\nConteúdo de referência para basear o texto:\n{conteudo_referencia[:3000]}"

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

        # Remover travessões (en dash e em dash) em qualquer contexto
        conteudo = re.sub(r'\s*[–—]\s*', ', ', conteudo)

        # Garantir formatação de parágrafos
        conteudo = garantir_paragrafos(conteudo)

        return conteudo

    except Exception as e:
        print(f"    [ERRO] Erro ao gerar conteúdo: {e}")
        return None


def garantir_paragrafos(texto: str) -> str:
    """Garante que cada frase esteja separada por <br><br>, preservando o respiro visual."""
    if not texto:
        return texto

    # Remover tags <p> extras
    texto = re.sub(r'</?p[^>]*>', '', texto)

    # Normalizar breaks
    texto = texto.replace('<br/>', '<br>')
    texto = texto.replace('<br />', '<br>')
    texto = texto.replace('\n', ' ')

    # Normalizar múltiplos breaks consecutivos
    texto = re.sub(r'(<br>\s*){3,}', '<br><br>', texto)

    # Se já tem <br><br>, preservar a estrutura com 2 ou mais blocos
    if '<br><br>' in texto:
        partes = [p.strip() for p in texto.split('<br><br>') if p.strip()]
        if len(partes) >= 2:
            return '<br><br>'.join(partes)
        texto = partes[0] if partes else texto

    # Sem <br><br>: dividir por frases e colocar cada uma em sua própria linha
    texto = texto.replace('<br>', ' ')
    texto = re.sub(r'\s+', ' ', texto).strip()

    frases = []
    for parte in re.split(r'(?<=[.!?])\s+', texto):
        parte = parte.strip()
        if parte:
            frases.append(parte)

    if len(frases) >= 2:
        return '<br><br>'.join(frases)

    # Fallback: dividir ao meio
    metade = len(texto) // 2
    return f"{texto[:metade].strip()}<br><br>{texto[metade:].strip()}"


def aplicar_icones_mitos_verdades(conteudo: str) -> str:
    """Apply colored icons to MITO and VERDADE labels."""
    if not conteudo:
        return conteudo

    mito_repl = (
        '<span style="color:#D83A3A;font-weight:bold;">'
        '<span style="font-size:17px;line-height:22px;">&#10007;</span> MITO:</span> '
    )
    verdade_repl = (
        '<span style="color:#1F9D55;font-weight:bold;">'
        '<span style="font-size:17px;line-height:22px;">&#10003;</span> VERDADE:</span> '
    )

    conteudo = re.sub(r'\bMITO:\s*', mito_repl, conteudo, flags=re.IGNORECASE)
    conteudo = re.sub(r'\bVERDADE:\s*', verdade_repl, conteudo, flags=re.IGNORECASE)
    return conteudo


# Mapeamento de URLs conhecidas para textos-âncora descritivos
MAPA_URLS_ANCORA = {
    "vestibular.fgv.br/cursos": "cursos disponíveis na FGV",
    "vestibular.fgv.br/blog/mitos-e-verdades": "artigo sobre mitos e verdades da FGV",
    "vestibular.fgv.br/blog": "blog do Vestibular FGV",
    "vestibular.fgv.br": "site do Vestibular FGV",
    "educacao-executiva.fgv.br/cursos/gratuitos": "cursos gratuitos da FGV",
    "portal.fgv.br/sobre-fgv/ranking": "rankings e avaliações da FGV",
    "portal.fgv.br": "Portal FGV",
}


def obter_texto_ancora(url: str) -> str:
    """Retorna um texto-âncora descritivo para a URL, ou gera um genérico."""
    url_lower = url.lower().rstrip("/")
    for fragmento, texto in MAPA_URLS_ANCORA.items():
        if fragmento in url_lower:
            return texto
    # Fallback: usar o domínio limpo como texto
    dominio = re.sub(r'https?://(www\.)?', '', url).split('/')[0]
    return dominio


def formatar_links_no_conteudo(conteudo: str) -> str:
    """
    Pós-processa o conteúdo gerado para garantir que:
    1. URLs cruas (não envolvidas em <a>) sejam convertidas em links clicáveis
    2. Links existentes (<a>) tenham <strong> no texto-âncora
    """
    if not conteudo:
        return conteudo

    # Padrão 1: Converter URLs cruas (não dentro de href="" ou <a>) em links clicáveis
    # Captura URLs que NÃO estão precedidas por href=" ou src="
    def substituir_url_crua(match):
        url = match.group(0)
        texto = obter_texto_ancora(url)
        return (
            f'<a href="{url}" target="_blank" '
            f'style="color:#003f7b; text-decoration:underline;">'
            f'<strong>{texto}</strong></a>'
        )

    # Substituir URLs cruas que não estejam dentro de atributos HTML
    conteudo = re.sub(
        r'(?<!href=")(?<!src=")(?<!href=\')(?<!src=\')(https?://[^\s<>"\']+)',
        substituir_url_crua,
        conteudo
    )

    # Padrão 2: Substituir domínios expostos sem protocolo (ex: vestibular.fgv.br/cursos)
    def substituir_dominio_cru(match):
        dominio_path = match.group(0)
        url_completa = f"https://{dominio_path}"
        texto = obter_texto_ancora(url_completa)
        return (
            f'<a href="{url_completa}" target="_blank" '
            f'style="color:#003f7b; text-decoration:underline;">'
            f'<strong>{texto}</strong></a>'
        )

    conteudo = re.sub(
        r'(?<!href=")(?<!/)(?<!/)((?:vestibular|portal|educacao-executiva)\.fgv\.br[^\s<>"\']*)',
        substituir_dominio_cru,
        conteudo
    )

    # Padrão 3: Garantir que links <a> existentes tenham <strong> no texto-âncora
    def adicionar_negrito_link(match):
        tag_abertura = match.group(1)
        conteudo_link = match.group(2)
        # Se já tem <strong>, não duplicar
        if '<strong>' in conteudo_link.lower():
            return f'{tag_abertura}{conteudo_link}</a>'
        return f'{tag_abertura}<strong>{conteudo_link}</strong></a>'

    conteudo = re.sub(
        r'(<a\s[^>]*>)((?:(?!</a>).)*)</a>',
        adicionar_negrito_link,
        conteudo,
        flags=re.DOTALL
    )

    return conteudo


# ============================================================================
# HTML TEMPLATE
# ============================================================================

def gerar_secao_video(url_fonte: str, url_thumb: str) -> str:
    """Gera a seção HTML de vídeo com thumbnail clicável."""
    if not url_fonte or not url_thumb:
        return ""

    return f'''<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="30"></td>
    <td width="540" height="20"></td>
    <td width="30"></td>
  </tr>
  <tr>
    <td width="30"></td>
    <td width="540" height="auto" align="center">
      <a href="{url_fonte}" target="_blank" style="border: 0;">
        <img src="{url_thumb}" width="540" height="auto" alt="Assista ao vídeo" style="display: block; border: 0;"/>
      </a>
    </td>
    <td width="30"></td>
  </tr>
  <tr>
    <td width="30"></td>
    <td width="540" height="20"></td>
    <td width="30"></td>
  </tr>
</table>'''


def gerar_html_template(tema_dados: Dict, conteudo: str, secao_video: str = "") -> str:
    """
    Gera o template HTML completo baseado na estrutura de referência do Vestibular FGV.

    Estrutura:
    1. Header
    2. Corpo do texto com saudação
    3. [Opcional] Seção de vídeo
    4. Botão CTA
    5. Disclaimer
    6. Footer (se disponível)
    7. Barra DICOM
    """

    # Resolver valores dinâmicos da planilha
    header_url = resolver_header(tema_dados.get("Header"))
    texto_cta = tema_dados.get("CTA", "Saiba mais")
    link_cta = tema_dados.get("Link CTA", "https://vestibular.fgv.br/cursos")
    footer_url = tema_dados.get("Footer")
    tulio_url = tema_dados.get("Túlio")
    tema = tema_dados.get("Tema", "Vestibular FGV")
    mote = tema_dados.get("Mote de Campanha", "Faça sua história. É para a vida toda, é FGV.")

    # Seção de footer dinâmico
    secao_footer = ""
    if footer_url:
        secao_footer = f'''<!--Rodape/Footer-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="600" height="auto"><img src="{footer_url}" style="display: block; border: 0;" alt="Vestibular FGV" width="600" height="auto"></td>
  </tr>
</table>
<!--Rodape/Footer-->'''

    # Seção de Túlio (WhatsApp) - mostrar quando houver
    secao_tulio = ""
    if tulio_url:
        secao_tulio = f'''<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">
  <tr>
    <td width="30" height="auto"></td>
    <td width="340" height="20"></td>
    <td width="30" height="20"></td>
    <td width="150" height="20"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="30"></td>
    <td width="340" align="left">
      <p style="font-family: Arial, verdana, sans-serif; color: #4D9AD6; font-size: 14px; line-height: 20px; margin: 0px; letter-spacing: 0.3px">Caso haja dúvidas, você poderá entrar em contato com a FGV pelo e-mail <a href="mailto:{EMAIL_CONTATO}" target="_blank" style="color: #4D9AD6; text-decoration: none;"><strong>{EMAIL_CONTATO}</strong></a> ou pelos telefones <strong style="color: #4D9AD6;">(11) 3799-7711</strong> (São Paulo e Grande São Paulo) ou <strong style="color: #4D9AD6;">0800 770 0423</strong> (demais localidades)</p>
    </td>
    <td width="30"></td>
    <td width="150">
      <a href="{WHATSAPP_URL}" target="_blank" style="border: 0;"><img src="{tulio_url}" style="display: block; border: 0;" alt="WhatsApp FGV" width="150" height="auto"/></a>
    </td>
    <td width="50"></td>
  </tr>
  <tr>
    <td width="30" height="auto"></td>
    <td width="340" height="20"></td>
    <td width="30" height="20"></td>
    <td width="150" height="20"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>'''

    return f'''<!DOCTYPE html>
<html>
<head>
<meta http-equiv="Content-Type" content="text/html;" charset="utf-8">
<title>VESTIBULAR FGV - {tema}</title>
</head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<!--Topo/Header-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="600" height="auto"><img src="{header_url}" style="display: block; border: 0;" alt="Vestibular FGV" width="600" height="auto"></td>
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
    <td width="540" align="left" style="font-family: Arial, Verdana, sans-serif; font-size: 15px; line-height: 22px; color: #555555; letter-spacing: -0.2px;">Olá, <strong style="color: #003f7b;">{CAMPO_NOME}</strong>, <br/>
      <br/>
      {conteudo}</td>
    <td width="30"></td>
  </tr>
</table>
<!--Conteudo/Texto-->
{secao_video}
<!--Botao CTA-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="200" height="30"></td>
    <td width="200" height="auto" align="center"></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="40"></td>
    <td width="200" height="40" align="center" bgcolor="#4D9AD6" style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 22px; color: #FFFFFF; letter-spacing: -0.0px;"><strong><a href="{link_cta}" target="_blank" style="text-decoration: none; color: #FFFFFF">{texto_cta.upper()}</a></strong></td>
    <td width="200" height="40"></td>
  </tr>
</table>
<!--Botao CTA-->
<!--Consideracao Final-->
<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#FEFEFE">
  <tr>
    <td width="30"></td>
    <td width="540" height="30"></td>
    <td width="30"></td>
  </tr>
  <tr>
    <td width="30"></td>
    <td width="540" align="center" style="font-family: Arial; font-size: 12px; line-height: 20px; color: #003f7b; margin: 0;">Caso não seja do seu interesse receber nossos informes,<br>pedimos que desconsidere esta mensagem.</td>
    <td width="30"></td>
  </tr>
  <tr>
    <td width="30"></td>
    <td width="540" height="20"></td>
    <td width="30"></td>
  </tr>
</table>
<!--Consideracao Final-->
{secao_tulio}
{secao_footer}
<!-- INICIO BARRA DICOM 2026 -->
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="600" height="1" bgcolor="#002d4d"></td>
  </tr>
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
<!-- FIM BARRA DICOM 2026 -->
</body>
</html>'''


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Função principal."""
    print("=" * 80)
    print("AGENTE EMAIL HTML - RÉGUA AVISE-ME (VESTIBULAR FGV)")
    print("=" * 80)
    print()

    # 1. Ler planilha
    print("[ETAPA 1] Lendo planilha de temas...")
    caminho_planilha = os.path.normpath(CAMINHO_PLANILHA)
    temas = ler_planilha(caminho_planilha)

    if not temas:
        print("[ERRO] Nenhum tema encontrado. Verifique a planilha.")
        return

    print(f"[OK] {len(temas)} temas carregados:")
    for i, t in enumerate(temas, 1):
        print(f"  {i}. {t.get('Tema', 'N/A')}")
    print()

    # 2. Configurar OpenAI
    print("[ETAPA 2] Configurando OpenAI...")
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return
    print()

    # 3. Criar pasta de saída
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída: {PASTA_SAIDA}")
    print()

    # 4. Gerar HTMLs
    print("=" * 80)
    print("GERANDO PEÇAS DE EMAIL")
    print("=" * 80)
    print()

    sucesso = 0
    erros = 0

    for i, tema_dados in enumerate(temas, 1):
        tema_nome = tema_dados.get("Tema", "Sem tema")
        tema_id = gerar_tema_id(tema_nome)

        print(f"[{i}/{len(temas)}] Processando: {tema_nome}")
        print(f"    Fonte: {tema_dados.get('Fonte', 'N/A')[:80]}")
        print(f"    Thumb: {'Sim' if tema_dados.get('Thumb') else 'Não'}")

        # Aplicar overrides de CTA das instruções especiais
        instrucoes = buscar_instrucoes_especiais(tema_id)
        if instrucoes.get("cta") and not tema_dados.get("CTA"):
            tema_dados = dict(tema_dados)  # cópia para não alterar o original
            tema_dados["CTA"] = instrucoes["cta"]
            print(f"    [INFO] CTA override aplicado: {instrucoes['cta']}")

        try:
            # Gerar conteúdo via OpenAI
            conteudo = gerar_conteudo_email(client, tema_dados)

            if "mitos_e_verdades" in tema_id:
                conteudo = aplicar_icones_mitos_verdades(conteudo)

            # Formatar links: converter URLs cruas em links clicáveis com negrito
            conteudo = formatar_links_no_conteudo(conteudo)

            if not conteudo:
                print(f"    [ERRO] Não foi possível gerar conteúdo")
                erros += 1
                print()
                continue

            # Gerar seção de vídeo se tiver thumb
            secao_video = ""
            thumb = tema_dados.get("Thumb")
            fonte = tema_dados.get("Fonte", "")
            if thumb and thumb.strip():
                # O link do vídeo é a própria fonte (Instagram/YouTube)
                secao_video = gerar_secao_video(fonte, thumb.strip())
                if secao_video:
                    print(f"    [OK] Seção de vídeo adicionada (thumb: {thumb[:50]})")

            # Gerar HTML completo
            html = gerar_html_template(tema_dados, conteudo, secao_video)

            # Processar HTML (assunto + meta + rodapé SFMC)
            html, assunto = processar_html_completo(html, client, tema=tema_nome)
            print(f"    [OK] Assunto: {assunto}")

            # Salvar arquivo
            nome_arquivo = f"Graduação_Geral_262-avise-me_27741_{tema_id.upper()}_avise-me_v0_Regular.html"
            caminho_saida = os.path.join(PASTA_SAIDA, nome_arquivo)

            with open(caminho_saida, 'w', encoding='utf-8') as f:
                f.write(html)

            print(f"    [OK] Salvo: {nome_arquivo}")
            sucesso += 1

        except Exception as e:
            print(f"    [ERRO] {e}")
            erros += 1

        print()

    # 5. Resumo final
    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de temas: {len(temas)}")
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
