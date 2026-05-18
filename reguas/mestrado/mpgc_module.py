# -*- coding: utf-8 -*-
"""
Módulo MPGC - Linhas de Atuação
================================

Este módulo contém as funções e constantes para gerar o quadro de linhas de atuação
do MPGC (Mestrado Profissional em Gestão para a Competitividade).

O quadro substitui o botão "INSCREVA-SE" apenas para o curso principal MPGC.
"""

import pandas as pd

# ========== QUADRO MPGC - LINHAS DE ATUAÇÃO ==========
# Este quadro substitui o botão INSCREVA-SE apenas para o curso principal MPGC
# (Mestrado Profissional em Gestão para a Competitividade)

MPGC_LINHAS_ATUACAO = [
    {"nome": "Gestão da Saúde", "url": "https://mestrado-doutorado.fgv.br/gestao-de-saude", "sigla": "MPGES", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/saude.png"},
    {"nome": "Gestão de Supply Chain", "url": "https://mestrado-doutorado.fgv.br/gestao-de-supply-chain", "sigla": "MPSC", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/supply.png"},
    {"nome": "Gestão de Pessoas", "url": "https://mestrado-doutorado.fgv.br/gestao-de-pessoas", "sigla": "MPGPE", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/pessoas.png"},
    {"nome": "Gestão de Marketing, Crescimento e Experiência do Consumidor", "url": "https://mestrado-doutorado.fgv.br/gestao-de-marketing", "sigla": "MPGMK", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/mkt.png"},
    {"nome": "Tecnologia da Informação", "url": "https://mestrado-doutorado.fgv.br/tecnologia-da-informacao", "sigla": "MPTI", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/ti.png"},
    {"nome": "Finanças e Controladoria", "url": "https://mestrado-doutorado.fgv.br/financas-e-controladoria", "sigla": "MPFC", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/financas.png"},
    {"nome": "Sustentabilidade", "url": "https://mestrado-doutorado.fgv.br/sustentabilidade", "sigla": "MPS", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/sustentabilidade.png"},
    {"nome": "Inovação Corporativa", "url": "https://mestrado-doutorado.fgv.br/inovacao-corporativa", "sigla": "MPGIC", "icone": "https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_dif/images/inovacao.png"},
]


def construir_url_mpgc_com_utm(url_base: str, sigla: str, tema_id: str = "TEMAS") -> str:
    """
    Constrói a URL da linha MPGC com os parâmetros UTM para tracking do Salesforce.
    
    Formato: {url}?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_{sigla}&utm_content=MPGC_{TEMA_ID}
    
    Args:
        url_base: URL base da linha de atuação
        sigla: Sigla do programa (ex: MPGES, MPSC, etc.)
        tema_id: ID do tema do email (ex: LINHAS_PESQUISA, DEPOIMENTO_ALUNO, etc.)
        
    Returns:
        URL completa com parâmetros UTM
    """
    # Converter tema_id para maiúsculas
    tema_upper = tema_id.upper()
    utm_params = f"utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_{sigla}&utm_content=MPGC_{tema_upper}"
    
    if '?' in url_base:
        return f"{url_base}&{utm_params}"
    else:
        return f"{url_base}?{utm_params}"


# URL da página oficial do MPGC
URL_MPGC_PRINCIPAL = "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade"
SIGLA_MPGC = "MPGC"


def gerar_quadro_mpgc_linhas(tema_id: str = "TEMAS") -> str:
    """
    Gera o HTML do quadro com as 8 linhas de atuação do MPGC + botão principal.
    
    Args:
        tema_id: ID do tema do email para usar no utm_content (ex: LINHAS_PESQUISA, DEPOIMENTO_ALUNO)
    """
    linhas_html = ""
    for linha in MPGC_LINHAS_ATUACAO:
        # Construir URL com parâmetros UTM
        url_com_utm = construir_url_mpgc_com_utm(linha['url'], linha['sigla'], tema_id)
        
        linhas_html += f"""
  <tr>
    <td width="40" align="center" style="padding: 8px 0;">
      <img src="{linha['icone']}" width="30" height="30" alt="{linha['nome']}" style="display: block; border: 0;"/>
    </td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">
      {linha['nome']}
    </td>
    <td width="130" align="center" style="padding: 8px 0;">
      <a href="{url_com_utm}" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;">INSCREVA-SE</a>
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>"""
    
    # Construir URL do botão principal do MPGC com UTM
    url_mpgc_com_utm = construir_url_mpgc_com_utm(URL_MPGC_PRINCIPAL, SIGLA_MPGC, tema_id)
    
    return f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>
<table width="500" border="0" cellpadding="0" cellspacing="0" align="center" style="border: 1px solid #E0E0E0;">
  <tr>
    <td colspan="3" style="font-family: Arial, sans-serif; font-size: 16px; color: #003A78; font-weight: bold; padding: 15px 10px; background-color: #F5F5F5;">
      CONHEÇA AS OITO LINHAS DE ATUAÇÃO:
    </td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#002D4D"></td></tr>
{linhas_html}
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{url_mpgc_com_utm}" target="_blank" style="text-decoration: none; color: #FFFFFF;">INSCREVA-SE</a></strong></p></td>
    <td width="200" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="30"></td>
    <td width="50" height="auto"></td>
  </tr>
</table>"""


def is_mpgc_principal(nome_curso: str) -> bool:
    """
    Verifica se o curso é exatamente MPGC principal (sem sub-linha).
    Retorna True apenas para "Mestrado Profissional em Gestão para a Competitividade"
    e NÃO para as sub-linhas como "MPGC - Gestão de Pessoas".
    """
    if not nome_curso or (isinstance(nome_curso, float) and pd.isna(nome_curso)):
        return False
    nome_normalizado = str(nome_curso).strip().lower()
    # Deve conter "gestão para a competitividade" mas NÃO deve ter " - " (indicador de sub-linha)
    return "gestão para a competitividade" in nome_normalizado and " - " not in str(nome_curso)


def is_mpgc_linha(nome_curso: str) -> bool:
    """
    Verifica se o curso é uma linha/sub-linha do MPGC.
    Retorna True para cursos como "MPGC - Gestão de Pessoas", "Gestão de Marketing - MPGC", etc.
    """
    if not nome_curso or (isinstance(nome_curso, float) and pd.isna(nome_curso)):
        return False
    nome_normalizado = str(nome_curso).strip().lower()
    
    # Verificar se contém indicadores de MPGC
    eh_mpgc = "mpgc" in nome_normalizado or "gestão para a competitividade" in nome_normalizado
    
    if not eh_mpgc:
        return False
    
    # Verificar se é uma sub-linha (contém nomes de linhas específicas)
    for linha in MPGC_LINHAS_ATUACAO:
        nome_linha = linha['nome'].lower()
        if nome_linha in nome_normalizado:
            return True
    
    return False


def get_url_mpgc_linha(nome_curso: str) -> str:
    """
    Retorna a URL específica da linha MPGC baseada no nome do curso.
    Se o curso for uma sub-linha do MPGC, retorna a URL correspondente.
    Se não encontrar, retorna None.
    
    Args:
        nome_curso: Nome do curso (ex: "MPGC - Gestão de Pessoas", "Gestão da Saúde - MPGC")
    
    Returns:
        URL da página da linha ou None se não for uma linha MPGC
    """
    if not nome_curso or (isinstance(nome_curso, float) and pd.isna(nome_curso)):
        return None
    
    nome_normalizado = str(nome_curso).strip().lower()
    
    # Mapeamento de palavras-chave para URLs
    mapeamento_linhas = {
        "saúde": "https://mestrado-doutorado.fgv.br/gestao-da-saude",
        "saude": "https://mestrado-doutorado.fgv.br/gestao-da-saude",
        "supply chain": "https://mestrado-doutorado.fgv.br/gestao-de-supply-chain",
        "supply": "https://mestrado-doutorado.fgv.br/gestao-de-supply-chain",
        "pessoas": "https://mestrado-doutorado.fgv.br/gestao-de-pessoas",
        "marketing": "https://mestrado-doutorado.fgv.br/gestao-de-marketing",
        "experiência do consumidor": "https://mestrado-doutorado.fgv.br/gestao-de-marketing",
        "crescimento": "https://mestrado-doutorado.fgv.br/gestao-de-marketing",
        "tecnologia da informação": "https://mestrado-doutorado.fgv.br/tecnologia-da-informacao",
        "tecnologia": "https://mestrado-doutorado.fgv.br/tecnologia-da-informacao",
        "ti": "https://mestrado-doutorado.fgv.br/tecnologia-da-informacao",
        "finanças": "https://mestrado-doutorado.fgv.br/financas-e-controladoria",
        "financas": "https://mestrado-doutorado.fgv.br/financas-e-controladoria",
        "controladoria": "https://mestrado-doutorado.fgv.br/financas-e-controladoria",
        "sustentabilidade": "https://mestrado-doutorado.fgv.br/sustentabilidade",
        "inovação": "https://mestrado-doutorado.fgv.br/inovacao-corporativa",
        "inovacao": "https://mestrado-doutorado.fgv.br/inovacao-corporativa",
    }
    
    # Verificar qual linha corresponde ao nome do curso
    for palavra_chave, url in mapeamento_linhas.items():
        if palavra_chave in nome_normalizado:
            return url
    
    return None


def atualizar_urls_icones(novas_urls: dict) -> None:
    """
    Atualiza as URLs dos ícones no quadro MPGC.
    
    Args:
        novas_urls: Dicionário com as novas URLs, ex:
            {"ICON_GESTAO_SAUDE": "https://...", "ICON_SUPPLY_CHAIN": "https://..."}
    """
    global MPGC_LINHAS_ATUACAO
    for linha in MPGC_LINHAS_ATUACAO:
        for placeholder, url in novas_urls.items():
            if placeholder in linha['icone']:
                linha['icone'] = url
                break

