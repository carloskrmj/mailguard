#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML Utilities Module
=====================

Módulo de utilitários compartilhados para os agentes de geração de HTML.

Funcionalidades:
- Geração de linha de assunto usando OpenAI
- Inserção de rodapé de rastreamento SFMC
- Injeção de meta tag com assunto

Autor: Agente de Email Marketing
Data: 2026
"""

import re
from typing import Optional
import openai


# ============================================================================
# CÓDIGO DE RASTREAMENTO SFMC
# ============================================================================

RODAPE_RASTREAMENTO = '''<custom name="opencounter" type="tracking"/>
<p>
      &nbsp;
    </p>
  
  <table cellpadding="2" cellspacing="0" ID="Table5" Border=0 width="100%">
    <tr><td align="center"><font face="Arial, sans-serif" color="#444444" size="1">Este e-mail foi enviado por: <b>%%Member_Busname%%</b><br>%%Member_Addr%% %%Member_City%%, %%Member_State%%, %%Member_PostalCode%%, %%Member_Country%%<br><br>

 
 Para visualizar este e-mail como página da web, acesse <a href="%%view_email_url%%"> aqui</a>.<br><br>
 Acesse <a href="%%profile_center_url%%">aqui</a> para atualizar seus dados conosco.<br><br>

  Caso não queira mais receber nossos e-mails, clique <a href="%%unsub_center_url%%" alias="Unsubscribe">aqui</a>.
      </font>
      </td></tr>
  </table>
    <p>
      &nbsp;
    </p>'''


# ============================================================================
# FUNÇÕES DE GERAÇÃO DE ASSUNTO
# ============================================================================

def gerar_linha_assunto(conteudo_html: str, client: openai.OpenAI, tema: str = "") -> str:
    """
    Gera uma linha de assunto para o email usando OpenAI.
    
    Args:
        conteudo_html: Conteúdo HTML do email.
        client: Cliente OpenAI configurado.
        tema: Tema opcional para contextualizar a geração.
    
    Returns:
        Linha de assunto gerada (máximo 60 caracteres).
    """
    # Extrair texto visível do HTML para análise
    texto_limpo = re.sub(r'<[^>]+>', ' ', conteudo_html)
    texto_limpo = re.sub(r'\s+', ' ', texto_limpo).strip()
    texto_limpo = texto_limpo[:1500]  # Limitar para não exceder tokens
    
    prompt_sistema = """Você é um especialista em email marketing para a FGV (Fundação Getulio Vargas).
Sua tarefa é criar uma linha de assunto (subject line) atraente e profissional para emails de cursos de Mestrado e Doutorado.

