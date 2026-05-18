#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Email HTML - Áreas de Conhecimento
==========================================

Este script:
1. Lê o arquivo Excel com dados das áreas de conhecimento
2. Busca conteúdo das URLs (URL PARA CONSULTA e FONTE COMPLEMENTAR)
3. Gera emails HTML com conteúdo criado pela IA baseado nos dados das páginas
4. Usa o header específico de cada área (coluna HEADER PARA AJUSTAR)
5. Inclui vídeo acima dos botões com thumbnail genérica
6. Cria botões separados por praça (São Paulo, Rio de Janeiro, etc.)

Autor: Agente de Email Marketing - Áreas de Conhecimento
Data: 2025
"""

import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import openai
import pandas as pd
import unicodedata
import re
import requests
from bs4 import BeautifulSoup
import urllib3
from io import BytesIO
import base64
import struct
from html_utils import processar_html_completo

# Tentar importar Pillow para processamento de imagens
try:
    from PIL import Image, ImageFilter
    PILLOW_DISPONIVEL = True
except ImportError:
    PILLOW_DISPONIVEL = False
    print("[AVISO] Pillow não instalado. Instale com: pip install Pillow")

# Suprimir avisos de SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def converter_para_base64_data_uri(caminho_arquivo: str) -> str:
    """
    Converte um arquivo de imagem local para uma Data URI Base64.
    Isso permite embutir a imagem diretamente no HTML.
    
    Args:
        caminho_arquivo: Caminho do arquivo de imagem local
        
    Returns:
        Data URI no formato 'data:image/png;base64,...' ou o caminho original se falhar
    """
    try:
        if not os.path.exists(caminho_arquivo):
            return caminho_arquivo
        
        # Determinar o tipo MIME
        extensao = os.path.splitext(caminho_arquivo)[1].lower()
        tipos_mime = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp'
        }
        tipo_mime = tipos_mime.get(extensao, 'image/png')
        
        # Ler e codificar em Base64
        with open(caminho_arquivo, 'rb') as f:
            conteudo = f.read()
        
        base64_encoded = base64.b64encode(conteudo).decode('utf-8')
        
        # Retornar como Data URI
        data_uri = f"data:{tipo_mime};base64,{base64_encoded}"
        print(f"[OK] Imagem convertida para Base64 ({len(base64_encoded)} caracteres)")
        
        return data_uri
        
    except Exception as e:
        print(f"[AVISO] Erro ao converter para Base64: {e}")
        return caminho_arquivo


def processar_header_imagem(url_header: str, nome_area: str) -> str:
    """
    Processa a imagem do header para converter de formato quadrado (1080x1080)
    para formato retangular de email (600x330), usando efeito espelho para
    estender o fundo sem esticar a imagem.

    Args:
        url_header: URL da imagem original (quadrada)
        nome_area: Nome da área para salvar o arquivo

    Returns:
        Caminho ou URL da imagem processada
    """
    if not PILLOW_DISPONIVEL:
        print("[AVISO] Pillow não disponível - usando imagem original")
        return url_header

    if not url_header or pd.isna(url_header) or not str(url_header).strip().startswith('http'):
        return url_header

    try:
        # Criar pasta para headers processados
        os.makedirs(PASTA_HEADERS, exist_ok=True)

        # Nome do arquivo de saída
        nome_seguro = nome_area.replace('/', '-').replace('\\', '-').replace(':', '-')
        nome_seguro = nome_seguro.replace('*', '').replace('?', '').replace('"', '')
        nome_seguro = nome_seguro.replace('<', '').replace('>', '').replace('|', '')
        nome_seguro = nome_seguro.replace(' ', '_')
        caminho_saida = os.path.join(PASTA_HEADERS, f"header_{nome_seguro}.png")

        # Verificar se já foi processado
        if os.path.exists(caminho_saida):
            print(f"[INFO] Header já processado: {caminho_saida}")
            return caminho_saida

        print(f"[INFO] Baixando header de: {url_header}")

        # Baixar imagem
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        }
        response = requests.get(url_header, headers=headers, timeout=30, verify=False)
        response.raise_for_status()

        # Abrir imagem
        img_original = Image.open(BytesIO(response.content))
        largura_orig, altura_orig = img_original.size
        print(f"[INFO] Imagem original: {largura_orig}x{altura_orig}")

        # Se a imagem já estiver no formato correto ou próximo, apenas redimensionar
        proporcao_orig = largura_orig / altura_orig
        proporcao_alvo = HEADER_LARGURA / HEADER_ALTURA  # 600/330 = ~1.82

        if proporcao_orig >= proporcao_alvo * 0.9:
            # Imagem já é retangular o suficiente - apenas redimensionar
            print("[INFO] Imagem já tem proporção adequada - redimensionando...")
            img_final = img_original.resize((HEADER_LARGURA, HEADER_ALTURA), Image.LANCZOS)
        else:
            # Imagem é quadrada ou mais alta que larga - precisa estender com espelho
            print("[INFO] Aplicando extensão com efeito espelho...")

            # Primeiro, redimensionar mantendo proporção para a altura alvo
            # Calcular largura proporcional para a altura alvo
            fator_escala = HEADER_ALTURA / altura_orig
            nova_largura = int(largura_orig * fator_escala)

            # Redimensionar a imagem original
            img_redimensionada = img_original.resize((nova_largura, HEADER_ALTURA), Image.LANCZOS)

            # Calcular quanto espaço falta nas laterais
            espaco_faltando = HEADER_LARGURA - nova_largura
            espaco_esquerda = espaco_faltando // 2
            espaco_direita = espaco_faltando - espaco_esquerda

            # Criar imagem final com a largura correta
            img_final = Image.new('RGB', (HEADER_LARGURA, HEADER_ALTURA))

            # Colar a imagem redimensionada no centro
            img_final.paste(img_redimensionada, (espaco_esquerda, 0))

            # Criar extensões usando apenas pixels de borda (sem pegar conteúdo)
            # IMPORTANTE: Pegar apenas 5 pixels da borda extrema para evitar capturar texto/imagens
            LARGURA_FAIXA_BORDA = 5  # Apenas 5 pixels da borda extrema
            
            if espaco_esquerda > 0:
                # Pegar apenas os primeiros 5 pixels da borda esquerda (fundo puro)
                faixa_borda = img_redimensionada.crop((0, 0, LARGURA_FAIXA_BORDA, HEADER_ALTURA))
                
                # Calcular a cor média de cada linha para criar um gradiente suave
                # Isso evita padrões de repetição
                extensao_esquerda = Image.new('RGB', (espaco_esquerda, HEADER_ALTURA))
                
                for y in range(HEADER_ALTURA):
                    # Pegar a cor média dos pixels da borda nessa linha
                    cores = [faixa_borda.getpixel((x, y)) for x in range(LARGURA_FAIXA_BORDA)]
                    cor_media = tuple(int(sum(c[i] for c in cores) / len(cores)) for i in range(3))
                    
                    # Preencher toda a linha com essa cor
                    for x in range(espaco_esquerda):
                        extensao_esquerda.putpixel((x, y), cor_media)
                
                # Aplicar blur pesado para suavizar
                extensao_esquerda = extensao_esquerda.filter(ImageFilter.GaussianBlur(radius=15))
                
                # Colar a extensão à esquerda
                img_final.paste(extensao_esquerda, (0, 0))

            if espaco_direita > 0:
                # Pegar apenas os últimos 5 pixels da borda direita (fundo puro)
                faixa_borda = img_redimensionada.crop((nova_largura - LARGURA_FAIXA_BORDA, 0, nova_largura, HEADER_ALTURA))
                
                # Calcular a cor média de cada linha para criar um gradiente suave
                extensao_direita = Image.new('RGB', (espaco_direita, HEADER_ALTURA))
                
                for y in range(HEADER_ALTURA):
                    # Pegar a cor média dos pixels da borda nessa linha
                    cores = [faixa_borda.getpixel((x, y)) for x in range(LARGURA_FAIXA_BORDA)]
                    cor_media = tuple(int(sum(c[i] for c in cores) / len(cores)) for i in range(3))
                    
                    # Preencher toda a linha com essa cor
                    for x in range(espaco_direita):
                        extensao_direita.putpixel((x, y), cor_media)
                
                # Aplicar blur pesado para suavizar
                extensao_direita = extensao_direita.filter(ImageFilter.GaussianBlur(radius=15))
                
                # Colar a extensão à direita
                img_final.paste(extensao_direita, (espaco_esquerda + nova_largura, 0))

            # Aplicar um leve desfoque nas bordas para suavizar a transição entre imagem e extensão
            try:
                # Criar máscara de gradiente para suavizar as transições
                mascara = Image.new('L', (HEADER_LARGURA, HEADER_ALTURA), 255)
                
                # Gradiente suave nas bordas de transição
                largura_gradiente = 30
                for y in range(HEADER_ALTURA):
                    for x in range(HEADER_LARGURA):
                        # Transição esquerda
                        if espaco_esquerda - largura_gradiente < x < espaco_esquerda + largura_gradiente:
                            dist = abs(x - espaco_esquerda)
                            valor = int((dist / largura_gradiente) * 255)
                            mascara.putpixel((x, y), min(255, valor))
                        
                        # Transição direita
                        borda_dir = espaco_esquerda + nova_largura
                        if borda_dir - largura_gradiente < x < borda_dir + largura_gradiente:
                            dist = abs(x - borda_dir)
                            valor = int((dist / largura_gradiente) * 255)
                            mascara.putpixel((x, y), min(255, valor))
                
                # Aplicar blur na imagem
                img_blur = img_final.filter(ImageFilter.GaussianBlur(radius=5))
                
                # Combinar imagem original com blur usando máscara
                img_final = Image.composite(img_final, img_blur, mascara)
            except Exception as e:
                print(f"[AVISO] Não foi possível suavizar bordas: {e}")

        # Salvar imagem processada
        img_final.save(caminho_saida, 'PNG', quality=95)
        print(f"[OK] Header processado salvo: {caminho_saida}")

        return caminho_saida

    except Exception as e:
        print(f"[ERRO] Erro ao processar header: {e}")
        import traceback
        traceback.print_exc()
        return url_header

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Pasta de saída
PASTA_SAIDA = "HTML_AREAS_CONHECIMENTO"

# Pasta para headers processados
PASTA_HEADERS = "HTML_AREAS_CONHECIMENTO/headers_processados"

# Dimensões do header para email (retangular)
HEADER_LARGURA = 600
HEADER_ALTURA = 330

# URL da thumb genérica para vídeos
URL_THUMB_GENERICA = "https://www18.fgv.br/mailing/IA_e_Inovacao/Comite_de_IA/thumb_generico.png"

# Email de contato
EMAIL_CONTATO = "faleconosco@fgv.br"

# Caminho do arquivo Excel com dados das áreas de conhecimento
CAMINHO_EXCEL_AREAS = "areas_de_conhecimento.xlsx"

# Nome da aba com áreas de conhecimento
ABA_AREAS = "Áreas de Conhecimento"

# Nome da aba com programas (para buscar cursos por área)
ABA_PROGRAMAS = "Programas"

# Caminho do arquivo de chave OpenAI
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

# ============================================================================
# CONFIGURAÇÃO DE ÁREAS E CURSOS
# ============================================================================

# Áreas de conhecimento a serem EXCLUÍDAS do processamento
# (Ciência Política vai morrer, seus cursos foram redistribuídos)
AREAS_EXCLUIR = [
    "CIÊNCIA POLÍTICA",
    "CIENCIA POLITICA",
]

# Mapeamento COMPLETO de cursos por área de conhecimento
# Formato: {'NOME DA ÁREA': {'Praça': [{'nome': 'Nome do Curso', 'url': 'URL', 'sigla': 'SIGLA'}]}}
# URLs e siglas extraídas da planilha Banco_de_videos_e_thumbs_Mestradao.xlsx
CURSOS_POR_AREA = {
    "ADMINISTRAÇÃO PÚBLICA": {
        "São Paulo": [
            {'nome': 'Mestrado Profissional em Gestão e Políticas Públicas', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-e-politicas-publicas', 'sigla': 'MPGPP'},
            {'nome': 'Doutorado Profissional em Gestão e Políticas Públicas', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/sao-paulo/gestao-e-politicas-publicas', 'sigla': 'DPGPP'},
            {'nome': 'Mestrado Acadêmico em Administração Pública e Governo', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/sao-paulo/administracao-publica-e-governo', 'sigla': 'CMAPG'},
            {'nome': 'Doutorado Acadêmico em Administração Pública e Governo', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-academico/sao-paulo/administracao-publica-e-governo', 'sigla': 'CDAPG'},
        ],
        "Rio de Janeiro": [
            {'nome': 'Mestrado Profissional em Administração Pública', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/administracao-publica-turma-regular', 'sigla': 'MPAP'},
            {'nome': 'Doutorado Profissional em Administração Pública', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/rio-de-janeiro/administracao-publica', 'sigla': 'DPAP'},
            {'nome': 'Mestrado Profissional em Administração Pública - Modalidade Intensiva', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/administracao-publica-intensiva', 'sigla': 'MPAP'},
        ],
        "Brasília": [
            {'nome': 'Mestrado Acadêmico em Políticas Públicas e Governo', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/brasilia/politicas-publica-e-governo', 'sigla': 'MPPG'},
        ],
    },
    "ADMINISTRAÇÃO DE EMPRESAS": {
        "São Paulo": [
            {'nome': 'Mestrado Profissional em Administração', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/administracao', 'sigla': 'MPA'},
            {'nome': 'Mestrado Profissional em Gestão Internacional', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-internacional', 'sigla': 'MPGI'},
            {'nome': 'Mestrado Profissional em Gestão para a Competitividade', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-para-competitividade', 'sigla': 'MPGC'},
            {'nome': 'Mestrado Acadêmico em Administração de Empresas', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/sao-paulo/administracao-de-empresas', 'sigla': 'CMAE'},
            {'nome': 'Doutorado Acadêmico em Administração de Empresas', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-academico/sao-paulo/administracao-de-empresas', 'sigla': 'CDAE'},
            {'nome': 'Doutorado Profissional em Administração', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/sao-paulo/administracao', 'sigla': 'DPA'},
        ],
        "Rio de Janeiro": [
            {'nome': 'Mestrado Acadêmico em Administração', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/administracao', 'sigla': 'MARJ'},
            {'nome': 'Doutorado Acadêmico em Administração', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/administracao', 'sigla': 'DARJ'},
            {'nome': 'Master in Management', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/master-management', 'sigla': 'MIM'},
            {'nome': 'Mestrado Profissional em Gestão Empresarial - Turma Regular', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/gestao-empresarial', 'sigla': 'MGE'},
            {'nome': 'Mestrado Profissional em Gestão Empresarial - Turma Intensivo', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/gestao-empresarial-intensiva', 'sigla': 'MGE'},
        ],
    },
    "ECONOMIA E FINANÇAS": {
        "São Paulo": [
            {'nome': 'Mestrado Profissional em Finanças e Economia', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/financas-e-economia', 'sigla': 'MPE'},
            {'nome': 'Doutorado Profissional em Economia', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/sao-paulo/economia', 'sigla': 'DPE'},
            {'nome': 'Mestrado Acadêmico em Economia', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/sao-paulo/economia', 'sigla': 'CMEE'},
            {'nome': 'Doutorado Acadêmico em Economia', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-academico/sao-paulo/economia', 'sigla': 'CDEE'},
        ],
        "Rio de Janeiro": [
            {'nome': 'Mestrado Profissional em Economia e Finanças', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/economia-e-financas', 'sigla': 'MFEEM'},
            {'nome': 'Doutorado Profissional em Economia e Finanças', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/rio-de-janeiro/economia-e-financas', 'sigla': 'DPEF'},
            {'nome': 'Mestrado Acadêmico em Economia', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/economia', 'sigla': 'CMEAN'},
            {'nome': 'Doutorado Acadêmico em Economia', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/economia', 'sigla': 'CDE'},
        ],
        "Brasília": [
            {'nome': 'Mestrado Profissional em Economia e Finanças', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/brasilia/economia-e-financas', 'sigla': 'MPEB'},
            {'nome': 'Doutorado Profissional em Economia', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/brasilia/economia', 'sigla': 'CDEB'},
        ],
    },
    "DIREITO": {
        "São Paulo": [
            {'nome': 'Mestrado Profissional em Direito e Empreendimento', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/direito-e-empreendimento-0', 'sigla': 'MPD'},
            {'nome': 'Doutorado Profissional em Direito e Empreendimento', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/sao-paulo/direito-e-empreendimento', 'sigla': 'DPD'},
            {'nome': 'Mestrado Acadêmico em Direito e Desenvolvimento', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/sao-paulo/direito-e-desenvolvimento', 'sigla': 'MD'},
            {'nome': 'Doutorado Acadêmico em Direito e Desenvolvimento', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-academico/sao-paulo/direito-e-desenvolvimento', 'sigla': 'DAD'},
        ],
        "Rio de Janeiro": [
            {'nome': 'Mestrado Acadêmico em Direito da Regulação', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/direito-da-regulacao', 'sigla': 'MADR'},
            {'nome': 'Doutorado Acadêmico em Direito da Regulação', 'url': 'https://mestrado-doutorado.fgv.br/curso/outorado-academico/rio-de-janeiro/direito-da-regulacao', 'sigla': 'DADR'},
            {'nome': 'Mestrado Profissional em Direito dos Negócios e Arbitragem', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/direito-dos-negocios-e-arbitragem', 'sigla': 'MPDNA'},
        ],
    },
    "MATEMÁTICA": {
        "Rio de Janeiro": [
            {'nome': 'Mestrado Acadêmico em Matemática Aplicada e Ciência de Dados', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/matematica-aplicada-e-ciencia-de-dados', 'sigla': 'CMMMI'},
            {'nome': 'Doutorado Acadêmico em Matemática Aplicada e Ciência de Dados', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/matematica-aplicada-e-ciencia-de-dados', 'sigla': 'DMM'},
        ],
    },
    "HISTÓRIA": {
        "Rio de Janeiro": [
            {'nome': 'Mestrado Profissional em Bens Culturais e Projetos Sociais', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/bens-culturais-e-projetos-sociais', 'sigla': 'MPB'},
            {'nome': 'Doutorado Profissional em Bens Culturais e Projetos Sociais', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/rio-de-janeiro/bens-culturais-e-projetos-sociais', 'sigla': 'DPBCP'},
            {'nome': 'Mestrado Acadêmico em História, Política e Bens Culturais', 'url': 'https://mestrado-doutorado.fgv.br/curso/mestrado-academico/rio-de-janeiro/historia-politica-e-bens-culturais', 'sigla': 'CMH'},
            {'nome': 'Doutorado Acadêmico em História, Política e Bens Culturais', 'url': 'https://mestrado-doutorado.fgv.br/curso/doutorado-academico/rio-de-janeiro/historia-politica-e-bens-culturais', 'sigla': 'CDH'},
        ],
    },
}

# Cursos extras a serem adicionados a cada área (para casos não cobertos na lista principal)
# Formato: {'NOME DA ÁREA': [{'nome': 'Nome do Curso', 'url': 'URL', 'praca': 'Praça'}]}
CURSOS_EXTRAS_POR_AREA = {}


# ============================================================================
# TEMPLATES HTML
# ============================================================================

def gerar_html_template(url_header: str) -> str:
    """Gera o template HTML base com o header específico."""
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>FGV MESTRADO E DOUTORADO</title>
</head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="600" height="auto">
<img src="{url_header}" width="600" height="auto" alt="Além de tudo, FGV" style="display: block; border: 0;"/>
</td>
</tr>
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="50" height="auto"></td>
<td width="500" height="40"></td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="auto">
<p style="font-family: Arial, verdana, sans-serif; font-size: 20px; line-height: 25px; margin: 0; color: #003a79;"><strong>{{{{TITULO_EMAIL}}}}</strong></p>
</td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="20"></td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="auto">
<p style="font-family: Arial, verdana, sans-serif; font-size: 14px; line-height: 21px; margin: 0; color: #5c5b5f;">{{{{CONTEUDO_AREA}}}}</p>
</td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="30"></td>
<td width="50" height="auto"></td>
</tr>
</table>
{{{{SECAO_VIDEO}}}}
{{{{SECAO_BOTOES_PRACAS}}}}
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center" bgcolor="#FFFFFF">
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
<td width="600" height="30"></td>
</tr>
<tr>
<td width="600" height="auto">
<img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/footer.png" width="600" height="auto" alt="Além de tudo, FGV" style="display: block; border: 0;"/>
</td>
</tr>
</table>
<!-- INÍCIO BARRA DICOM 2025 -->
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="600" height="1" bgcolor="#002B4A"></td>
</tr>
</table>
<table width="600" height="53" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
  <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://portal.fgv.br/en" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2025/600/ing/imagens/barra_dicom_600px_ing_01.jpg" width="373" height="53" alt="DICOM" style="display:block; border:0px"></a></td>
  <td bgcolor="#ffffff"><a href="https://www.linkedin.com/company/fgv-brazil/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2025/600/ing/imagens/barra_dicom_600px_ing_02.jpg" width="32" height="53" alt="LinkedIn" style="display:block; border:0px"></a></td>
  <td bgcolor="#ffffff"><a href="https://www.facebook.com/FGVBrazil" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2025/600/ing/imagens/barra_dicom_600px_ing_03.jpg" width="26" height="53" alt="LinkedIn" style="display:block; border:0px"></a></td>
  <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://www.instagram.com/FGV.OFICIAL/" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2025/600/ing/imagens/barra_dicom_600px_ing_04.jpg" width="27" height="53" alt="Facebook" style="display:block; border:0px"></a></td>
  <td width="auto" height="auto" bgcolor="#ffffff"><a href="https://twitter.com/FGVBrazil" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2026/600/pt/imagens/barra_dicom_600px_pt_05.png" width="26" height="53" alt="Instagram" style="display:block; border:0px"></a></td>
  <td bgcolor="#ffffff"><a href="https://www.tiktok.com/@fgv.oficial" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2025/600/ing/imagens/barra_dicom_600px_ing_06.jpg" width="26" height="53" alt="Twitter" style="display:block; border:0px"></a></td>
  <td bgcolor="#ffffff"><a href="https://www.youtube.com/fgvbrazil" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2025/600/ing/imagens/barra_dicom_600px_ing_07.jpg" width="26" height="53" alt="YouTube" style="display:block; border:0px"></a></td>
  <td bgcolor="#ffffff"><a href="https://portal.fgv.br/en" target="_blank"><img src="https://www18.fgv.br/mailing/_BARRA_DICOM/2025/600/ing/imagens/barra_dicom_600px_ing_08.jpg" width="63" height="53" alt="Mais" style="display:block; border:0px"></a></td>
</tr>
</table>
<!-- FIM BARRA DICOM 2025 -->
</body>
</html>"""


