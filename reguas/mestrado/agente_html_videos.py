#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente de Curadoria e Geração de Conteúdos em Vídeo - FGV
=========================================================

Este script analisa o banco de vídeos na aba "Vídeos" e cria conteúdos
HTML padronizados para cada programa, com vídeos embedded.

Tipos de vídeos:
- Depoimento Aluno
- Depoimento Coordenador do Programa
- Vídeo sobre o Programa
- Vídeo sobre a Escola
- Projeto de Pesquisa
- Fórum

Autor: Agente de IA - Curadoria de Vídeos
Data: 2026
"""

import os
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import pandas as pd
import openai
import requests
from bs4 import BeautifulSoup
import urllib3

from html_utils import processar_html_completo

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

PASTA_SAIDA = "HTML_VIDEOS"
ARQUIVO_EXCEL = "Banco_de_videos_e_thumbs_Mestradao.xlsx"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"
NOVA_URL_HEADER = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"
THUMB_GENERICA = "https://www18.fgv.br/mailing/IA_e_Inovacao/Comite_de_IA/thumb_generico.png"
EMAIL_CONTATO = "faleconosco@fgv.br"

CAMPO_NOME = "%%Nome%%"
CAMPO_NOME_CURSO = "%%Programa%% em %%Curso%%"
CAMPO_ESCOLA = "%%Escola%%"
CAMPO_URL_INSCRICAO = "%%URLInscricao%%"


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def extrair_youtube_id(url: str) -> Optional[str]:
    """Extrai o ID do vídeo do YouTube de uma URL."""
    if not url or 'youtube' not in str(url).lower():
        return None
    patterns = [
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/shorts/)([a-zA-Z0-9_-]{11})',
    ]
    for pattern in patterns:
        match = re.search(pattern, str(url))
        if match:
            return match.group(1)
    return None


def configurar_cliente_openai() -> Optional[openai.OpenAI]:
    """Configura o cliente OpenAI."""
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[AVISO] Arquivo de chave OpenAI não encontrado: {CAMINHO_CHAVE_OPENAI}")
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
        return None


def ler_planilha_videos() -> pd.DataFrame:
    """Lê a aba 'Vídeos' da planilha."""
    try:
        df = pd.read_excel(ARQUIVO_EXCEL, sheet_name='Vídeos')
        print(f"[OK] Planilha 'Vídeos' lida: {len(df)} registros")
        return df
    except Exception as e:
        print(f"[ERRO] Erro ao ler planilha: {e}")
        return pd.DataFrame()


def ler_planilha_programas() -> pd.DataFrame:
    """Lê a aba 'Programas' para obter dados adicionais."""
    try:
        df = pd.read_excel(ARQUIVO_EXCEL, sheet_name='Programas')
        return df
    except Exception as e:
        print(f"[AVISO] Erro ao ler aba Programas: {e}")
        return pd.DataFrame()


def limpar_nome_arquivo(nome: str) -> str:
    """Limpa o nome para usar como nome de arquivo."""
    nome = re.sub(r'[^\w\s-]', '', str(nome))
    nome = re.sub(r'\s+', '_', nome)
    return nome[:50]


def gerar_titulo_apresentacao(tipo_video: str, nome_programa: str) -> str:
    """
    Gera um título elegante e acolhedor para o email de vídeo.
    Transforma tipos secos em chamadas mais convidativas.
    
    Exemplos:
    - "Depoimento Aluno" → "Conheça a experiência de quem faz o Doutorado..."
    - "Vídeo sobre o Programa" → "Descubra o Doutorado Profissional..."
    """
    tipo_lower = tipo_video.lower().strip()
    
    # Mapeamento de tipos para títulos elegantes
    if 'depoimento aluno' in tipo_lower:
        return f"Conheça a experiência de quem faz o {nome_programa}"
    
    elif 'depoimento coordenador' in tipo_lower:
        return f"Uma mensagem do coordenador do {nome_programa}"
    
    elif 'vídeo sobre o programa' in tipo_lower or 'video sobre o programa' in tipo_lower:
        return f"Descubra o {nome_programa}"
    
    elif 'vídeo sobre a escola' in tipo_lower or 'video sobre a escola' in tipo_lower:
        return f"Conheça a escola que oferece o {nome_programa}"
    
    elif 'projeto de pesquisa' in tipo_lower:
        return f"Pesquisa e inovação no {nome_programa}"
    
    elif 'fórum' in tipo_lower or 'forum' in tipo_lower:
        return f"Debates e insights do {nome_programa}"
    
    else:
        # Fallback elegante para tipos não mapeados
        return f"Conheça mais sobre o {nome_programa}"


def garantir_paragrafos(texto: str) -> str:
    """
    Garante divisão em 2 parágrafos proporcionais com <br><br>.
    Esta função SEMPRE divide o texto em exatamente 2 parágrafos.
    """
    if not texto:
        return texto
    
    # Remover tags <p> extras que a IA pode ter gerado
    texto = re.sub(r'</?p[^>]*>', '', texto)
    
    # Normalizar breaks
    texto = texto.replace('<br/>', '<br>')
    texto = texto.replace('<br />', '<br>')
    texto = texto.replace('\n', ' ')
    
    # Se já tem <br><br>, verificar se são 2 parágrafos
    if '<br><br>' in texto:
        texto = re.sub(r'(<br>){3,}', '<br><br>', texto)
        partes = [p.strip() for p in texto.split('<br><br>') if p.strip()]
        
        # Se já tem 2 partes, retornar
        if len(partes) == 2:
            return '<br><br>'.join(partes)
        
        # Se tem mais de 2, agrupar em 2
        if len(partes) > 2:
            meio = len(partes) // 2
            p1 = ' '.join(partes[:meio]).strip()
            p2 = ' '.join(partes[meio:]).strip()
            return f"{p1}<br><br>{p2}"
        
        # Se tem apenas 1, tentar dividir mais
        texto = ' '.join(partes)
    
    # Se tem apenas <br> simples, remover e tratar como texto corrido
    texto = texto.replace('<br>', ' ')
    texto = re.sub(r'\s+', ' ', texto).strip()
    
    # FORÇAR divisão em 2 parágrafos proporcionais
    # Dividir por pontos finais
    frases = []
    for parte in texto.split('. '):
        parte = parte.strip()
        if parte:
            if not parte.endswith('.'):
                parte += '.'
            frases.append(parte)
    
    if len(frases) < 2:
        # Se poucas frases, dividir por caracteres
        total_chars = len(texto)
        meio = total_chars // 2
        p1 = texto[:meio].strip()
        p2 = texto[meio:].strip()
        return f"{p1}<br><br>{p2}"
    
    # Dividir frases em 2 grupos proporcionais
    meio = len(frases) // 2
    
    p1 = ' '.join(frases[:meio]).strip()
    p2 = ' '.join(frases[meio:]).strip()
    
    if p1 and p2:
        return f"{p1}<br><br>{p2}"
    
    # Fallback: dividir por caracteres
    total_chars = len(texto)
    meio = total_chars // 2
    p1 = texto[:meio].strip()
    p2 = texto[meio:].strip()
    return f"{p1}<br><br>{p2}"


# ============================================================================
# HTML TEMPLATE - IGUAL AOS OUTROS AGENTES
# ============================================================================

def gerar_html_video(titulo: str, conteudo: str, url_video: str = "", url_thumb: str = "") -> str:
    """
    Gera o template HTML para email com vídeo.
    Segue o padrão exato dos outros agentes FGV.
    Usa apenas botão padrão - quadro MPGC será tratado separadamente quando necessário.
    """
    
    # Seção de vídeo com thumbnail clicável
    secao_video = ""
    video_id = extrair_youtube_id(url_video)
    
    if video_id:
        # SEMPRE usar a thumb genérica passada, ou fallback para constante
        if url_thumb and url_thumb != 'nan' and str(url_thumb).startswith('http'):
            thumb_url = url_thumb
        else:
            thumb_url = THUMB_GENERICA
        
        secao_video = f'''<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="20"></td>
    <td width="500" height="20"></td>
    <td width="50" height="20"></td>
  </tr>
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="auto" align="center">
      <a href="{url_video}" target="_blank" style="border: 0; text-decoration: none;">
        <img src="{thumb_url}" width="480" height="270" alt="Assista ao vídeo" style="display: block; border: 0;"/>
      </a>
      <p style="font-family: Arial, verdana, sans-serif; color: #002D4B; font-size: 12px; margin: 10px 0 0 0; text-align: center;">Clique na imagem para assistir ao vídeo</p>
    </td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="50" height="20"></td>
    <td width="500" height="20"></td>
    <td width="50" height="20"></td>
  </tr>
</table>
'''
    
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
{secao_video}<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr>
    <td width="50" height="auto"></td>
    <td width="500" height="40"></td>
    <td width="50" height="auto"></td>
  </tr>
  <tr>
    <td width="200" height="auto"></td>
    <td width="200" height="45" bgcolor="#002D4D"><p style="font-family: Arial, Verdana, sans-serif; font-size: 18px; line-height: 21px; margin: 0px; text-align: center; color: #FFFFFF;"><strong><a href="{CAMPO_URL_INSCRICAO}" target="_blank" style="text-decoration: none; color: #FFFFFF;">INSCREVA-SE</a></strong></p></td>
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
# GERAÇÃO DE CONTEÚDO
# ============================================================================

def gerar_conteudo_video(client, video_info: Dict) -> str:
    """Gera conteúdo textual para o email do vídeo."""
    
    titulo_video = video_info.get('titulo', '')
    tipo_video = video_info.get('tipo', '')
    nome_programa = video_info.get('nome_programa', '')
    sigla = video_info.get('sigla', '')
    escola = video_info.get('escola', '')
    
    # Extrair nome da pessoa do título se houver (para depoimentos)
    nome_pessoa = ""
    if '|' in titulo_video:
        partes = titulo_video.split('|')
        for parte in partes:
            parte = parte.strip()
            # Se não contém palavras-chave de programa/mestrado/FGV, provavelmente é nome
            if not any(kw in parte.lower() for kw in ['mestrado', 'doutorado', 'fgv', 'profissional', 'acadêmico']):
                if len(parte.split()) <= 4:  # Nomes geralmente têm até 4 palavras
                    nome_pessoa = parte
                    break
    
    # Criar chamada para o vídeo
    if tipo_video.lower() == 'depoimento aluno':
        if nome_pessoa:
            chamada_video = f"Assista ao vídeo depoimento do(a) aluno(a) {nome_pessoa} do {nome_programa}"
        else:
            chamada_video = f"Assista ao vídeo depoimento de aluno(a) do {nome_programa}"
    elif tipo_video.lower() == 'depoimento coordenador do programa':
        chamada_video = f"Assista ao vídeo depoimento do coordenador do {nome_programa}"
    elif 'vídeo sobre o programa' in tipo_video.lower():
        chamada_video = f"Assista ao vídeo institucional sobre o {nome_programa}"
    elif 'projeto de pesquisa' in tipo_video.lower():
        chamada_video = f"Assista ao vídeo sobre projetos de pesquisa do {nome_programa}"
    else:
        chamada_video = f"Assista ao vídeo sobre o {nome_programa}"
    
    prompt = f"""