REGRAS:
1. Máximo 60 caracteres
2. Tom profissional e institucional
3. Incluir a sigla FGV quando possível
4. Criar urgência ou curiosidade sem ser sensacionalista
5. Não usar emojis
6. Não usar pontuação excessiva (!!!, ???)
7. Retornar APENAS a linha de assunto, sem explicações"""

    prompt_usuario = f"Crie uma linha de assunto para este email:\n\nTema: {tema}\n\nConteúdo:\n{texto_limpo}"
    
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": prompt_sistema},
                {"role": "user", "content": prompt_usuario}
            ],
            temperature=0.6,
            max_tokens=50
        )
        
        assunto = resp.choices[0].message.content.strip()
        
        # Remover aspas se existirem
        assunto = assunto.strip('"').strip("'")
        
        # Garantir que não exceda 60 caracteres
        if len(assunto) > 60:
            assunto = assunto[:57] + "..."
        
        return assunto
        
    except Exception as e:
        print(f"[AVISO] Erro ao gerar assunto: {e}")
        # Fallback baseado no tema
        if tema:
            return f"FGV Mestrado: {tema}"
        return "FGV - Oportunidade de Mestrado e Doutorado"


# ============================================================================
# FUNÇÕES DE MANIPULAÇÃO DE HTML
# ============================================================================

def get_rodape_rastreamento() -> str:
    """Retorna o código HTML do rodapé de rastreamento SFMC."""
    return RODAPE_RASTREAMENTO


def anexar_rodape(html: str) -> str:
    """
    Anexa o rodapé de rastreamento ao final do HTML, antes de </body>.
    
    Args:
        html: Conteúdo HTML original.
    
    Returns:
        HTML com o rodapé anexado.
    """
    rodape = get_rodape_rastreamento()
    
    # Verificar se já tem o rodapé (evitar duplicação)
    if 'opencounter' in html.lower():
        print("[INFO] Rodapé de rastreamento já presente no HTML.")
        return html
    
    # Inserir antes de </body>
    if '</body>' in html.lower():
        # Encontrar a posição de </body> (case-insensitive)
        match = re.search(r'</body>', html, re.IGNORECASE)
        if match:
            pos = match.start()
            return html[:pos] + rodape + '\n' + html[pos:]
    
    # Se não tem </body>, inserir antes de </html>
    if '</html>' in html.lower():
        match = re.search(r'</html>', html, re.IGNORECASE)
        if match:
            pos = match.start()
            return html[:pos] + rodape + '\n' + html[pos:]
    
    # Se não tem nem </body> nem </html>, anexar ao final
    return html + '\n' + rodape


def injetar_meta_assunto(html: str, assunto: str) -> str:
    """
    Injeta uma meta tag com o assunto no <head> do HTML.
    
    Args:
        html: Conteúdo HTML original.
        assunto: Linha de assunto a ser injetada.
    
    Returns:
        HTML com a meta tag de assunto.
    """
    # Escapar aspas no assunto para evitar quebra do HTML
    assunto_escapado = assunto.replace('"', '&quot;')
    
    meta_tag = f'<meta name="subject" content="{assunto_escapado}">'
    
    # Verificar se já existe meta de assunto
    if 'name="subject"' in html.lower():
        # Substituir o existente
        html = re.sub(
            r'<meta\s+name=["\']subject["\']\s+content=["\'][^"\']*["\'][^>]*>',
            meta_tag,
            html,
            flags=re.IGNORECASE
        )
        return html
    
    # Inserir após <head> ou após <meta charset>
    if '<head>' in html.lower():
        match = re.search(r'<head[^>]*>', html, re.IGNORECASE)
        if match:
            pos = match.end()
            return html[:pos] + '\n' + meta_tag + html[pos:]
    
    # Se não tem <head>, inserir após <!doctype> ou no início
    if '<!doctype' in html.lower():
        match = re.search(r'<!doctype[^>]*>', html, re.IGNORECASE)
        if match:
            pos = match.end()
            return html[:pos] + '\n<head>\n' + meta_tag + '\n</head>' + html[pos:]
    
    # Fallback: inserir no início
    return meta_tag + '\n' + html


def extrair_assunto_do_html(html: str) -> Optional[str]:
    """
    Extrai a linha de assunto da meta tag do HTML.
    
    Args:
        html: Conteúdo HTML.
    
    Returns:
        Linha de assunto ou None se não encontrada.
    """
    # Procurar por meta name="subject"
    match = re.search(
        r'<meta\s+name=["\']subject["\']\s+content=["\']([^"\']+)["\']',
        html,
        re.IGNORECASE
    )
    
    if match:
        assunto = match.group(1)
        # Desfazer escape de aspas
        assunto = assunto.replace('&quot;', '"')
        return assunto
    
    # Fallback: tentar extrair do <title>
    match = re.search(r'<title>([^<]+)</title>', html, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    return None


def injetar_alias_links(html: str, sigla: str) -> str:
    """
    Adiciona atributo alias nos links <a> do HTML para rastreamento no SFMC.
    
    Links que já possuem alias (como Unsubscribe) não são alterados.
    
    Args:
        html: Conteúdo HTML do email.
        sigla: Sigla do curso para usar como alias (ex: MPGC, MPA).
    
    Returns:
        HTML com alias injetado nos links.
    """
    if not sigla:
        return html
    
    def adicionar_alias(match):
        tag_completa = match.group(0)
        # Não alterar links que já têm alias
        if 'alias=' in tag_completa.lower():
            return tag_completa
        # Inserir alias antes do fechamento da tag <a>
        return tag_completa.replace('>', f' alias="{sigla}">', 1)
    
    # Encontrar todas as tags <a ...> (sem fechar)
    html = re.sub(r'<a\s[^>]*>', adicionar_alias, html, flags=re.IGNORECASE)
    
    return html


def processar_html_completo(
    html: str,
    client: openai.OpenAI,
    tema: str = "",
    gerar_assunto: bool = True
) -> tuple[str, str]:
    """
    Processa o HTML completo: gera assunto, injeta meta e anexa rodapé.
    
    Args:
        html: Conteúdo HTML original.
        client: Cliente OpenAI configurado.
        tema: Tema para contextualizar a geração do assunto.
        gerar_assunto: Se True, gera novo assunto. Se False, tenta extrair existente.
    
    Returns:
        Tupla (html_processado, assunto).
    """
    # Gerar ou extrair assunto
    if gerar_assunto:
        assunto = gerar_linha_assunto(html, client, tema)
    else:
        assunto = extrair_assunto_do_html(html) or gerar_linha_assunto(html, client, tema)
    
    # Injetar meta tag com assunto
    html = injetar_meta_assunto(html, assunto)
    
    # Anexar rodapé de rastreamento
    html = anexar_rodape(html)
    
    return html, assunto
