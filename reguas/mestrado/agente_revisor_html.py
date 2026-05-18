#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Revisor de HTMLs - FGV
=============================

Revisa todos os HTMLs gerados, verificando:
- Estrutura (header, footer, botão, barra DICOM)
- Ortografia (português brasileiro)
- Estilos (cores, fontes, tamanhos)
- Conteúdo (variáveis SF, links, texto)

Modos de execução:
- --all: Revisa todas as pastas HTML_*
- --pasta NOME: Revisa uma pasta específica
- --arquivo CAMINHO: Revisa um arquivo específico

# Revisar tudo
python agente_revisor_html.py --all

# Revisar pasta específica
python agente_revisor_html.py --pasta HTML_VIDEOS

# Revisar arquivo único
python agente_revisor_html.py --arquivo "caminho/arquivo.html"

# Com notificação por email
python agente_revisor_html.py --all --notificar

Autor: Agente de IA - Revisor de Qualidade
Data: 2026
"""

import os
import re
import sys
import json
import argparse
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field, asdict
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import docx
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

# Carregar variáveis de ambiente
load_dotenv()

# ============================================================================
# CONSTANTES DE PADRÃO FGV
# ============================================================================

# Elementos obrigatórios
HEADER_URL = "https://www18.fgv.br/mailing/_EXT/2026/Header/institucional.png"
HEADER_WIDTH = 600
TABLE_WIDTH = 600
MARGEM_LATERAL = 50
CONTEUDO_WIDTH = 500

# Cores padrão (em diferentes formatos para comparação)
CORES_PADRAO = {
    "titulo": ["#002D4B", "#002d4b"],
    "texto": ["#5b5b5f", "#5B5B5F"],
    "botao": ["#002D4D", "#002d4d"],
    "rodape": ["#003a78", "#003A78"],
    "rodape_bg": ["#dbe1e4", "#DBE1E4"],
}

# Fontes padrão
FONTES_PADRAO = ["Arial", "Verdana", "sans-serif"]
TAMANHO_TITULO = 18
TAMANHO_TEXTO = 14
TAMANHO_RODAPE = 16

# Elementos estruturais obrigatórios
FOOTER_IMG = "footer.png"
DICOM_BAR_PATTERN = "barra_dicom"
BOTAO_TEXTO = "INSCREVA-SE"
WHATSAPP_TULIO = "tulio.png"

# Variáveis Salesforce válidas
VARIAVEIS_SF = [
    "%%Nome%%", "%%Primeiro_Nome%%", "%%Programa%%", 
    "%%Curso%%", "%%Escola%%", "%%URLInscricao%%",
    "%%SIGLA%%", "#NOME",
    "%%Member_Busname%%", "%%Member_Addr%%", "%%Member_City%%",
    "%%Member_State%%", "%%Member_PostalCode%%", "%%Member_Country%%"
]

# Siglas FGV e termos para ignorar na verificação ortográfica
TERMOS_IGNORAR = [
    "FGV", "EBAPE", "EAESP", "EPGE", "CPDOC", "EESP", "DIREITO",
    "MPGC", "MBA", "MPA", "DPE", "MADR", "CDAPG", "MPS", "MPRI",
    "DICOM", "Salesforce", "WhatsApp", "LinkedIn", "Instagram",
    "Facebook", "TikTok", "YouTube", "Twitter", "utm", "UTM"
]

# Nota mínima para aprovação
NOTA_MINIMA = 90

# Pastas de HTML
PASTAS_HTML_PREFIX = "HTML_"

# ============================================================================
# ESTRUTURAS DE DADOS
# ============================================================================

@dataclass
class ErroRevisao:
    """Representa um erro encontrado na revisão."""
    categoria: str
    tipo: str
    descricao: str
    sugestao: str
    linha: Optional[int] = None
    penalidade: int = 10  # Pontos a serem descontados

@dataclass
class ResultadoRevisao:
    """Resultado completo da revisão de um arquivo."""
    arquivo: str
    data_revisao: str
    nota_estrutura: int = 100
    nota_ortografia: int = 100
    nota_estilos: int = 100
    nota_conteudo: int = 100
    nota_final: float = 100.0
    aprovado: bool = True
    erros: List[Dict] = field(default_factory=list)
    
    def calcular_nota_final(self):
        """Calcula a nota final como média das 4 categorias."""
        self.nota_final = (
            self.nota_estrutura + 
            self.nota_ortografia + 
            self.nota_estilos + 
            self.nota_conteudo
        ) / 4
        self.aprovado = self.nota_final >= NOTA_MINIMA
        return self.nota_final

    def adicionar_erro(self, erro: ErroRevisao):
        """Adiciona um erro e atualiza a nota da categoria."""
        self.erros.append(asdict(erro))
        
        # Atualizar nota da categoria
        if erro.categoria == "estrutura":
            self.nota_estrutura = max(0, self.nota_estrutura - erro.penalidade)
        elif erro.categoria == "ortografia":
            self.nota_ortografia = max(0, self.nota_ortografia - erro.penalidade)
        elif erro.categoria == "estilos":
            self.nota_estilos = max(0, self.nota_estilos - erro.penalidade)
        elif erro.categoria == "conteudo":
            self.nota_conteudo = max(0, self.nota_conteudo - erro.penalidade)


# ============================================================================
# VERIFICADOR DE ESTRUTURA
# ============================================================================

class VerificadorEstrutura:
    """Verifica elementos estruturais obrigatórios do HTML."""
    
    def __init__(self, soup: BeautifulSoup, html_content: str):
        self.soup = soup
        self.html = html_content
    
    def verificar(self, resultado: ResultadoRevisao) -> None:
        """Executa todas as verificações estruturais."""
        self._verificar_header(resultado)
        self._verificar_footer(resultado)
        self._verificar_barra_dicom(resultado)
        self._verificar_botao_inscricao(resultado)
        self._verificar_secao_contato(resultado)
        self._verificar_largura_tabelas(resultado)
    
    def _verificar_header(self, resultado: ResultadoRevisao):
        """Verifica presença e configuração do header."""
        header_imgs = self.soup.find_all('img', src=lambda x: x and 'header' in x.lower())
        
        if not header_imgs:
            resultado.adicionar_erro(ErroRevisao(
                categoria="estrutura",
                tipo="header_ausente",
                descricao="Header institucional não encontrado",
                sugestao=f"Adicionar imagem do header: {HEADER_URL}",
                penalidade=25
            ))
            return
        
        header_img = header_imgs[0]
        
        # Verificar URL do header
        if HEADER_URL not in header_img.get('src', ''):
            # Permitir outros headers, mas com aviso
            if '2026' not in header_img.get('src', ''):
                resultado.adicionar_erro(ErroRevisao(
                    categoria="estrutura",
                    tipo="header_desatualizado",
                    descricao="Header pode estar desatualizado (não é versão 2026)",
                    sugestao=f"Considerar atualizar para: {HEADER_URL}",
                    penalidade=5
                ))
        
        # Verificar largura do header
        width = header_img.get('width', '')
        if width and str(width) != str(HEADER_WIDTH):
            resultado.adicionar_erro(ErroRevisao(
                categoria="estrutura",
                tipo="header_largura",
                descricao=f"Largura do header incorreta: {width}px (esperado: {HEADER_WIDTH}px)",
                sugestao=f"Alterar width para {HEADER_WIDTH}",
                penalidade=10
            ))
    
    def _verificar_footer(self, resultado: ResultadoRevisao):
        """Verifica presença do footer."""
        footer_imgs = self.soup.find_all('img', src=lambda x: x and FOOTER_IMG in x.lower())
        
        if not footer_imgs:
            resultado.adicionar_erro(ErroRevisao(
                categoria="estrutura",
                tipo="footer_ausente",
                descricao="Imagem do footer não encontrada",
                sugestao="Adicionar imagem footer.png antes da barra DICOM",
                penalidade=15
            ))
    
    def _verificar_barra_dicom(self, resultado: ResultadoRevisao):
        """Verifica presença da barra DICOM com redes sociais."""
        if DICOM_BAR_PATTERN not in self.html.lower():
            resultado.adicionar_erro(ErroRevisao(
                categoria="estrutura",
                tipo="dicom_ausente",
                descricao="Barra DICOM (redes sociais) não encontrada",
                sugestao="Adicionar tabela com barra DICOM ao final do email",
                penalidade=20
            ))
            return
        
        # Verificar ícones de redes sociais
        redes = ['linkedin', 'facebook', 'instagram', 'youtube']
        for rede in redes:
            if rede not in self.html.lower():
                resultado.adicionar_erro(ErroRevisao(
                    categoria="estrutura",
                    tipo=f"rede_{rede}_ausente",
                    descricao=f"Link para {rede.capitalize()} não encontrado na barra DICOM",
                    sugestao=f"Adicionar ícone e link do {rede.capitalize()}",
                    penalidade=5
                ))
    
    def _verificar_botao_inscricao(self, resultado: ResultadoRevisao):
        """Verifica presença do botão de inscrição."""
        botao_encontrado = False
        
        # Procurar por links com texto INSCREVA-SE
        links = self.soup.find_all('a')
        for link in links:
            texto = link.get_text(strip=True).upper()
            if BOTAO_TEXTO in texto or "INSCREVER" in texto:
                botao_encontrado = True
                
                # Verificar se tem URL de inscrição
                href = link.get('href', '')
                if not href or href == '#':
                    resultado.adicionar_erro(ErroRevisao(
                        categoria="estrutura",
                        tipo="botao_sem_link",
                        descricao="Botão INSCREVA-SE sem URL válida",
                        sugestao="Adicionar href com %%URLInscricao%% ou URL real",
                        penalidade=15
                    ))
                break
        
        if not botao_encontrado:
            resultado.adicionar_erro(ErroRevisao(
                categoria="estrutura",
                tipo="botao_ausente",
                descricao="Botão INSCREVA-SE não encontrado",
                sugestao="Adicionar botão de call-to-action com texto INSCREVA-SE",
                penalidade=20
            ))
    
    def _verificar_secao_contato(self, resultado: ResultadoRevisao):
        """Verifica seção de contato (email, telefone, WhatsApp)."""
        # Email de contato
        if 'faleconosco@fgv.br' not in self.html.lower():
            resultado.adicionar_erro(ErroRevisao(
                categoria="estrutura",
                tipo="email_contato_ausente",
                descricao="Email de contato faleconosco@fgv.br não encontrado",
                sugestao="Adicionar email de contato na seção de rodapé",
                penalidade=10
            ))
        
        # Telefone 0800
        if '0800' not in self.html:
            resultado.adicionar_erro(ErroRevisao(
                categoria="estrutura",
                tipo="telefone_ausente",
                descricao="Número 0800 não encontrado",
                sugestao="Adicionar telefone 0800-334-4444 na seção de contato",
                penalidade=10
            ))
        
        # WhatsApp (Túlio)
        if WHATSAPP_TULIO not in self.html.lower():
            resultado.adicionar_erro(ErroRevisao(
                categoria="estrutura",
                tipo="whatsapp_ausente",
                descricao="Imagem/link do WhatsApp (Túlio) não encontrado",
                sugestao="Adicionar imagem tulio.png com link do WhatsApp",
                penalidade=5
            ))
    
    def _verificar_largura_tabelas(self, resultado: ResultadoRevisao):
        """Verifica largura padrão das tabelas principais."""
        tabelas = self.soup.find_all('table')
        
        for tabela in tabelas:
            width = tabela.get('width', '')
            if width and str(width) not in ['600', '500', '200', '150', '50', '30', '320', '42', '26', '27', '363']:
                resultado.adicionar_erro(ErroRevisao(
                    categoria="estrutura",
                    tipo="largura_tabela_nao_padrao",
                    descricao=f"Tabela com largura não padrão: {width}px",
                    sugestao="Usar larguras padrão: 600px (principal), 500px (conteúdo), 50px (margens)",
                    penalidade=5
                ))
                break  # Reportar apenas uma vez


# ============================================================================
# VERIFICADOR DE ORTOGRAFIA
# ============================================================================

class VerificadorOrtografia:
    """Verifica ortografia e gramática do texto em português."""
    
    def __init__(self, soup: BeautifulSoup):
        self.soup = soup
        self.language_tool = None
        self._inicializar_language_tool()
    
    def _inicializar_language_tool(self):
        """Tenta inicializar o Language Tool para PT-BR."""
        try:
            import language_tool_python
            self.language_tool = language_tool_python.LanguageTool('pt-BR')
            print("[OK] Language Tool inicializado para PT-BR")
        except ImportError:
            print("[AVISO] language_tool_python não instalado. Verificação ortográfica limitada.")
        except Exception as e:
            print(f"[AVISO] Erro ao inicializar Language Tool: {e}")
    
    def _extrair_texto_visivel(self) -> str:
        """Extrai apenas o texto visível do HTML, removendo tags e códigos."""
        # Remover scripts e styles
        for tag in self.soup(['script', 'style']):
            tag.decompose()
        
        texto = self.soup.get_text(separator=' ')
        
        # Remover variáveis Salesforce
        for var in VARIAVEIS_SF:
            texto = texto.replace(var, '')
        
        # Remover URLs
        texto = re.sub(r'https?://\S+', '', texto)
        
        # Remover emails
        texto = re.sub(r'\S+@\S+\.\S+', '', texto)
        
        # Remover números de telefone
        texto = re.sub(r'[\d\-\(\)]+', '', texto)
        
        # Remover siglas e termos técnicos
        for termo in TERMOS_IGNORAR:
            texto = re.sub(r'\b' + termo + r'\b', '', texto, flags=re.IGNORECASE)
        
        # Limpar espaços extras
        texto = re.sub(r'\s+', ' ', texto).strip()
        
        return texto
    
    def verificar(self, resultado: ResultadoRevisao) -> None:
        """Executa verificação ortográfica."""
        texto = self._extrair_texto_visivel()
        
        if not texto:
            return
        
        if self.language_tool:
            self._verificar_com_language_tool(texto, resultado)
        else:
            self._verificar_basico(texto, resultado)
    
    def _verificar_com_language_tool(self, texto: str, resultado: ResultadoRevisao):
        """Verificação completa usando Language Tool."""
        try:
            matches = self.language_tool.check(texto)
            
            # Filtrar matches relevantes
            erros_relevantes = 0
            for match in matches[:10]:  # Limitar a 10 erros
                # Ignorar certas categorias de erros
                if match.ruleId in ['UPPERCASE_SENTENCE_START', 'WHITESPACE_RULE']:
                    continue
                
                erros_relevantes += 1
                resultado.adicionar_erro(ErroRevisao(
                    categoria="ortografia",
                    tipo="erro_ortografico",
                    descricao=f"'{match.context}' - {match.message}",
                    sugestao=f"Sugestões: {', '.join(match.replacements[:3]) if match.replacements else 'Revisar manualmente'}",
                    penalidade=5
                ))
            
            if erros_relevantes > 10:
                resultado.adicionar_erro(ErroRevisao(
                    categoria="ortografia",
                    tipo="muitos_erros",
                    descricao=f"Mais de 10 erros ortográficos encontrados ({len(matches)} no total)",
                    sugestao="Revisar todo o texto do email cuidadosamente",
                    penalidade=20
                ))
        
        except Exception as e:
            print(f"[AVISO] Erro na verificação ortográfica: {e}")
    
    def _verificar_basico(self, texto: str, resultado: ResultadoRevisao):
        """Verificação básica sem Language Tool."""
        # Verificar caracteres estranhos
        if re.search(r'[^\w\s\.,;:!?\-\(\)áéíóúâêîôûãõàèìòùäëïöüçÁÉÍÓÚÂÊÎÔÛÃÕÀÈÌÒÙÄËÏÖÜÇ""''\'\"–—]', texto):
            resultado.adicionar_erro(ErroRevisao(
                categoria="ortografia",
                tipo="caracteres_estranhos",
                descricao="Texto contém caracteres não usuais",
                sugestao="Revisar o texto para remover caracteres especiais indevidos",
                penalidade=10
            ))
        
        # Verificar texto muito curto
        palavras = texto.split()
        if len(palavras) < 20:
            resultado.adicionar_erro(ErroRevisao(
                categoria="ortografia",
                tipo="texto_curto",
                descricao=f"Texto muito curto ({len(palavras)} palavras)",
                sugestao="O email deve ter conteúdo substancial para o destinatário",
                penalidade=10
            ))


# ============================================================================
# VERIFICADOR DE ESTILOS
# ============================================================================

class VerificadorEstilos:
    """Verifica cores, fontes e espaçamentos."""
    
    def __init__(self, soup: BeautifulSoup, html_content: str):
        self.soup = soup
        self.html = html_content
    
    def verificar(self, resultado: ResultadoRevisao) -> None:
        """Executa todas as verificações de estilo."""
        self._verificar_cores(resultado)
        self._verificar_fontes(resultado)
        self._verificar_tamanhos_fonte(resultado)
        self._verificar_espaçamentos(resultado)
    
    def _verificar_cores(self, resultado: ResultadoRevisao):
        """Verifica se as cores estão dentro do padrão FGV."""
        # Extrair todas as cores do HTML
        cores_encontradas = set()
        
        # Cores em style inline
        style_pattern = r'color:\s*([#\w]+)'
        bgcolor_pattern = r'bgcolor=["\']?([#\w]+)'
        
        cores_encontradas.update(re.findall(style_pattern, self.html, re.IGNORECASE))
        cores_encontradas.update(re.findall(bgcolor_pattern, self.html, re.IGNORECASE))
        
        # Cores permitidas
        cores_permitidas = set()
        for cores in CORES_PADRAO.values():
            cores_permitidas.update([c.lower() for c in cores])
        cores_permitidas.update(['#ffffff', '#fff', 'white', '#FFFFFF'])
        
        for cor in cores_encontradas:
            cor_lower = cor.lower()
            if cor_lower not in cores_permitidas and not cor_lower.startswith('rgb'):
                resultado.adicionar_erro(ErroRevisao(
                    categoria="estilos",
                    tipo="cor_nao_padrao",
                    descricao=f"Cor não padrão FGV encontrada: {cor}",
                    sugestao=f"Usar cores padrão: {', '.join(list(cores_permitidas)[:5])}...",
                    penalidade=5
                ))
                break  # Reportar apenas uma vez
    
    def _verificar_fontes(self, resultado: ResultadoRevisao):
        """Verifica se as fontes estão corretas."""
        # Procurar font-family no HTML
        font_pattern = r'font-family:\s*([^;"\'>]+)'
        fontes_encontradas = re.findall(font_pattern, self.html, re.IGNORECASE)
        
        for fonte in fontes_encontradas:
            fonte_limpa = fonte.strip().lower()
            # Verificar se contém alguma fonte padrão
            tem_fonte_padrao = any(f.lower() in fonte_limpa for f in FONTES_PADRAO)
            
            if not tem_fonte_padrao:
                resultado.adicionar_erro(ErroRevisao(
                    categoria="estilos",
                    tipo="fonte_nao_padrao",
                    descricao=f"Fonte não padrão: {fonte}",
                    sugestao=f"Usar: font-family: {', '.join(FONTES_PADRAO)}",
                    penalidade=10
                ))
                break
    
    def _verificar_tamanhos_fonte(self, resultado: ResultadoRevisao):
        """Verifica tamanhos de fonte."""
        # Procurar font-size no HTML
        size_pattern = r'font-size:\s*(\d+)'
        tamanhos = [int(t) for t in re.findall(size_pattern, self.html)]
        
        if tamanhos:
            # Tamanhos esperados: 12, 14, 16, 18
            tamanhos_validos = {12, 14, 16, 18, 21}
            
            for tamanho in set(tamanhos):
                if tamanho not in tamanhos_validos:
                    resultado.adicionar_erro(ErroRevisao(
                        categoria="estilos",
                        tipo="tamanho_fonte_nao_padrao",
                        descricao=f"Tamanho de fonte não padrão: {tamanho}px",
                        sugestao=f"Tamanhos válidos: {sorted(tamanhos_validos)}",
                        penalidade=5
                    ))
                    break
    
    def _verificar_espaçamentos(self, resultado: ResultadoRevisao):
        """Verifica espaçamentos (line-height, margin, padding)."""
        # Verificar line-height
        if 'line-height:' in self.html:
            lh_pattern = r'line-height:\s*(\d+)'
            line_heights = [int(lh) for lh in re.findall(lh_pattern, self.html)]
            
            for lh in set(line_heights):
                if lh not in {21, 23}:
                    resultado.adicionar_erro(ErroRevisao(
                        categoria="estilos",
                        tipo="line_height_nao_padrao",
                        descricao=f"Line-height não padrão: {lh}px",
                        sugestao="Usar line-height: 21px (texto) ou 23px (rodapé)",
                        penalidade=5
                    ))
                    break


# ============================================================================
# VERIFICADOR DE CONTEÚDO
# ============================================================================

class VerificadorConteudo:
    """Verifica variáveis SF, links e qualidade do conteúdo."""
    
    def __init__(self, soup: BeautifulSoup, html_content: str):
        self.soup = soup
        self.html = html_content
    
    def verificar(self, resultado: ResultadoRevisao) -> None:
        """Executa todas as verificações de conteúdo."""
        self._verificar_variaveis_sf(resultado)
        self._verificar_links(resultado)
        self._verificar_imagens(resultado)
        self._verificar_titulo(resultado)
        self._verificar_saudacao(resultado)
    
    def _verificar_variaveis_sf(self, resultado: ResultadoRevisao):
        """Verifica uso correto das variáveis Salesforce."""
        # Verificar se tem saudação personalizada
        tem_nome = any(var in self.html for var in ['%%Nome%%', '%%Primeiro_Nome%%', '#NOME'])
        
        if not tem_nome:
            resultado.adicionar_erro(ErroRevisao(
                categoria="conteudo",
                tipo="sem_personalizacao",
                descricao="Saudação personalizada não encontrada",
                sugestao="Adicionar %%Nome%% ou %%Primeiro_Nome%% na saudação",
                penalidade=15
            ))
        
        # Verificar variáveis mal formadas
        variaveis_invalidas = re.findall(r'%%[^%]+%%', self.html)
        for var in variaveis_invalidas:
            if var not in VARIAVEIS_SF and not any(v in var for v in ['utm', 'UTM']):
                resultado.adicionar_erro(ErroRevisao(
                    categoria="conteudo",
                    tipo="variavel_invalida",
                    descricao=f"Variável Salesforce possivelmente inválida: {var}",
                    sugestao=f"Variáveis válidas: {', '.join(VARIAVEIS_SF[:5])}...",
                    penalidade=10
                ))
                break
    
    def _verificar_links(self, resultado: ResultadoRevisao):
        """Verifica links no HTML."""
        links = self.soup.find_all('a')
        
        links_vazios = 0
        for link in links:
            href = link.get('href', '')
            
            # Link vazio ou placeholder
            if not href or href == '#' or href == 'URL':
                links_vazios += 1
        
        if links_vazios > 0:
            resultado.adicionar_erro(ErroRevisao(
                categoria="conteudo",
                tipo="links_vazios",
                descricao=f"{links_vazios} link(s) sem URL válida",
                sugestao="Preencher todos os hrefs com URLs reais ou variáveis SF",
                penalidade=10
            ))
    
    def _verificar_imagens(self, resultado: ResultadoRevisao):
        """Verifica se imagens têm atributos corretos."""
        imagens = self.soup.find_all('img')
        
        for img in imagens:
            # Verificar alt
            alt = img.get('alt', '')
            if not alt:
                resultado.adicionar_erro(ErroRevisao(
                    categoria="conteudo",
                    tipo="img_sem_alt",
                    descricao="Imagem sem atributo alt",
                    sugestao="Adicionar alt descritivo para acessibilidade",
                    penalidade=5
                ))
                break
            
            # Verificar src
            src = img.get('src', '')
            if not src or not src.startswith('http'):
                resultado.adicionar_erro(ErroRevisao(
                    categoria="conteudo",
                    tipo="img_src_invalido",
                    descricao="Imagem com src inválido ou relativo",
                    sugestao="Usar URLs absolutas para todas as imagens",
                    penalidade=10
                ))
                break
    
    def _verificar_titulo(self, resultado: ResultadoRevisao):
        """Verifica presença de título no email."""
        # Procurar por strong com tamanho 18
        titulos = self.soup.find_all('strong', style=lambda x: x and '18px' in x)
        
        if not titulos:
            # Tentar encontrar de outra forma
            titulos = self.soup.find_all(style=lambda x: x and '18px' in str(x) and 'color' in str(x))
        
        if not titulos:
            resultado.adicionar_erro(ErroRevisao(
                categoria="conteudo",
                tipo="sem_titulo",
                descricao="Título principal não identificado",
                sugestao="Adicionar título com font-size: 18px e cor #002D4B",
                penalidade=15
            ))
    
    def _verificar_saudacao(self, resultado: ResultadoRevisao):
        """Verifica formato da saudação."""
        texto = self.soup.get_text()
        
        # Procurar saudação
        saudacoes_validas = ['Olá,', 'Prezado(a)', 'Caro(a)']
        tem_saudacao = any(s in texto for s in saudacoes_validas)
        
        if not tem_saudacao:
            resultado.adicionar_erro(ErroRevisao(
                categoria="conteudo",
                tipo="sem_saudacao",
                descricao="Saudação padrão não encontrada",
                sugestao="Iniciar com 'Olá, %%Nome%%' ou similar",
                penalidade=10
            ))
        
        # Verificar saudação duplicada
        contagem_ola = texto.lower().count('olá,')
        if contagem_ola > 1:
            resultado.adicionar_erro(ErroRevisao(
                categoria="conteudo",
                tipo="saudacao_duplicada",
                descricao=f"Saudação 'Olá' aparece {contagem_ola} vezes",
                sugestao="Manter apenas uma saudação no início do texto",
                penalidade=10
            ))


# ============================================================================
# FUNÇÕES DE REVISÃO
# ============================================================================

def revisar_arquivo(caminho: str) -> ResultadoRevisao:
    """Revisa um único arquivo HTML e retorna o resultado."""
    resultado = ResultadoRevisao(
        arquivo=caminho,
        data_revisao=datetime.now().isoformat()
    )
    
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            html_content = f.read()
    except Exception as e:
        resultado.adicionar_erro(ErroRevisao(
            categoria="estrutura",
            tipo="erro_leitura",
            descricao=f"Não foi possível ler o arquivo: {e}",
            sugestao="Verificar permissões e encoding do arquivo",
            penalidade=100
        ))
        resultado.calcular_nota_final()
        return resultado
    
    # Parse HTML
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Executar verificações
    print(f"  [1/4] Verificando estrutura...")
    VerificadorEstrutura(soup, html_content).verificar(resultado)
    
    print(f"  [2/4] Verificando ortografia...")
    VerificadorOrtografia(soup).verificar(resultado)
    
    print(f"  [3/4] Verificando estilos...")
    VerificadorEstilos(soup, html_content).verificar(resultado)
    
    print(f"  [4/4] Verificando conteúdo...")
    VerificadorConteudo(soup, html_content).verificar(resultado)
    
    # Calcular nota final
    resultado.calcular_nota_final()
    
    return resultado


def revisar_pasta(pasta: str) -> Tuple[List[ResultadoRevisao], Dict]:
    """Revisa todos os arquivos HTML em uma pasta. Retorna resultados e estatisticas."""
    resultados = []
    
    if not os.path.exists(pasta):
        print(f"[ERRO] Pasta nao encontrada: {pasta}")
        return resultados, {}
    
    arquivos_html = [f for f in os.listdir(pasta) if f.endswith('.html')]
    
    print(f"\n{'='*70}")
    print(f"PASTA: {pasta}")
    print(f"{'='*70}")
    print(f"[INFO] Revisando {len(arquivos_html)} arquivos...\n")
    
    for i, arquivo in enumerate(arquivos_html, 1):
        caminho = os.path.join(pasta, arquivo)
        print(f"[{i}/{len(arquivos_html)}] {arquivo}")
        
        resultado = revisar_arquivo(caminho)
        resultados.append(resultado)
        
        # Mostrar porcentagens de cada categoria
        status = "[OK]" if resultado.aprovado else "[X]"
        print(f"  Estrutura: {resultado.nota_estrutura}% | Ortografia: {resultado.nota_ortografia}% | Estilos: {resultado.nota_estilos}% | Conteudo: {resultado.nota_conteudo}%")
        print(f"  NOTA FINAL: {resultado.nota_final:.1f}% - {status}\n")
    
    # Calcular estatisticas da pasta
    if resultados:
        aprovados = sum(1 for r in resultados if r.aprovado)
        reprovados = len(resultados) - aprovados
        media_estrutura = sum(r.nota_estrutura for r in resultados) / len(resultados)
        media_ortografia = sum(r.nota_ortografia for r in resultados) / len(resultados)
        media_estilos = sum(r.nota_estilos for r in resultados) / len(resultados)
        media_conteudo = sum(r.nota_conteudo for r in resultados) / len(resultados)
        media_final = sum(r.nota_final for r in resultados) / len(resultados)
        
        stats = {
            'pasta': pasta,
            'total': len(resultados),
            'aprovados': aprovados,
            'reprovados': reprovados,
            'media_estrutura': media_estrutura,
            'media_ortografia': media_ortografia,
            'media_estilos': media_estilos,
            'media_conteudo': media_conteudo,
            'media_final': media_final
        }
        
        # Mostrar resumo da pasta
        print(f"-" * 70)
        print(f"RESUMO DA PASTA: {pasta}")
        print(f"-" * 70)
        print(f"Total: {len(resultados)} | Aprovados: {aprovados} | Reprovados: {reprovados}")
        print(f"MEDIAS: Estrutura: {media_estrutura:.1f}% | Ortografia: {media_ortografia:.1f}% | Estilos: {media_estilos:.1f}% | Conteudo: {media_conteudo:.1f}%")
        print(f"MEDIA GERAL DA PASTA: {media_final:.1f}%")
        print()
        
        return resultados, stats
    
    return resultados, {}


def revisar_todas_pastas(diretorio_base: str = ".") -> Tuple[List[ResultadoRevisao], List[Dict]]:
    """Revisa todas as pastas HTML_* no diretorio. Retorna resultados e stats por pasta."""
    resultados = []
    stats_por_pasta = []
    
    pastas_html = [d for d in os.listdir(diretorio_base) 
                   if os.path.isdir(os.path.join(diretorio_base, d)) 
                   and d.startswith(PASTAS_HTML_PREFIX)]
    
    print(f"[INFO] Encontradas {len(pastas_html)} pastas HTML")
    
    for pasta in sorted(pastas_html):
        caminho_pasta = os.path.join(diretorio_base, pasta)
        resultados_pasta, stats = revisar_pasta(caminho_pasta)
        resultados.extend(resultados_pasta)
        if stats:
            stats_por_pasta.append(stats)
    
    return resultados, stats_por_pasta


# ============================================================================
# RELATÓRIO E NOTIFICAÇÕES
# ============================================================================

def gerar_relatorio(resultados: List[ResultadoRevisao], caminho_saida: str = "relatorio_revisao.json"):
    """Gera relatório JSON com todos os resultados."""
    
    # Estatísticas
    total = len(resultados)
    aprovados = sum(1 for r in resultados if r.aprovado)
    reprovados = total - aprovados
    media_notas = sum(r.nota_final for r in resultados) / total if total > 0 else 0
    
    relatorio = {
        "data_geracao": datetime.now().isoformat(),
        "nota_minima_aprovacao": NOTA_MINIMA,
        "estatisticas": {
            "total_arquivos": total,
            "aprovados": aprovados,
            "reprovados": reprovados,
            "taxa_aprovacao": f"{(aprovados/total*100):.1f}%" if total > 0 else "N/A",
            "media_notas": round(media_notas, 1)
        },
        "resultados": [asdict(r) for r in resultados]
    }
    
    with open(caminho_saida, 'w', encoding='utf-8') as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2)
    
    print(f"\n[OK] Relatório salvo em: {caminho_saida}")
    
    return relatorio


def gerar_relatorio_docx(resultados: List[ResultadoRevisao], pasta_analisada: str, caminho_saida: str):
    """Gera um relatório DOCX detalhado e visual com os resultados da revisão."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor, Cm
    
    doc = docx.Document()
    
    # --- Estilos base ---
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Arial'
    font.size = Pt(11)
    
    # --- Titulo ---
    titulo = doc.add_heading('Relatório de Revisão de HTMLs - FGV', 0)
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # --- Meta Informações ---
    doc.add_paragraph(f"Local Analisado: {pasta_analisada}", style='Intense Quote')
    doc.add_paragraph(f"Gerado em: {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}")
    
    # --- Resumo Executivo ---
    doc.add_heading('📊 Resumo Executivo', level=1)
    
    total = len(resultados)
    aprovados = sum(1 for r in resultados if r.aprovado)
    reprovados = total - aprovados
    media_geral = sum(r.nota_final for r in resultados) / total if total > 0 else 0
    taxa_aprovacao = (aprovados / total * 100) if total > 0 else 0
    
    p = doc.add_paragraph()
    p.add_run(f"MÉDIA GERAL: {media_geral:.1f}%\n").bold = True
    p.add_run(f"(Nota mínima para aprovação: {NOTA_MINIMA}%)\n\n")
    
    try:
        table = doc.add_table(rows=2, cols=4)
        table.style = 'Light Grid Accent 1'
    except KeyError:
        # Fallback if style is missing in default template
        table = doc.add_table(rows=2, cols=4)
        table.style = 'Table Grid'
        
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Total Arquivos'
    hdr_cells[1].text = '✅ Aprovados'
    hdr_cells[2].text = '❌ Reprovados'
    hdr_cells[3].text = 'Taxa de Aprovação'
    
    row_cells = table.rows[1].cells
    row_cells[0].text = str(total)
    row_cells[1].text = str(aprovados)
    row_cells[2].text = str(reprovados)
    row_cells[3].text = f"{taxa_aprovacao:.1f}%"
    
    # --- Análise de Tendência de Erros ---
    if reprovados > 0:
        doc.add_heading('📈 Análise de Erros Frequentes', level=1)
        erros_categorias = {"estrutura": 0, "ortografia": 0, "estilos": 0, "conteudo": 0}
        for r in resultados:
            for erro in r.erros:
                erros_categorias[erro['categoria'].lower()] += 1
                
        if sum(erros_categorias.values()) > 0:
            cat_max = max(erros_categorias, key=erros_categorias.get)
            qnt_max = erros_categorias[cat_max]
            p_cat = doc.add_paragraph(f"⚠️ Atenção! A maior incidência de problemas está na verificação de ", style='Normal')
            p_cat.add_run(f"{cat_max.upper()}").bold = True
            doc.add_paragraph(f"Total de falhas nesta categoria em todos os arquivos: {qnt_max} ocorrências.")
    
    # --- Detalhamento ---
    doc.add_page_break()
    doc.add_heading('📋 Detalhamento por Arquivo', level=1)
    
    for idx, r in enumerate(resultados, 1):
        nome_arquivo = os.path.basename(r.arquivo)
        doc.add_heading(f"{idx}. {nome_arquivo}", level=2)
        
        status_text = "✓ APROVADO" if r.aprovado else "✗ REPROVADO"
        p_status = doc.add_paragraph()
        run_status = p_status.add_run(f"Status: {status_text} | Nota: {r.nota_final:.1f}%")
        run_status.bold = True
        run_status.font.color.rgb = RGBColor(0, 153, 0) if r.aprovado else RGBColor(204, 0, 0)
        
        # Tabela de notas
        t_notas = doc.add_table(rows=2, cols=4)
        t_notas.style = 'Table Grid'
        t_notas.rows[0].cells[0].text = 'Estrutura'
        t_notas.rows[0].cells[1].text = 'Ortografia'
        t_notas.rows[0].cells[2].text = 'Estilos'
        t_notas.rows[0].cells[3].text = 'Conteúdo'
        t_notas.rows[1].cells[0].text = f"{r.nota_estrutura}%"
        t_notas.rows[1].cells[1].text = f"{r.nota_ortografia}%"
        t_notas.rows[1].cells[2].text = f"{r.nota_estilos}%"
        t_notas.rows[1].cells[3].text = f"{r.nota_conteudo}%"
        
        doc.add_paragraph()
        
        if r.erros:
            doc.add_paragraph("Correções Necessárias:", style='List Bullet')
            for erro in r.erros:
                p_err = doc.add_paragraph(style='Normal')
                p_err.paragraph_format.left_indent = Pt(10)
                
                cat_run = p_err.add_run(f"[{erro['categoria'].upper()}] ")
                cat_run.bold = True
                cat_run.font.color.rgb = RGBColor(255, 102, 0)
                
                p_err.add_run(f"{erro['tipo']}: {erro['descricao']} ")
                pen_run = p_err.add_run(f"(Impacto: -{erro['penalidade']} pontos)")
                pen_run.font.color.rgb = RGBColor(204, 0, 0)
                
                p_sug = doc.add_paragraph(style='Normal')
                p_sug.paragraph_format.left_indent = Pt(30)
                sug_run = p_sug.add_run(f"→ Ação recomendada: ")
                sug_run.italic = True
                p_sug.add_run(erro['sugestao'])
                
        else:
            p_ok = doc.add_paragraph("✓ Nenhum problema encontrado.", style='Normal')
            p_ok.runs[0].font.color.rgb = RGBColor(0, 153, 0)
            
        doc.add_paragraph()
        
    doc.save(caminho_saida)
    print(f"[OK] Relatório detalhado DOCX salvo em: {caminho_saida}")
    """Envia email de notificação para arquivos reprovados."""
    
    # Configurações de email do .env
    smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    smtp_port = int(os.getenv('SMTP_PORT', 587))
    email_remetente = os.getenv('EMAIL_REMETENTE')
    email_senha = os.getenv('EMAIL_SENHA')
    email_destinatario = os.getenv('EMAIL_NOTIFICACAO')
    
    if not all([email_remetente, email_senha, email_destinatario]):
        print("[AVISO] Configurações de email não encontradas no .env")
        print("        Adicione: EMAIL_REMETENTE, EMAIL_SENHA, EMAIL_NOTIFICACAO")
        return False
    
    # Montar corpo do email
    corpo = f"""
ALERTA: HTML Reprovado na Revisão de Qualidade
===============================================

Arquivo: {os.path.basename(resultado.arquivo)}
Data da Revisão: {resultado.data_revisao}
Nota Final: {resultado.nota_final:.1f}/100 (mínimo: {NOTA_MINIMA})

NOTAS POR CATEGORIA:
- Estrutura: {resultado.nota_estrutura}/100
- Ortografia: {resultado.nota_ortografia}/100
- Estilos: {resultado.nota_estilos}/100
- Conteúdo: {resultado.nota_conteudo}/100

ERROS ENCONTRADOS:
"""
    
    for i, erro in enumerate(resultado.erros, 1):
        corpo += f"""
{i}. [{erro['categoria'].upper()}] {erro['tipo']}
   Descrição: {erro['descricao']}
   Sugestão: {erro['sugestao']}
   Penalidade: -{erro['penalidade']} pontos
"""
    
    corpo += """
---
Este arquivo NÃO será enviado ao Salesforce até que os problemas sejam corrigidos.
O arquivo HTML está anexado para sua revisão.

Atenciosamente,
Agente Revisor de HTMLs - FGV
"""
    
    try:
        # Criar mensagem
        msg = MIMEMultipart()
        msg['From'] = email_remetente
        msg['To'] = email_destinatario
        msg['Subject'] = f"[ALERTA] HTML Reprovado: {os.path.basename(resultado.arquivo)} - Nota {resultado.nota_final:.0f}/100"
        
        msg.attach(MIMEText(corpo, 'plain', 'utf-8'))
        
        # Anexar arquivo HTML
        if os.path.exists(caminho_html):
            with open(caminho_html, 'rb') as f:
                anexo = MIMEBase('text', 'html')
                anexo.set_payload(f.read())
                encoders.encode_base64(anexo)
                anexo.add_header('Content-Disposition', f'attachment; filename="{os.path.basename(caminho_html)}"')
                msg.attach(anexo)
        
        # Enviar
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(email_remetente, email_senha)
            server.send_message(msg)
        
        print(f"[OK] Email de notificação enviado para {email_destinatario}")
        return True
        
    except Exception as e:
        print(f"[ERRO] Falha ao enviar email: {e}")
        return False