def gerar_secao_video(url_video: str, url_thumb: str, titulo_video: str = "") -> str:
    """Gera a seção de vídeo com thumbnail e chamada personalizada."""
    if not url_video or pd.isna(url_video):
        return ""

    # Usar thumb genérica se não houver thumb específica
    thumb_final = url_thumb if url_thumb and pd.notna(url_thumb) and str(url_thumb).strip() else URL_THUMB_GENERICA

    # Gerar chamada para o vídeo
    chamada_video = ""
    if titulo_video and pd.notna(titulo_video) and str(titulo_video).strip():
        titulo_limpo = str(titulo_video).strip()
        chamada_video = f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="50" height="auto"></td>
<td width="500" height="auto" align="center">
<p style="font-family: Arial, verdana, sans-serif; color: #002D4B; font-size: 16px; line-height: 21px; margin: 0; text-align: center;"><strong>{titulo_limpo}</strong></p>
</td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="15"></td>
<td width="50" height="auto"></td>
</tr>
</table>
"""

    return f"""{chamada_video}<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="50" height="auto"></td>
<td width="500" height="auto" align="center">
<a href="{url_video}" target="_blank" style="border: 0;">
<img src="{thumb_final}" width="500" height="auto" alt="Vídeo sobre o programa" style="display: block; border: 0;"/>
</a>
</td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="30"></td>
<td width="50" height="auto"></td>
</tr>
</table>
"""


def corrigir_encoding(texto: str) -> str:
    """Corrige problemas de encoding em textos extraídos de páginas."""
    if not texto:
        return texto

    # Primeiro, tentar decodificar corretamente se estiver com encoding errado
    try:
        # Se o texto foi decodificado como latin-1 mas era utf-8
        texto_corrigido = texto.encode('latin-1').decode('utf-8')
        texto = texto_corrigido
    except (UnicodeDecodeError, UnicodeEncodeError):
        pass

    # Mapeamento de caracteres com encoding incorreto (UTF-8 lido como Latin-1)
    correcoes = {
        # Caracteres UTF-8 interpretados como Latin-1
        'Ã©': 'é',
        'Ã¡': 'á',
        'Ã£': 'ã',
        'Ãª': 'ê',
        'Ã­': 'í',
        'Ã³': 'ó',
        'Ãº': 'ú',
        'Ã§': 'ç',
        'Ã‰': 'É',
        'Ã': 'Á',
        'Ãƒ': 'Ã',
        'Ã"': 'Ó',
        'Ãš': 'Ú',
        'Ã‡': 'Ç',
        'Ã€': 'À',
        'Ãˆ': 'È',
        'ÃŠ': 'Ê',
        'ÃŒ': 'Ì',
        'Ã\x91': 'Ñ',
        'Ã\x92': 'Ò',
        'Ã•': 'Õ',
        'Ã™': 'Ù',
        'Ãœ': 'Ü',
        'Ã¢': 'â',
        'Ã¤': 'ä',
        'Ã¨': 'è',
        'Ã¬': 'ì',
        'Ã±': 'ñ',
        'Ã²': 'ò',
        'Ãµ': 'õ',
        'Ã¶': 'ö',
        'Ã¹': 'ù',
        'Ã¼': 'ü',
        'Â': '',
        'â€"': '-',
        'â€œ': '"',
        'â€': '"',
        'â€™': "'",
        # Caracteres acentuados que aparecem como caracteres especiais
        'Á': 'Ã',  # Á geralmente é Ã mal codificado
        'Ç': 'Ç',  # Manter Ç
        'Ã\x83': 'Ã',
        'Ã\x81': 'Á',
        'Ã\x87': 'Ç',
        'Ã\x89': 'É',
        'Ã\x8D': 'Í',
        'Ã\x93': 'Ó',
        'Ã\x9A': 'Ú',
        # Caracteres especiais quebrados
        '\x87': 'Ç',
        '\x83': 'ã',
        '\x81': 'ü',
        '\x82': 'é',
        '\x85': 'à',
        '\x88': 'ê',
        '\x89': 'ë',
        '\x8a': 'è',
        '\x8b': 'ï',
        '\x8c': 'î',
        '\x8d': 'ì',
        '\x8e': 'Ä',
        '\x8f': 'Å',
        '\x90': 'É',
        '\x93': 'ô',
        '\x94': 'ö',
        '\x95': 'ò',
        '\x96': 'û',
        '\x97': 'ù',
        '\x99': 'Ö',
        '\x9a': 'Ü',
    }

    for errado, correto in correcoes.items():
        texto = texto.replace(errado, correto)

    # Aplicar correções de palavras comuns usando regex
    import re

    # Padrões para palavras com encoding quebrado
    padroes_palavras = [
        (r'ACAD[ÊÉÃÁÂ\x8a\x89\x88]+MICO', 'ACADÊMICO'),
        (r'ACADEMICOEM', 'ACADÊMICO EM'),  # Corrige palavras grudadas
        (r'ACADÊMICOEM', 'ACADÊMICO EM'),
        (r'ADMINISTRA[ÇÃÁ\x87]+[ÃÁÂ\x83]+O', 'ADMINISTRAÇÃO'),
        (r'ADMINISTRAÇÁO', 'ADMINISTRAÇÃO'),
        (r'ADMINISTRAÇ[ÃÁ]O', 'ADMINISTRAÇÃO'),
        (r'REGULA[ÇÃ\x87]+[ÃÁÂ]+O', 'REGULAÇÃO'),
        (r'REGULAÇÁO', 'REGULAÇÃO'),
        (r'NEG[ÓÃÁ\x93]+CIOS', 'NEGÓCIOS'),
        (r'GEST[ÃÁÂ]+O', 'GESTÃO'),
        (r'GESTÁO', 'GESTÃO'),
        (r'POL[ÍÃÁ\x8d]+TICA', 'POLÍTICA'),
        (r'CI[ÊÉÃ\x8a]+NCIA', 'CIÊNCIA'),
        (r'CI[ÊÉÃ\x8a]+NCIAS', 'CIÊNCIAS'),
        (r'COMUNICA[ÇÃ\x87]+[ÃÁÂ]+O', 'COMUNICAÇÃO'),
        (r'COMUNICAÇÁO', 'COMUNICAÇÃO'),
        (r'MATEM[ÁÃÂ]+TICA', 'MATEMÁTICA'),
        (r'RELA[ÇÃ\x87]+[ÕÃÁÂ]+ES', 'RELAÇÕES'),
        (r'P[ÚÃ\x9a]+BLICA', 'PÚBLICA'),
        (r'PÚBLICABRASÍLIA', 'PÚBLICA BRASÍLIA'),  # Corrige palavras grudadas
        (r'ECON[ÔÃÁ\x94]+MICO', 'ECONÔMICO'),
        (r'FINAN[ÇÃ\x87]+AS', 'FINANÇAS'),
        (r'COMPET[ÊÉ]+NCIA', 'COMPETÊNCIA'),
        (r'INTERNACION[ÁÃ]+L', 'INTERNACIONAL'),
        (r'COMPETITIVID[ÁÃ]+DE', 'COMPETITIVIDADE'),
    ]

    for padrao, substituicao in padroes_palavras:
        texto = re.sub(padrao, substituicao, texto, flags=re.IGNORECASE)

    # Remover caracteres de controle restantes
    texto = ''.join(char if ord(char) >= 32 or char in '\n\r\t' else '' for char in texto)

    return texto


def construir_url_com_utm(url_base: str, sigla: str) -> str:
    """
    Constrói a URL do curso com os parâmetros UTM para tracking do Salesforce.
    
    Formato: {url}?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_{sigla}&utm_content=AREA_DE_CONHECIMENTO
    
    Args:
        url_base: URL base do curso
        sigla: Sigla do programa (ex: MPA, MPGC, etc.)
        
    Returns:
        URL completa com parâmetros UTM
    """
    # Construir os parâmetros UTM com utm_content fixo como AREA_DE_CONHECIMENTO
    utm_params = f"utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_{sigla}&utm_content=AREA_DE_CONHECIMENTO"
    
    # Verificar se a URL já tem parâmetros (contém ?)
    if '?' in url_base:
        url_final = f"{url_base}&{utm_params}"
    else:
        url_final = f"{url_base}?{utm_params}"
    
    return url_final


def gerar_secao_praca(nome_praca: str, cursos: List[Dict]) -> str:
    """
    Gera a seção de uma praça (cidade) com seus cursos.
    
    Args:
        nome_praca: Nome da praça/cidade (ex: "São Paulo", "Rio de Janeiro")
        cursos: Lista de dicionários com dados dos cursos (nome, url, sigla)
    """
    if not cursos:
        return ""

    html = f"""<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="50" height="auto"></td>