Crie o conteúdo de um email sobre o programa {nome_programa} ({sigla}) da {escola}.

CONTEXTO:
- Este email acompanha um vídeo do tipo: {tipo_video}
- NÃO mencione o título do vídeo no texto
- Foque em falar sobre o curso e seus benefícios

ESTRUTURA OBRIGATÓRIA - EXATAMENTE 2 PARÁGRAFOS:

Parágrafo 1 (3-4 linhas):
- Apresentar o programa {nome_programa} da {escola}
- Destacar a excelência e os diferenciais do curso
- Mencionar o impacto na carreira profissional
- Tom institucional e inspirador

Parágrafo 2 (2-3 linhas):
- Fazer a chamada para assistir ao vídeo
- USE EXATAMENTE esta frase no final: "{chamada_video}"
- O vídeo está logo abaixo no email

REGRAS CRÍTICAS:
- Retorne EXATAMENTE 2 parágrafos, separados por <br><br>
- NÃO mencione o título do vídeo (ex: "Mestrados FGV | Nome | ...")
- NÃO use tags <p> ou outros elementos HTML
- Use <font style="color:#002D4B;"><strong>texto</strong></font> para destacar termos importantes
- NÃO use travessões (–) ou emojis
- NÃO inicie com "Olá" pois a saudação já está no template
- Tom institucional, claro e inspirador
"""
    
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "Você é especialista em email marketing institucional para a FGV. Retorne APENAS o texto dos 2 parágrafos separados por <br><br>, sem saudação. Não mencione títulos de vídeos."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.4,
            max_tokens=800
        )
        
        conteudo = resp.choices[0].message.content.strip()
        
        # Limpar marcadores de código
        if '```html' in conteudo:
            conteudo = conteudo.split('```html')[1].split('```')[0].strip()
        elif '```' in conteudo:
            conteudo = conteudo.split('```')[1].split('```')[0].strip()
        
        # Remover travessões
        conteudo = conteudo.replace(' – ', '. ').replace(' — ', '. ')
        
        # Garantir formatação correta
        conteudo = garantir_paragrafos(conteudo)
        
        return conteudo
        
    except Exception as e:
        print(f"    [ERRO] Erro ao gerar conteúdo: {e}")
        return f"Convidamos você a assistir ao vídeo sobre o <font style=\"color:#002D4B;\"><strong>{nome_programa}</strong></font> da <font style=\"color:#002D4B;\"><strong>{escola}</strong></font>.<br><br>Este conteúdo foi preparado especialmente para apresentar os diferenciais e benefícios do programa, oferecendo uma visão completa da experiência acadêmica que aguarda você.<br><br>Assista ao vídeo abaixo e descubra como o programa pode transformar sua trajetória profissional. Estamos à disposição para esclarecer qualquer dúvida."


def salvar_html(nome_arquivo: str, conteudo_html: str) -> bool:
    """Salva o conteúdo HTML em arquivo."""
    try:
        caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
        with open(caminho, 'w', encoding='utf-8') as f:
            f.write(conteudo_html)
        print(f"    [OK] Salvo: {nome_arquivo}")
        return True
    except Exception as e:
        print(f"    [ERRO] Erro ao salvar {nome_arquivo}: {e}")
        return False


def processar_video(client, row: pd.Series) -> Optional[Dict]:
    """Processa um vídeo da planilha e gera o HTML."""
    
    titulo = str(row.get('Título', '')).strip()
    tipo = str(row.get('Tipo', '')).strip()
    nome_programa = str(row.get('Nome do Programa', '')).strip()
    sigla = str(row.get('Sigla', '')).strip()
    escola = str(row.get('Escola', '')).strip()
    link = str(row.get('Link', '')).strip()
    thumb_generica = str(row.get('Thumb generica', '')).strip()
    
    # Validar dados
    if not nome_programa or nome_programa == 'nan':
        return None
    
    # Ignorar vídeos com observações de que não podem ser usados
    if 'não podemos usar' in link.lower() or 'nao podemos usar' in link.lower():
        print(f"    [SKIP] Vídeo não pode ser usado: {titulo[:50]}")
        return None
    
    # Extrair apenas URL do link (remover observações)
    if 'http' in link:
        # Separar URL de observações (geralmente após ' -' ou ' –')
        url_match = re.search(r'(https?://[^\s]+)', link)
        if url_match:
            link = url_match.group(1)
    
    # Validar thumb genérica
    if not thumb_generica or thumb_generica == 'nan' or not thumb_generica.startswith('http'):
        thumb_generica = THUMB_GENERICA
    
    video_info = {
        'titulo': titulo,
        'tipo': tipo,
        'nome_programa': nome_programa,
        'sigla': sigla,
        'escola': escola,
        'link': link,
        'thumb_generica': thumb_generica
    }
    
    return video_info


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Função principal."""
    print("=" * 80)
    print("AGENTE DE CURADORIA E GERAÇÃO DE CONTEÚDOS EM VÍDEO - FGV")
    print("=" * 80)
    print()
    
    # Configurar cliente OpenAI
    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return
    
    # Ler planilha de vídeos
    df_videos = ler_planilha_videos()
    if df_videos.empty:
        print("[ERRO] Não foi possível ler a planilha de vídeos. Abortando.")
        return
    
    # Criar pasta de saída
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída: {PASTA_SAIDA}")
    print()
    
    # Contadores
    total = 0
    sucesso = 0
    erros = 0
    
    # Processar cada vídeo
    for idx, row in df_videos.iterrows():
        video_info = processar_video(client, row)
        
        if not video_info:
            continue
        
        total += 1
        
        print(f"[INFO] Processando: {video_info['sigla']} - {video_info['tipo']}")
        print(f"       Programa: {video_info['nome_programa']}")
        print(f"       Link: {video_info['link'][:60]}...")
        
        try:
            # Gerar conteúdo
            conteudo = gerar_conteudo_video(client, video_info)
            
            # Definir título do email - usar função de título elegante
            titulo_email = gerar_titulo_apresentacao(video_info['tipo'], video_info['nome_programa'])
            
            # Gerar HTML - USAR THUMB GENÉRICA DA PLANILHA
            html = gerar_html_video(
                titulo_email,
                conteudo,
                video_info['link'],
                video_info['thumb_generica']  # Sempre usar thumb genérica da planilha
            )
            
            # Processar HTML: gerar assunto, injetar meta e anexar rodapé
            html, _assunto = processar_html_completo(html, client, tema=video_info['nome_programa'])
            print(f"    [OK] Assunto: {_assunto}")

            # Nome do arquivo
            sigla_limpa = limpar_nome_arquivo(video_info['sigla'])
            tipo_limpo = limpar_nome_arquivo(video_info['tipo'])
            nome_arquivo = f"VIDEO_{sigla_limpa}_{tipo_limpo}.html"

            # Salvar
            if salvar_html(nome_arquivo, html):
                sucesso += 1
            else:
                erros += 1
            
        except Exception as e:
            print(f"    [ERRO] {e}")
            erros += 1
        
        print()
    
    # Resumo final
    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de vídeos processados: {total}")
    print(f"Sucesso: {sucesso}")
    print(f"Erros: {erros}")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()
    
    # Listar arquivos gerados
    if sucesso > 0:
        print("[INFO] Arquivos HTML gerados:")
        for arquivo in sorted(os.listdir(PASTA_SAIDA)):
            if arquivo.endswith('.html'):
                print(f"  - {arquivo}")


if __name__ == "__main__":
    main()