# ============================================================================
# INTEGRAÇÃO COM SALESFORCE
# ============================================================================

def verificar_antes_upload(caminho_html: str, enviar_notificacao: bool = True) -> Tuple[bool, ResultadoRevisao]:
    """
    Verifica HTML antes de enviar ao Salesforce.
    Retorna (liberado, resultado_revisao).
    """
    print(f"\n[VERIFICAÇÃO PRÉ-UPLOAD] {os.path.basename(caminho_html)}")
    
    resultado = revisar_arquivo(caminho_html)
    
    if resultado.aprovado:
        print(f"[OK] APROVADO - Nota {resultado.nota_final:.1f}/100")
        return True, resultado
    else:
        print(f"[X] REPROVADO - Nota {resultado.nota_final:.1f}/100 (minimo: {NOTA_MINIMA})")
        print(f"    Erros encontrados: {len(resultado.erros)}")
        
        if enviar_notificacao:
            enviar_notificacao_email(resultado, caminho_html)
        
        return False, resultado


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Função principal com argumentos de linha de comando."""
    parser = argparse.ArgumentParser(
        description='Agente Revisor de HTMLs - FGV',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  python agente_revisor_html.py --all                  # Revisar todas as pastas HTML_*
  python agente_revisor_html.py --pasta HTML_VIDEOS    # Revisar pasta específica
  python agente_revisor_html.py --arquivo arquivo.html # Revisar arquivo específico
        """
    )
    
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--all', '-a', action='store_true', help='Revisar todas as pastas HTML_*')
    group.add_argument('--pasta', '-p', type=str, help='Nome da pasta a revisar')
    group.add_argument('--arquivo', '-f', type=str, help='Caminho do arquivo a revisar')
    
    parser.add_argument('--notificar', '-n', action='store_true', help='Enviar emails para reprovados')
    parser.add_argument('--relatorio', '-r', type=str, default='relatorio_revisao.json', help='Caminho do relatório')
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("AGENTE REVISOR DE HTMLs - FGV")
    print(f"Nota minima para aprovacao: {NOTA_MINIMA}/100")
    print("=" * 70)
    
    resultados = []
    stats_por_pasta = []
    
    if args.all:
        resultados, stats_por_pasta = revisar_todas_pastas()
    elif args.pasta:
        resultados, stats = revisar_pasta(args.pasta)
        if stats:
            stats_por_pasta.append(stats)
    elif args.arquivo:
        resultado = revisar_arquivo(args.arquivo)
        resultados.append(resultado)
        
        # Mostrar detalhes do arquivo
        print(f"\n" + "-" * 70)
        print(f"RESULTADO: {os.path.basename(args.arquivo)}")
        print(f"-" * 70)
        print(f"  Estrutura:  {resultado.nota_estrutura}%")
        print(f"  Ortografia: {resultado.nota_ortografia}%")
        print(f"  Estilos:    {resultado.nota_estilos}%")
        print(f"  Conteudo:   {resultado.nota_conteudo}%")
        print(f"  --------------------------")
        print(f"  NOTA FINAL: {resultado.nota_final:.1f}%")
        
        status = "[OK] APROVADO" if resultado.aprovado else "[X] REPROVADO"
        print(f"  Status: {status}")
        
        if resultado.erros:
            print(f"\nErros encontrados ({len(resultado.erros)}):")
            for erro in resultado.erros:
                print(f"  - [{erro['categoria']}] {erro['descricao']}")
    
    if resultados:
        # Gerar relatorio JSON
        relatorio = gerar_relatorio(resultados, args.relatorio)
        
        # Gerar relatorio DOCX com nome dinâmico
        agente_id = "GERAL"
        if args.pasta:
            agente_id = os.path.basename(os.path.normpath(args.pasta))
        elif args.arquivo:
            agente_id = "ARQUIVO"
            
        data_str = datetime.now().strftime('%Y-%m-%d_%H-%M')
        pasta_dest = os.path.dirname(args.relatorio) if os.path.dirname(args.relatorio) else "."
        nome_docx = f"relatorio_{agente_id}_{data_str}.docx"
        caminho_docx = os.path.join(pasta_dest, nome_docx)
        
        gerar_relatorio_docx(resultados, args.pasta or args.arquivo or "Todas as pastas", caminho_docx)
        
        # Resumo final com estatisticas por pasta
        print("\n" + "=" * 70)
        print("RESUMO FINAL DA REVISAO")
        print("=" * 70)
        
        # Se tem stats por pasta, mostrar tabela
        if stats_por_pasta:
            print("\nESTATISTICAS POR PASTA:")
            print("-" * 70)
            print(f"{'PASTA':<30} {'TOTAL':>6} {'OK':>5} {'FAIL':>5} {'MEDIA':>8}")
            print("-" * 70)
            
            for s in stats_por_pasta:
                nome_pasta = os.path.basename(s['pasta'])[:28]
                print(f"{nome_pasta:<30} {s['total']:>6} {s['aprovados']:>5} {s['reprovados']:>5} {s['media_final']:>7.1f}%")
            
            print("-" * 70)
        
        # Totais gerais
        print(f"\nTOTAIS:")
        print(f"  Total de arquivos: {relatorio['estatisticas']['total_arquivos']}")
        print(f"  Aprovados: {relatorio['estatisticas']['aprovados']}")
        print(f"  Reprovados: {relatorio['estatisticas']['reprovados']}")
        print(f"  Taxa de aprovacao: {relatorio['estatisticas']['taxa_aprovacao']}")
        print(f"  Media geral: {relatorio['estatisticas']['media_notas']:.1f}%")
        
        # Enviar notificacoes para reprovados
        if args.notificar:
            reprovados = [r for r in resultados if not r.aprovado]
            if reprovados:
                print(f"\n[INFO] Enviando {len(reprovados)} notificacoes por email...")
                for resultado in reprovados:
                    enviar_notificacao_email(resultado, resultado.arquivo)


if __name__ == "__main__":
    main()