<td width="500" height="auto">
<p style="font-family: Arial, verdana, sans-serif; font-size: 18px; line-height: 1.2; margin: 0; color: #002d4b;"><strong>{nome_praca}</strong></p>
</td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="15"></td>
<td width="50" height="auto"></td>
</tr>
<tr>
<td width="50" height="auto"></td>
<td width="500" height="1" bgcolor="#002d4b"></td>
<td width="50" height="auto"></td>
</tr>
</table>
<table width="600" height="auto" border="0" cellpadding="0" cellspacing="0" align="center">
<tr>
<td width="50" height="20"></td>
<td width="10" height="auto"></td>
<td width="210" height="auto"></td>
<td width="20" height="auto"></td>
<td width="20" height="auto"></td>
<td width="10" height="auto"></td>
<td width="210" height="auto"></td>
<td width="20" height="auto"></td>
<td width="50" height="auto"></td>
</tr>
"""

    # Processar cursos em pares (2 por linha)
    for i in range(0, len(cursos), 2):
        curso1 = cursos[i]
        curso2 = cursos[i + 1] if i + 1 < len(cursos) else None

        # Determinar altura da linha baseado no tamanho do texto
        altura_linha = 50
        if len(curso1['nome']) > 35 or (curso2 and len(curso2['nome']) > 35):
            altura_linha = 70

        # Construir URL com UTM para curso1
        sigla1 = curso1.get('sigla', '')
        url1_com_utm = construir_url_com_utm(curso1['url'], sigla1)

        html += f"""<tr height="{altura_linha}">
<td></td>
<td bgcolor="#002d4d"></td>
<td bgcolor="#002d4d" colspan="2">
<p style="font-family: Arial, verdana, sans-serif; font-size: 14px; line-height: 1.2; margin: 0; color: #ffffff;"><a href="{url1_com_utm}" target="_blank" style=" text-decoration: none; text-transform: uppercase; color:#ffffff;"><strong>{curso1['nome'].upper()}</strong></a></p>
</td>
<td></td>
"""

        if curso2:
            # Construir URL com UTM para curso2
            sigla2 = curso2.get('sigla', '')
            url2_com_utm = construir_url_com_utm(curso2['url'], sigla2)
            
            html += f"""<td bgcolor="#002d4d" colspan="2">
<p style="font-family: Arial, verdana, sans-serif; font-size: 14px; line-height: 1.2; margin: 0; color: #ffffff;"><a href="{url2_com_utm}" target="_blank" style=" text-decoration: none; text-transform: uppercase; color:#ffffff;"><strong>{curso2['nome'].upper()}</strong></a></p>
</td>
<td></td>
"""
        else:
            html += """<td></td>
<td></td>
<td></td>
<td></td>
"""

        html += "</tr>\n"

        # Espaçamento entre linhas
        html += """<tr>
<td width="50" height="5"></td>
<td width="10" height="auto"></td>
<td width="210" height="auto"></td>
<td width="20" height="auto"></td>
<td width="20" height="auto"></td>
<td width="10" height="auto"></td>
<td width="210" height="auto"></td>
<td width="20" height="auto"></td>
<td width="50" height="auto"></td>
</tr>
"""

    html += "</table>\n"
    return html


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def configurar_cliente_openai() -> Optional[openai.OpenAI]:
    """Configura o cliente OpenAI."""
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[AVISO] Arquivo de chave OpenAI não encontrado: {CAMINHO_CHAVE_OPENAI}")
            print("[INFO] O script continuará sem LLM.")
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
        print("[INFO] O script continuará sem LLM.")
        return None


def normalizar_nome_coluna(nome: str) -> str:
    """Normaliza o nome de uma coluna para comparação."""
    import unicodedata
    # Normalizar unicode e remover acentos
    nome_norm = unicodedata.normalize('NFKD', str(nome))
    nome_norm = nome_norm.encode('ASCII', 'ignore').decode('ASCII')
    return nome_norm.upper().strip()


def buscar_coluna(df: pd.DataFrame, nome_esperado: str) -> Optional[str]:
    """Busca uma coluna pelo nome, ignorando diferenças de encoding."""
    nome_norm = normalizar_nome_coluna(nome_esperado)
    for col in df.columns:
        if normalizar_nome_coluna(col) == nome_norm:
            return col
    # Busca parcial
    for col in df.columns:
        if nome_norm in normalizar_nome_coluna(col) or normalizar_nome_coluna(col) in nome_norm:
            return col
    return None


def ler_excel_areas() -> Tuple[Optional[pd.DataFrame], Optional[pd.DataFrame]]:
    """Lê o arquivo Excel com dados das áreas e programas."""
    try:
        if not os.path.exists(CAMINHO_EXCEL_AREAS):
            print(f"[ERRO] Arquivo Excel não encontrado: {CAMINHO_EXCEL_AREAS}")
            return None, None

        print(f"[INFO] Lendo arquivo Excel: {CAMINHO_EXCEL_AREAS}")

        # Listar abas disponíveis
        xl = pd.ExcelFile(CAMINHO_EXCEL_AREAS, engine='openpyxl')
        print(f"[INFO] Abas disponíveis: {xl.sheet_names}")

        # Ler aba de áreas de conhecimento (pode ter nome com encoding diferente)
        aba_areas = None
        for sheet in xl.sheet_names:
            if 'rea' in sheet.lower() and 'conhecimento' in sheet.lower():
                aba_areas = sheet
                break
            if 'area' in normalizar_nome_coluna(sheet):
                aba_areas = sheet
                break

        if not aba_areas:
            aba_areas = xl.sheet_names[1] if len(xl.sheet_names) > 1 else xl.sheet_names[0]

        df_areas = pd.read_excel(xl, sheet_name=aba_areas)
        print(f"[OK] {len(df_areas)} áreas de conhecimento carregadas da aba '{aba_areas}'")

        # Ler aba de programas
        aba_programas = None
        for sheet in xl.sheet_names:
            if 'programa' in sheet.lower():
                aba_programas = sheet
                break

        df_programas = None
        if aba_programas:
            df_programas = pd.read_excel(xl, sheet_name=aba_programas)
            print(f"[OK] {len(df_programas)} programas carregados da aba '{aba_programas}'")

        return df_areas, df_programas
    except Exception as e:
        print(f"[ERRO] Erro ao ler arquivo Excel: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def buscar_conteudo_url(url: str) -> Optional[str]:
    """
    Busca o conteúdo de texto de uma URL.
    Extrai apenas o texto relevante da página.
    """
    if not url or pd.isna(url) or not str(url).strip().startswith('http'):
        return None

    try:
        print(f"[INFO] Acessando URL: {url}")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7',
        }
        response = requests.get(url, headers=headers, timeout=30, verify=False)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # Remove scripts e styles
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()

        # Extrai texto
        texto = soup.get_text(separator=' ', strip=True)

        # Limpa espaços extras
        texto = ' '.join(texto.split())

        print(f"[OK] Conteúdo extraído ({len(texto)} caracteres)")
        return texto

    except requests.exceptions.Timeout:
        print(f"[AVISO] Timeout ao acessar URL (mais de 30s)")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"[AVISO] Erro de conexão: {e}")
        return None
    except Exception as e:
        print(f"[AVISO] Erro ao acessar URL: {e}")
        return None


def corrigir_bytes_encoding(content: bytes) -> str:
    """
    Corrige problemas de encoding em bytes antes de decodificar.
    Algumas páginas têm caracteres corrompidos que precisam ser substituídos.
    """
    # Mapeamento de bytes corrompidos para caracteres corretos
    # Estes são padrões comuns de encoding duplo ou incorreto
    substituicoes_bytes = [
        # Padrões para ÇÃO (como em ADMINISTRAÇÃO)
        (b'\xc3\x87\xc3\x83O', 'ÇÃO'.encode('utf-8')),  # ÇÃO corrompido
        (b'\xc3\x87\xc3\x83', 'ÇÃ'.encode('utf-8')),   # ÇÃ corrompido
        # Padrões para ÃO
        (b'\xc3\x83O', 'ÃO'.encode('utf-8')),
        # Padrões para Ê (como em ACADÊMICO)
        (b'\xc3\x8a', 'Ê'.encode('utf-8')),
        # Padrões para Ó
        (b'\xc3\x93', 'Ó'.encode('utf-8')),
    ]

    for errado, correto in substituicoes_bytes:
        content = content.replace(errado, correto)

    # Decodifica como UTF-8 com replace para caracteres restantes
    texto = content.decode('utf-8', errors='replace')

    # Substituições de texto após decodificação
    substituicoes_texto = {
        '��O': 'ÇÃO',
        '��': 'ÇÃ',
        '�O': 'ÃO',
        '��MICO': 'ÊMICO',
        'ACADÃ\x8aMICO': 'ACADÊMICO',
        'ADMINISTRAÃ§Ã£O': 'ADMINISTRAÇÃO',
        'ADMINISTRAÇÁO': 'ADMINISTRAÇÃO',
        'REGULAÇÁO': 'REGULAÇÃO',
        'COMUNICAÇÁO': 'COMUNICAÇÃO',
        'GESTÁO': 'GESTÃO',
    }

    for errado, correto in substituicoes_texto.items():
        texto = texto.replace(errado, correto)

    return texto


def extrair_cursos_html(url_fonte_complementar: str) -> Dict[str, List[Dict]]:
    """
    Extrai os cursos e URLs da página HTML de fonte complementar.
    Retorna um dicionário com praças e seus cursos.
    """
    cursos_por_praca = {}

    if not url_fonte_complementar or pd.isna(url_fonte_complementar):
        return cursos_por_praca

    try:
        print(f"[INFO] Extraindo cursos de: {url_fonte_complementar}")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        }
        response = requests.get(url_fonte_complementar, headers=headers, timeout=30, verify=False)
        response.raise_for_status()

        # Corrigir encoding e decodificar
        texto_corrigido = corrigir_bytes_encoding(response.content)
        soup = BeautifulSoup(texto_corrigido, 'html.parser')

        # Buscar todas as seções de praça (procurando por "São Paulo", "Rio de Janeiro", etc.)
        praca_atual = None

        # Encontrar todos os elementos com o nome da praça
        for elem in soup.find_all(['p', 'strong', 'td']):
            texto = elem.get_text(strip=True)

            # Detectar nome de praça
            pracas_conhecidas = ['São Paulo', 'Rio de Janeiro', 'Brasília', 'Curitiba', 'Belo Horizonte', 'Porto Alegre', 'Salvador', 'Recife']
            for praca in pracas_conhecidas:
                if praca.lower() == texto.lower() or praca.upper() == texto.upper():
                    praca_atual = praca
                    if praca_atual not in cursos_por_praca:
                        cursos_por_praca[praca_atual] = []
                    break

        # Buscar todos os links de cursos
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            texto_link = link.get_text(strip=True)

            # Filtrar links de cursos de mestrado/doutorado
            # Excluir textos inválidos como "SAIBA MAIS", "+", etc.
            textos_invalidos = ['saiba mais', 'saibamais', '+', 'ver mais', 'vermais', 'conheça', 'conheca', 'clique aqui']
            texto_lower = texto_link.lower().strip()
            if 'mestrado-doutorado.fgv.br/curso' in href and texto_link and texto_lower not in textos_invalidos and len(texto_link) > 5:
                # Determinar a praça pelo href
                praca_detectada = None
                if 'sao-paulo' in href.lower():
                    praca_detectada = 'São Paulo'
                elif 'rio-de-janeiro' in href.lower():
                    praca_detectada = 'Rio de Janeiro'
                elif 'brasilia' in href.lower():
                    praca_detectada = 'Brasília'

                if praca_detectada:
                    if praca_detectada not in cursos_por_praca:
                        cursos_por_praca[praca_detectada] = []

                    # Evitar duplicatas
                    curso_existente = any(c['url'] == href for c in cursos_por_praca[praca_detectada])
                    if not curso_existente:
                        # Corrigir encoding do nome do curso
                        nome_corrigido = corrigir_encoding(texto_link)
                        cursos_por_praca[praca_detectada].append({
                            'nome': nome_corrigido,
                            'url': href
                        })

        # Contar total de cursos
        total_cursos = sum(len(cursos) for cursos in cursos_por_praca.values())
        print(f"[OK] {total_cursos} cursos extraídos de {len(cursos_por_praca)} praças")

        return cursos_por_praca

    except Exception as e:
        print(f"[AVISO] Erro ao extrair cursos: {e}")
        return cursos_por_praca


def gerar_conteudo_ia(client, area_conhecimento: str, texto_url1: str, texto_url2: str) -> Tuple[str, str]:
    """
    Gera o conteúdo do email usando a IA com base nos textos das URLs.

    Args:
        client: Cliente OpenAI
        area_conhecimento: Nome da área de conhecimento
        texto_url1: Texto extraído da URL PARA CONSULTA
        texto_url2: Texto extraído da FONTE COMPLEMENTAR

    Returns:
        Tupla (título, conteúdo)
    """
    # Combinar textos das duas fontes
    texto_combinado = ""
    if texto_url1:
        texto_combinado += f"FONTE 1 (Site principal):\n{texto_url1[:5000]}\n\n"
    if texto_url2:
        texto_combinado += f"FONTE 2 (Fonte complementar):\n{texto_url2[:5000]}\n\n"

    if not texto_combinado:
        texto_combinado = f"Área de conhecimento: {area_conhecimento}"

    SYSTEM_PROMPT = f"""
## PERSONA ##
Você é um especialista em comunicação acadêmica e marketing educacional da FGV, focado em criar conteúdos inspiradores sobre áreas de conhecimento.

## CONTEXTUALIZAÇÃO ##
Você receberá informações sobre uma área de conhecimento da FGV (Mestrados e Doutorados).
Seu objetivo é criar um título e um conteúdo curto (2-3 parágrafos) para um email marketing.

## ÁREA DE CONHECIMENTO ##
{area_conhecimento}

## TOM DO EMAIL ##
- INSTITUCIONAL e PROFISSIONAL
- Destaca a RELEVÂNCIA da área no mercado e na academia
- Menciona OPORTUNIDADES de carreira (consultoria, direção, gerência, academia)
- Tom ASPIRACIONAL mas não comercial
- NÃO usar urgência ou pressão
- NÃO mencionar preços ou descontos

## TAREFA ##
Criar:
1. Um TÍTULO chamativo (máximo 15 palavras) no formato:
   "[Área de conhecimento]: na FGV, você desenvolve todo o seu potencial."
   ou
   "[Mensagem inspiradora sobre a área]"

2. Um CONTEÚDO dividido em EXATAMENTE 3 PARÁGRAFOS CURTOS:
   
   PARÁGRAFO 1 (2-3 linhas): Apresente o OBJETIVO dos cursos na área e o QUE o aluno irá aprender/desenvolver.
   
   PARÁGRAFO 2 (2-3 linhas): Mencione as OPORTUNIDADES de atuação (consultoria, direção, gerência, academia, pesquisa).
   
   PARÁGRAFO 3 (2-3 linhas): Destaque o PÚBLICO-ALVO (gestores, executivos, profissionais) e o DIFERENCIAL FGV.

   IMPORTANTE:
   - Separe cada parágrafo com a tag HTML: <br><br>
   - Cada parágrafo deve ter no MÁXIMO 3 linhas
   - Isso é OBRIGATÓRIO para que o texto fique visualmente agradável

## FORMATO DE RESPOSTA ##
Responda EXATAMENTE neste formato:
TITULO: [seu título aqui]
CONTEUDO: [parágrafo 1]<br><br>[parágrafo 2]<br><br>[parágrafo 3]

## EXEMPLO ##
TITULO: Administração, negócios e gestão empresarial: na FGV, você desenvolve todo o seu potencial.
CONTEUDO: Os cursos de mestrado e doutorado nessas áreas têm por objetivo formar lideranças preparadas para os desafios do mercado atual, desenvolvendo competências analíticas e estratégicas de alto nível.<br><br>As oportunidades de atuação incluem consultoria, direção executiva, gerência de alto nível e carreira acadêmica, permitindo que você aplique o conhecimento adquirido em diferentes contextos profissionais.<br><br>Destinam-se a gestores e executivos com potencial de crescimento na carreira que buscam na FGV a excelência acadêmica reconhecida nacional e internacionalmente.
"""

    user_message = f"""
Analise os textos abaixo sobre a área de conhecimento "{area_conhecimento}" e crie um título e conteúdo para o email:

{texto_combinado}
"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            temperature=0.4,
            max_tokens=2000
        )

        response_text = resp.choices[0].message.content.strip()
        print(f"[DEBUG] Resposta do GPT recebida ({len(response_text)} caracteres)")

        # Extrair título e conteúdo
        titulo = ""
        conteudo = ""

        if "TITULO:" in response_text and "CONTEUDO:" in response_text:
            partes = response_text.split("CONTEUDO:")
            titulo = partes[0].replace("TITULO:", "").strip()
            conteudo = partes[1].strip()
        else:
            # Fallback: usar área como título
            titulo = f"{area_conhecimento}: na FGV, você desenvolve todo o seu potencial."
            conteudo = response_text

        return titulo, conteudo

    except Exception as e:
        print(f"[ERRO] Erro ao gerar conteúdo com GPT: {e}")
        # Retornar conteúdo padrão
        return (
            f"{area_conhecimento}: na FGV, você desenvolve todo o seu potencial.",
            f"Os cursos de mestrado e doutorado em {area_conhecimento} têm por objetivo formar lideranças nos diversos setores, criando oportunidades de atuação entre elas: consultoria, direção ou gerência de alto nível e até mesmo atividade acadêmica. Destinam-se a gestores e executivos com potencial de crescimento na carreira."
        )


def obter_valor_coluna(row: pd.Series, nome_coluna: str) -> str:
    """Obtém o valor de uma coluna, tentando diferentes variações do nome."""
    # Tentar nome direto
    if nome_coluna in row.index:
        return str(row[nome_coluna]) if pd.notna(row[nome_coluna]) else ''

    # Normalizar e buscar
    nome_norm = normalizar_nome_coluna(nome_coluna)
    for col in row.index:
        if normalizar_nome_coluna(col) == nome_norm:
            return str(row[col]) if pd.notna(row[col]) else ''

    # Busca parcial
    for col in row.index:
        col_norm = normalizar_nome_coluna(col)
        if nome_norm in col_norm or col_norm in nome_norm:
            return str(row[col]) if pd.notna(row[col]) else ''

    return ''


def processar_area(client, row: pd.Series, df_programas: pd.DataFrame) -> Optional[str]:
    """Processa uma área de conhecimento e gera o email HTML."""

    # Extrair dados da área usando função que lida com encoding
    area_conhecimento = obter_valor_coluna(row, 'ÁREA DE CONHECIMENTO').strip()
    url_consulta = obter_valor_coluna(row, 'URL PARA CONSULTA').strip()
    url_fonte_complementar = obter_valor_coluna(row, 'FONTE COMPLEMENTAR').strip()
    url_video = obter_valor_coluna(row, 'URL VÍDEO')
    url_thumb = obter_valor_coluna(row, 'URL THUMB')
    url_header = obter_valor_coluna(row, 'HEADER PARA AJUSTAR')
    titulo_video = obter_valor_coluna(row, 'TÍTULO VÍDEO')

    print(f"[INFO] Área: {area_conhecimento}")
    print(f"[INFO] URL Consulta: {url_consulta}")
    print(f"[INFO] URL Fonte Complementar: {url_fonte_complementar}")

    # Verificar se tem header válido
    if not url_header or pd.isna(url_header) or not str(url_header).strip():
        # Usar header genérico
        url_header = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"
        print(f"[AVISO] Header não encontrado, usando genérico")
    else:
        url_header = str(url_header).strip()
        print(f"[OK] Header original: {url_header}")

    # Processar header para formato retangular (600x330) com efeito espelho
    print("[INFO] Processando header para formato de email...")
    caminho_header_processado = processar_header_imagem(url_header, area_conhecimento)
    print(f"[OK] Header processado: {caminho_header_processado}")
    
    # Converter header para Base64 para embutir no HTML
    print("[INFO] Convertendo header para Base64...")
    url_header_base64 = converter_para_base64_data_uri(caminho_header_processado)

    # Buscar conteúdo das URLs
    print("[INFO] Buscando conteúdo da URL de consulta...")
    texto_url1 = buscar_conteudo_url(url_consulta) if url_consulta else None

    print("[INFO] Buscando conteúdo da fonte complementar...")
    texto_url2 = buscar_conteudo_url(url_fonte_complementar) if url_fonte_complementar else None

    # Verificar se existe curso configurado para esta área no CURSOS_POR_AREA
    area_upper = area_conhecimento.upper().strip()
    cursos_por_praca = {}
    
    # Primeiro, verificar se a área está na estrutura fixa CURSOS_POR_AREA
    area_encontrada = None
    for area_config in CURSOS_POR_AREA.keys():
        if area_config.upper() in area_upper or area_upper in area_config.upper():
            area_encontrada = area_config
            break
    
    if area_encontrada:
        # Usar cursos da estrutura fixa (prioridade)
        print(f"[INFO] Usando cursos da estrutura fixa para: {area_encontrada}")
        cursos_por_praca = CURSOS_POR_AREA[area_encontrada].copy()
        total_cursos = sum(len(cursos) for cursos in cursos_por_praca.values())
        print(f"[OK] {total_cursos} cursos carregados da estrutura fixa")
    else:
        # Fallback: Extrair cursos da fonte complementar (para áreas não configuradas)
        print("[INFO] Área não encontrada na estrutura fixa, extraindo da fonte complementar...")
        cursos_por_praca = extrair_cursos_html(url_fonte_complementar)
        
        # Filtrar cursos inválidos (como "SAIBA MAIS", "+", etc.)
        for praca in list(cursos_por_praca.keys()):
            cursos_filtrados = []
            for curso in cursos_por_praca[praca]:
                nome_upper = curso['nome'].upper().strip()
                # Filtrar nomes inválidos
                if nome_upper not in ['SAIBA MAIS', '+', 'SAIBAMAIS', 'VER MAIS', 'VERMAIS', 'CONHEÇA', 'CONHECA']:
                    if len(nome_upper) > 5:  # Nome muito curto provavelmente é inválido
                        cursos_filtrados.append(curso)
            cursos_por_praca[praca] = cursos_filtrados
            
        # Adicionar cursos extras configurados para esta área
        for area_config, cursos_extras in CURSOS_EXTRAS_POR_AREA.items():
            if area_config.upper() in area_upper or area_upper in area_config.upper():
                print(f"[INFO] Adicionando {len(cursos_extras)} curso(s) extra(s) da configuração...")
                for curso_extra in cursos_extras:
                    praca = curso_extra.get('praca', 'Brasília')
                    if praca not in cursos_por_praca:
                        cursos_por_praca[praca] = []
                    # Verificar se já existe para evitar duplicatas
                    if not any(c['url'] == curso_extra['url'] for c in cursos_por_praca[praca]):
                        cursos_por_praca[praca].append({
                            'nome': curso_extra['nome'],
                            'url': curso_extra['url']
                        })
                        print(f"[OK] Curso adicionado: {curso_extra['nome']} ({praca})")

    # Se não encontrou cursos, informar
    if not cursos_por_praca:
        print("[AVISO] Nenhum curso encontrado para esta área!")

    # Gerar conteúdo pela IA
    print("[INFO] Gerando conteúdo pela IA...")
    titulo, conteudo = gerar_conteudo_ia(client, area_conhecimento, texto_url1, texto_url2)

    # Gerar template HTML com header em Base64 (embutido no HTML)
    html_template = gerar_html_template(url_header_base64)

    # Gerar seção de vídeo
    secao_video = gerar_secao_video(url_video, url_thumb, titulo_video)

    # Gerar seções de botões por praça
    secao_botoes = ""
    for praca, cursos in cursos_por_praca.items():
        if cursos:
            secao_botoes += gerar_secao_praca(praca, cursos)

    # Substituir variáveis no template
    html_final = html_template.replace('{{TITULO_EMAIL}}', titulo)
    html_final = html_final.replace('{{CONTEUDO_AREA}}', conteudo)
    html_final = html_final.replace('{{SECAO_VIDEO}}', secao_video)
    html_final = html_final.replace('{{SECAO_BOTOES_PRACAS}}', secao_botoes)

    return html_final


def main():
    """Função principal do script."""
    print("=" * 80)
    print("AGENTE EMAIL HTML - ÁREAS DE CONHECIMENTO")
    print("=" * 80)
    print()

    client = configurar_cliente_openai()
    if not client:
        print("[ERRO] Não foi possível configurar o cliente OpenAI. Abortando.")
        return

    df_areas, df_programas = ler_excel_areas()
    if df_areas is None or df_areas.empty:
        print("[ERRO] Não foi possível carregar os dados das áreas. Abortando.")
        return

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print(f"[OK] Pasta de saída criada/verificada: {PASTA_SAIDA}")
    print()

    total_areas = len(df_areas)
    areas_processadas = 0
    areas_com_erro = 0

    for idx, row in df_areas.iterrows():
        # Pegar nome da área usando função que lida com encoding
        area_conhecimento = obter_valor_coluna(row, 'ÁREA DE CONHECIMENTO')

        # Validar se área é válida
        if not area_conhecimento or area_conhecimento.lower() == 'nan':
            print(f"[AVISO] Linha {idx + 1}: Área de conhecimento vazia ou inválida. Pulando...")
            continue

        area_conhecimento = area_conhecimento.strip()

        # Verificar se área deve ser excluída
        area_upper = area_conhecimento.upper()
        if any(area_excluir.upper() in area_upper or area_upper in area_excluir.upper() 
               for area_excluir in AREAS_EXCLUIR):
            print(f"[INFO] Área '{area_conhecimento}' está na lista de exclusão. Pulando...")
            continue

        # Formatar nome do arquivo
        nome_arquivo_seguro = area_conhecimento.replace('/', '-').replace('\\', '-').replace(':', '-').replace('*', '').replace('?', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '').replace(' ', '_')
        nome_arquivo = f"{PASTA_SAIDA}/AREA_{nome_arquivo_seguro}.html"

        print("=" * 80)
        print(f"[{idx + 1}/{total_areas}] Processando área: {area_conhecimento}")
        print("=" * 80)

        email_html_final = processar_area(client, row, df_programas)

        if email_html_final:
            # Processar HTML: gerar assunto, injetar meta e anexar rodapé
            email_html_final, _assunto = processar_html_completo(email_html_final, client, tema=area_conhecimento)
            print(f"[OK] Assunto gerado: {_assunto}")

            try:
                with open(nome_arquivo, 'w', encoding='utf-8') as f:
                    f.write(email_html_final)
                print(f"[OK] Email salvo com sucesso: {nome_arquivo}")
                areas_processadas += 1
            except Exception as e:
                print(f"[ERRO] Erro ao salvar arquivo: {e}")
                areas_com_erro += 1
        else:
            print(f"[ERRO] Não foi possível gerar email para a área {area_conhecimento}")
            areas_com_erro += 1

        print()

    print("=" * 80)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 80)
    print(f"Total de áreas: {total_areas}")
    print(f"Áreas processadas com sucesso: {areas_processadas}")
    print(f"Áreas com erro: {areas_com_erro}")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")
    print()

    if areas_processadas > 0:
        print("[INFO] Arquivos HTML gerados:")
        for arquivo in sorted(os.listdir(PASTA_SAIDA)):
            if arquivo.endswith('.html'):
                print(f"  - {arquivo}")


if __name__ == "__main__":
    main()
