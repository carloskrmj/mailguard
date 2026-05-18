#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fluxo Momento 2 - Nivel 2 (Engajados) e Nivel 3 (Cadastrados)
================================================================

O Script funciona com 100% de Crawler em tempo real nos sites oficiais.
- Puxa Video e Thumb da Planilha
- Puxa o Quadro de MPGC nativamente injetado
- Cria os HTMLs padronizados com Header e Footer SFMC Tracking
- Cria WA e SMS associados com base na geracao pura da OpenAI.
"""

from __future__ import annotations

import os
import re
import sys
import time
import socket
import unicodedata
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests
from bs4 import BeautifulSoup
import openai
import ssl
import urllib3
from requests.adapters import HTTPAdapter
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ============================================================================
# DNS FIX: A rede FGV resolve mestrado-doutorado.fgv.br para um IP interno
# (10.61.32.77) que nao e acessivel via HTTPS da propria rede interna.
# Solucao: interceptar getaddrinfo e re-resolver via DNS publico (8.8.8.8)
# quando um IP RFC-1918 for detectado.
# ============================================================================

_DOMINIOS_FGV = {
    "mestrado-doutorado.fgv.br",
}
_DNS_PUBLICO = "8.8.8.8"
_dns_cache: Dict[str, str] = {}  # hostname -> IP publico resolvido
_orig_getaddrinfo = socket.getaddrinfo


def _ip_e_interno(ip: str) -> bool:
    """Retorna True se o IP pertence a faixas RFC-1918 (privadas)."""
    if ip.startswith("10."):
        return True
    if ip.startswith("192.168."):
        return True
    if ip.startswith("172."):
        try:
            segundo_octeto = int(ip.split(".")[1])
            if 16 <= segundo_octeto <= 31:
                return True
        except (IndexError, ValueError):
            pass
    return False


def _resolver_via_dns_publico(hostname: str) -> Optional[str]:
    """Resolve hostname usando o DNS publico 8.8.8.8 via UDP direto."""
    if hostname in _dns_cache:
        return _dns_cache[hostname]
    try:
        import struct
        import random

        # Monta query DNS manual (tipo A, classe IN)
        query_id = random.randint(0, 65535)
        flags = 0x0100  # standard query, recursion desired
        labels = hostname.split(".")
        qname = b"".join(
            bytes([len(lbl)]) + lbl.encode() for lbl in labels
        ) + b"\x00"
        query = struct.pack("!HHHHHH", query_id, flags, 1, 0, 0, 0)
        query += qname + struct.pack("!HH", 1, 1)  # QTYPE=A, QCLASS=IN

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(3)
        sock.sendto(query, (_DNS_PUBLICO, 53))
        data, _ = sock.recvfrom(512)
        sock.close()

        # Parsear resposta: pular header (12 bytes) + nome da pergunta + QTYPE/QCLASS (4 bytes)
        offset = 12
        # Pular QNAME
        while offset < len(data):
            length = data[offset]
            if length == 0:
                offset += 1
                break
            elif (length & 0xC0) == 0xC0:  # compressao
                offset += 2
                break
            else:
                offset += length + 1
        offset += 4  # QTYPE + QCLASS

        # Parsear respostas
        ancount = struct.unpack("!H", data[6:8])[0]
        for _ in range(ancount):
            if offset >= len(data):
                break
            # Pular nome (pode ser compressao)
            if (data[offset] & 0xC0) == 0xC0:
                offset += 2
            else:
                while offset < len(data) and data[offset] != 0:
                    offset += data[offset] + 1
                offset += 1
            if offset + 10 > len(data):
                break
            rtype, rclass, rdttl, rdlen = struct.unpack("!HHIH", data[offset:offset+10])
            offset += 10
            if rtype == 1 and rdlen == 4:  # tipo A, IPv4
                ip = ".".join(str(b) for b in data[offset:offset+4])
                _dns_cache[hostname] = ip
                return ip
            offset += rdlen

    except Exception:
        pass
    return None


def _patched_getaddrinfo(host, port, *args, **kwargs):
    """Intercepta getaddrinfo para forcar IP publico em dominios FGV que
    o DNS interno da empresa resolve erroneamente para IPs privados."""
    result = _orig_getaddrinfo(host, port, *args, **kwargs)

    # Verificar se algum IP retornado e interno
    has_internal = any(
        _ip_e_interno(r[4][0])
        for r in result
        if r[0] in (socket.AF_INET, socket.AF_INET6) and r[4]
    )

    if has_internal and isinstance(host, str) and any(d in host for d in _DOMINIOS_FGV):
        ip_pub = _resolver_via_dns_publico(host)
        if ip_pub:
            print(f"    [DNS FIX] {host} interno -> {ip_pub} (publico)")
            # Re-chamar com o IP publico para obter o formato certo de addrinfo
            try:
                return _orig_getaddrinfo(ip_pub, port, *args, **kwargs)
            except Exception:
                pass

    return result


# Ativar o patch global
socket.getaddrinfo = _patched_getaddrinfo


class _TLSAdapter(HTTPAdapter):
    """Adapter que resolve SSL handshake failure nos sites FGV."""
    def init_poolmanager(self, *args, **kwargs):
        ctx = ssl.create_default_context()
        ctx.set_ciphers("DEFAULT:@SECLEVEL=1")
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.options |= 0x4  # OP_LEGACY_SERVER_CONNECT
        kwargs["ssl_context"] = ctx
        super().init_poolmanager(*args, **kwargs)

    def send(self, request, **kwargs):
        kwargs.setdefault("verify", False)
        return super().send(request, **kwargs)


_http_session = requests.Session()
_http_session.mount("https://", _TLSAdapter())
_http_session.mount("http://", HTTPAdapter())
_http_session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
})

# CONFIGURATIONS & CONSTANTS
# ============================================================================

PLANILHA = "Banco_de_videos_e_thumbs_Mestradao.xlsx"
ABA_PROGRAMAS = "Programas"
ABA_VIDEOS = "Vídeos"
CAMINHO_CHAVE_OPENAI = "Chave_openAI.txt"

PASTA_N2 = "N2_MOMENTO2"
PASTA_N3 = "N3_MOMENTO2"
# WhatsApp fica dentro das pastas N2/N3, subpasta WHATSAPP/{sigla}
# (constantes mantidas por compatibilidade com MODO_SOMENTE_WA legado)
PASTA_WA_N2 = "WHATSAPP_N2_MOMENTO2"
PASTA_WA_N3 = "WHATSAPP_N3_MOMENTO2"

# Cursos com inscrições abertas no momento.
# Deixe vazio [] para processar TODOS os cursos da planilha.
CURSOS_ATIVOS = ["MPE", "MPD", "DPD", "MGEI", "MPAPN", "MARJ", "DARJ", "DPAP", "DADR", "MADR", "MPDNA", "MPA", "MPGC", "MPGI", "MPGPP", "MPPG", "MPEB", "CDEB"]

# ============================================================================
# MODO DE EXECUÇÃO
# Altere MODO_SOMENTE_WA = True para regenerar APENAS os arquivos WhatsApp
# usando os HTMLs já gerados como base (sem scraping nem IA de e-mail).
# ============================================================================
MODO_SOMENTE_WA = False

# Filtro de temas: deixe [] para gerar TODOS os temas.
# Exemplo: ["diferenciais"] gera somente o tema diferenciais.
TEMAS_FILTRO: list = []

HEADER_BASE = "https://www18.fgv.br/mailing/_EXT/2026/Header"
WHATSAPP_URL = "https://api.whatsapp.com/send/?phone=5521999144780&text=Gostaria+de+receber+informa%C3%A7%C3%B5es+sobre+os+Mestrados+e+Doutorados+da+FGV.&type=phone_number&app_absent=0"
# Thumbnail genérico usado como fallback quando o curso não tem thumb específico na planilha
THUMB_GENERICO = "https://www18.fgv.br/mailing/IA_e_Inovacao/Comite_de_IA/thumb_generico.png"

CABECALHO_SMS = "FGV: "
RODAPE_SMS = " (p/ sair envie ENCERRAR)"
LINK_MOCK_SMS = "go.fgv.br/5XOk95s79Do"
COR_AZUL_MARINHO = "#002D4B"
TERMOS_DESTAQUE_FIXOS = [
    "AACSB",
    "EQUIS",
    "AMBA",
    "CAPES",
    "nota maxima na CAPES",
    "nota máxima na CAPES",
    "tripla coroa",
    "triplice coroa",
    "SNOC",
    "Harvard Business School",
    "MIT",
    "Oxford",
    "Cambridge",
    "HEC Paris",
    "IESE",
    "IE Business School",
    "ESADE",
    "ESSEC",
    "Bocconi",
    "Sciences Po",
    "Partnership International Management",
    "PIM",
    "NASPAA",
]
TERMOS_DESTAQUE_ESTRANGEIROS = [
    "double degree",
    "dual degree",
    "exchange program",
    "global immersion",
    "international module",
    "study trip",
    "summer school",
    "visiting scholar",
    "full-time",
    "part-time",
    "blended learning",
    "case method",
    "learning by doing",
    "design thinking",
    "problem based learning",
    "PBL",
]
EXPRESSOES_INVESTIMENTO = [
    "investimento",
    "mensalidade",
    "valor do curso",
    "valor de investimento",
    "valor da mensalidade",
    "parcelamento",
    "parcelas",
    "taxa de inscricao",
    "taxa de inscrição",
    "valor total",
    "reembolso",
    "bolsa de estudo"
]
PALAVRAS_FIM_INCOMPLETO = {
    "e", "de", "da", "do", "das", "dos", "em", "para", "com", "que",
    "na", "no", "nas", "nos", "ao", "aos", "a", "o", "as", "os",
    "por", "sem", "sobre", "como", "entre", "ou", "se", "mais",
    "cada", "todo", "toda", "um", "uma", "seu", "sua", "seus", "suas",
    "este", "esta", "esse", "essa", "pelo", "pela", "pelos", "pelas",
    "num", "numa", "alem", "tambem", "ainda", "ja", "muito",
    "qual", "quais", "onde", "quando", "porque", "pois",
    "assim", "entao", "tambem", "outros", "outras",
}

SFMC_TRACKING_FOOTER = """<!--Barra DICOM 2026 Portugues-->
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
<!--Barra DICOM 2026 Portugues-->
<custom name="opencounter" type="tracking"/>
<p>&nbsp;</p>
<table cellpadding="2" cellspacing="0" ID="Table5" Border=0 width="100%">
  <tr><td align="center"><font face="Arial, sans-serif" color="#444444" size="1">Este e-mail foi enviado por: <b>%%Member_Busname%%</b><br>%%Member_Addr%% %%Member_City%%, %%Member_State%%, %%Member_PostalCode%%, %%Member_Country%%<br><br>
 Para visualizar este e-mail como página da web, acesse <a href="%%view_email_url%%"> aqui</a>.<br><br>
 Acesse <a href="%%profile_center_url%%">aqui</a> para atualizar seus dados conosco.<br><br>
 Caso não queira mais receber nossos e-mails, clique <a href="%%unsub_center_url%%" alias="Unsubscribe">aqui</a>.</font></td></tr>
</table>
<p>&nbsp;</p>"""

QUADRO_MPGC = """<table width="500" border="0" cellpadding="0" cellspacing="0" align="center" style="border: 1px solid #E0E0E0;">
  <tr><td colspan="3" style="font-family: Arial, sans-serif; font-size: 16px; color: #003A78; font-weight: bold; padding: 15px 10px; background-color: #F5F5F5;">CONHEÇA AS OITO LINHAS DE ATUAÇÃO:</td></tr>
  <tr><td colspan="3" height="1" bgcolor="#002D4D"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;"><img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/saude.png" width="30" height="30" alt="Gestão da Saúde" style="display: block; border: 0;"/></td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">Gestão da Saúde</td>
    <td width="130" align="center" style="padding: 8px 0;"><a href="https://mestrado-doutorado.fgv.br/gestao-da-saude?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_SAUDE">INSCREVA-SE</a></td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;"><img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/supply.png" width="30" height="30" alt="Gestão de Supply Chain" style="display: block; border: 0;"/></td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">Gestão de Supply Chain</td>
    <td width="130" align="center" style="padding: 8px 0;"><a href="https://mestrado-doutorado.fgv.br/gestao-de-supply-chain?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_SUPPLY">INSCREVA-SE</a></td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;"><img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/pessoas.png" width="30" height="30" alt="Gestão de Pessoas" style="display: block; border: 0;"/></td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">Gestão de Pessoas</td>
    <td width="130" align="center" style="padding: 8px 0;"><a href="https://mestrado-doutorado.fgv.br/gestao-de-pessoas?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_PESSOAS">INSCREVA-SE</a></td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;"><img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/mkt.png" width="30" height="30" alt="Gestão de Marketing, Crescimento e Experiência do Consumidor" style="display: block; border: 0;"/></td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">Gestão de Marketing, Crescimento e Experiência do Consumidor</td>
    <td width="130" align="center" style="padding: 8px 0;"><a href="https://mestrado-doutorado.fgv.br/gestao-de-marketing?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_MARKETING">INSCREVA-SE</a></td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;"><img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/ti.png" width="30" height="30" alt="Tecnologia da Informação" style="display: block; border: 0;"/></td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">Tecnologia da Informação</td>
    <td width="130" align="center" style="padding: 8px 0;"><a href="https://mestrado-doutorado.fgv.br/tecnologia-da-informacao?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_TI">INSCREVA-SE</a></td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;"><img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/financas.png" width="30" height="30" alt="Finanças e Controladoria" style="display: block; border: 0;"/></td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">Finanças e Controladoria</td>
    <td width="130" align="center" style="padding: 8px 0;"><a href="https://mestrado-doutorado.fgv.br/financas-e-controladoria?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_FINANCAS">INSCREVA-SE</a></td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;"><img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_aluno/images/sustentabilidade.png" width="30" height="30" alt="Sustentabilidade" style="display: block; border: 0;"/></td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">Sustentabilidade</td>
    <td width="130" align="center" style="padding: 8px 0;"><a href="https://mestrado-doutorado.fgv.br/sustentabilidade?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_SUSTENTABILIDADE">INSCREVA-SE</a></td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
  <tr>
    <td width="40" align="center" style="padding: 8px 0;"><img src="https://www18.fgv.br/mailing/_EXT/2024/RJ/PRESIDENCIA/60919_mestradao/engajamento_eaesp/gestao_dif/images/inovacao.png" width="30" height="30" alt="Inovação Corporativa" style="display: block; border: 0;"/></td>
    <td width="310" style="font-family: Arial, sans-serif; font-size: 13px; color: #333333; padding: 8px 5px;">Inovação Corporativa</td>
    <td width="130" align="center" style="padding: 8px 0;"><a href="https://mestrado-doutorado.fgv.br/inovacao-corporativa?utm_source=salesforce&utm_medium=email&utm_campaign=mestrado-unificado_MPGC&utm_content=Linhas_V3" target="_blank" style="display: inline-block; background-color: #002D4D; color: #FFFFFF; font-family: Arial, sans-serif; font-size: 12px; font-weight: bold; text-decoration: none; padding: 8px 15px; border-radius: 3px;" alias="INSCREVA-SE_INOVACAO">INSCREVA-SE</a></td>
  </tr>
  <tr><td colspan="3" height="1" bgcolor="#E0E0E0"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="auto"></td><td width="500" height="30"></td><td width="50" height="auto"></td></tr>
</table>"""

# ============================================================================
# CURSOS E TEMAS
# ============================================================================

CURSOS = [
    {"sigla": "MPD", "nome": "Mestrado Profissional em Direito e Empreendimento", "escola": "FGV Direito SP", "tipo": "profissional"},
    {"sigla": "DPD", "nome": "Doutorado Profissional em Direito e Empreendimento", "escola": "FGV Direito SP", "tipo": "profissional"},
    {"sigla": "MGEI", "nome": "Mestrado Profissional em Gestão Empresarial - Intensivo", "escola": "FGV EBAPE", "tipo": "profissional"},
    {"sigla": "MPAPN", "nome": "Mestrado Profissional em Administração Pública - Intensivo", "escola": "FGV EBAPE", "tipo": "profissional"},
    {"sigla": "MARJ", "nome": "Mestrado Acadêmico em Administração", "escola": "FGV EBAPE", "tipo": "academico"},
    {"sigla": "DARJ", "nome": "Doutorado Acadêmico em Administração", "escola": "FGV EBAPE", "tipo": "academico"},
    {"sigla": "DPAP", "nome": "Doutorado Profissional em Administração Pública", "escola": "FGV EBAPE", "tipo": "profissional"},
    {"sigla": "MPE", "nome": "Mestrado Profissional em Finanças e Economia", "escola": "FGV EESP", "tipo": "profissional"},
    {"sigla": "MPGC", "nome": "Mestrado Profissional em Gestão para a Competitividade", "escola": "FGV EAESP", "tipo": "profissional"},
    {"sigla": "MPA", "nome": "Mestrado Profissional em Administração", "escola": "FGV EAESP", "tipo": "profissional"},
    {"sigla": "MPGI", "nome": "Mestrado Profissional em Gestão Internacional", "escola": "FGV EAESP", "tipo": "profissional"},
    {"sigla": "MPGPP", "nome": "Mestrado Profissional em Gestão e Políticas Públicas", "escola": "FGV EAESP", "tipo": "profissional"},
    {"sigla": "MPDNA", "nome": "Mestrado Profissional em Direito dos Negócios e Arbitragem", "escola": "FGV Direito Rio", "tipo": "profissional"},
    {"sigla": "DADR", "nome": "Doutorado Acadêmico em Direito da Regulação", "escola": "FGV Direito Rio", "tipo": "academico"},
    {"sigla": "MADR", "nome": "Mestrado Acadêmico em Direito da Regulação", "escola": "FGV Direito Rio", "tipo": "academico"},
]

TEMAS_PROFISSIONAL = [
    {"tema": "diferenciais", "display": "Diferenciais"},
    {"tema": "flexibilidade", "display": "Flexibilidade"},
    {"tema": "grade-curricular", "display": "Grade Curricular"},
    {"tema": "encantamento", "display": "Encantamento"},
    {"tema": "internacionalizacao", "display": "Internacionalização"},
    {"tema": "corpo-docente", "display": "Corpo Docente"},
    {"tema": "video", "display": "Vídeo"},
]

TEMAS_ACADEMICO = [
    {"tema": "diferenciais", "display": "Diferenciais"},
    {"tema": "grade-curricular", "display": "Grade Curricular"},
    {"tema": "encantamento", "display": "Encantamento"},
    {"tema": "internacionalizacao", "display": "Internacionalização"},
    {"tema": "corpo-docente", "display": "Corpo Docente"},
    {"tema": "linhas-pesquisa", "display": "Linhas de Pesquisa"},
    {"tema": "video", "display": "Vídeo"},
]


INTERNACIONALIZACAO_QUADROS = {
    "MPGC": {
        "titulo": "Mestrado Profissional em Gestão para a Competitividade",
        "bullets": [
            ("&#127757;", "Uso de benchmarks e referencias internacionais"),
            ("&#127758;", "Inserção em redes globais (GNAM)"),
            ("&#127891;", "Possibilidade de intercambio e experiencias internacionais"),
        ],
        "apoio": "GNAM | Intercambio | Cases internacionais",
    },
    "MPGI": {
        "titulo": "Mestrado Profissional em Gestão Internacional",
        "bullets": [
            ("&#127757;", "Formação voltada  atuação global"),
            ("&#127891;", "Dupla titulação internacional"),
            ("&#127758;", "Experiencia academica multicultural"),
        ],
        "apoio": "FR HEC Paris | IT Bocconi | US Yale | UK LSE",
    },
    "MPA": {
        "titulo": "Mestrado Profissional em Administração (MPA)",
        "bullets": [
            ("&#127757;", "Imersões internacionais"),
            ("&#127758;", "Intercambio"),
            ("&#127760;", "Discussões em contexto global de gestão"),
        ],
        "apoio": "AR Torquato de Tella | US Universidade do Texas | FR HEC Paris",
    },
    "MPE": {
        "titulo": "Mestrado Profissional em Finanças e Economia (MPE)",
        "bullets": [
            ("&#128177;", "Abordagem de mercados financeiros globais"),
            ("&#128202;", "Uso de modelos economicos internacionais"),
            ("&#127891;", "Possibilidade de dupla titulação internacional"),
        ],
        "apoio": "US Boston University | UK Queen Mary University of London",
    },
    "MPD": {
        "titulo": "Mestrado Profissional em Direito e Empreendimento (MPD)",
        "bullets": [
            ("&#127760;", "Interface com praticas juridicas internacionais"),
            ("&#128640;", "Inovação em contexto global"),
            ("&#9878;", "Analise comparada de regulação"),
        ],
        "apoio": "Disciplinas em inglês | Imersões internacionais | Instituições parceiras",
    },
    "DPD": {
        "titulo": "Doutorado Profissional em Direito e Empreendimento (DPD)",
        "bullets": [
            ("&#128218;", "Produção cientifica com inserção internacional"),
            ("&#127757;", "Pesquisa comparada entre sistemas juridicos"),
            ("&#9878;", "Discussão global sobre inovação e regulação"),
        ],
        "apoio": "Disciplinas em inglês | Imersões internacionais | Instituições parceiras",
    },
    "MPDNA": {
        "titulo": "Mestrado Profissional em Direito dos Negocios e Arbitragem (MPDNA)",
        "bullets": [
            ("&#127760;", "Enfase em arbitragem internacional"),
            ("&#128209;", "Contratos e disputas cross-border"),
            ("&#9878;", "Patricas alinhadas a padrões globais"),
        ],
        "apoio": "Parcerias internacionais | Intercambio | Networking",
    },
    "MGEI": {
        "titulo": "Mestrado Profissional em Gestão Empresarial - Intensivo (MGEI)",
        "bullets": [
            ("&#127757;", "Visão internacional de gestão empresarial"),
            ("&#128202;", "Casos de empresas globais"),
            ("&#129309;", "Interação com executivos de mercado"),
        ],
        "apoio": "Módulos internacionais | EMBA Consortium | Ambiente multicultural",
    },
    "DPAP": {
        "titulo": "Doutorado Profissional em Administração Pública (DPAP)",
        "bullets": [
            ("&#127760;", "Comparação internacional de modelos de gestão pública"),
            ("&#127963;", "Discussão de governança em contexto global"),
            ("&#128202;", "Análise de políticas públicas em diferentes países"),
        ],
        "apoio": "Experiência internacional | Cooperação acadêmica | Estudos comparados",
    },
    "MPAPN": {
        "titulo": "Mestrado Profissional em Administração Pública - Intensivo (MPAPN)",
        "bullets": [
            ("&#127757;", "Benchmark internacional em políticas públicas"),
            ("&#128200;", "Discussão de desafios globais contemporâneos"),
            ("&#127760;", "Referências internacionais de gestão pública"),
        ],
        "apoio": "FR Sciences Po | SG ESSEC | CA McGill | IT Bocconi",
    },
    "MADR": {
        "titulo": "Mestrado Acadêmico em Direito da Regulação (MADR)",
        "bullets": [
            ("&#127760;", "Análise comparada de modelos regulatórios"),
            ("&#9889;", "Discussão de setores em perspectiva global"),
            ("&#128218;", "Produção acadêmica com inserção internacional"),
        ],
        "apoio": "Law Schools Global League | Professores internacionais",
    },
    "DADR": {
        "titulo": "Doutorado Acadêmico em Direito da Regulação (DADR)",
        "bullets": [
            ("&#127757;", "Pesquisa com abordagem internacional comparada"),
            ("&#128218;", "Publicação em periódicos internacionais"),
            ("&#9878;", "Regulação em contexto global"),
        ],
        "apoio": "Law Schools Global League | Professores internacionais",
    },
    "MARJ": {
        "titulo": "Mestrado Acadêmico em Administração (MARJ)",
        "bullets": [
            ("&#127757;", "Integração com redes internacionais de pesquisa"),
            ("&#128218;", "Incentivo à publicação em journals internacionais"),
            ("&#9992;", "Participação em conferências acadêmicas globais"),
        ],
        "apoio": "Disciplinas em inglês",
    },
    "DARJ": {
        "titulo": "Doutorado Acadêmico em Administração (DARJ)",
        "bullets": [
            ("&#127760;", "Inserção em comunidades acadêmicas internacionais"),
            ("&#128218;", "Produção científica de alcance global"),
            ("&#129309;", "Cooperação com pesquisadores estrangeiros"),
        ],
        "apoio": "Disciplinas em inglês",
    },
    "MPGPP": {
        "titulo": "Mestrado Profissional em Gestão e Políticas Públicas (MPGPP)",
        "bullets": [
            ("&#127891;", "Possibilidade de dupla titulação"),
            ("&#127757;", "Experiência internacional estruturada"),
            ("&#129309;", "Integração com programas no exterior"),
        ],
        "apoio": "US Columbia University | IT Bocconi | UK IDS | US Georgetown University",
    },
}

INTERNACIONALIZACAO_ALIAS_SIGLA = {
    "MEXI": "MGEI",
    "MAPI": "MPAPN",
}

# ============================================================================
# ALIAS MAPPING
# ============================================================================
ALIAS_NOME = {
    "MEX": "Mestrado Profissional em Gestão Empresarial",
    "MEXI": "Mestrado Profissional em Gestão Empresarial - Intensivo",
    "MAP": "Mestrado Profissional em Administração Pública",
    "MAPI": "Mestrado Profissional em Administração Pública - Intensivo",
}

ALIAS_LINK = {
    "MEX": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/gestao-empresarial",
    "MEXI": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/gestao-empresarial-intensiva",
    "MAP": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/administracao-publica-turma-regular",
    "MAPI": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/rio-de-janeiro/administracao-publica-intensiva",
    "MPGI": "https://mestrado-doutorado.fgv.br/curso/mestrado-profissional/sao-paulo/gestao-internacional",
}

# ============================================================================
# UTILS & OPENAI
# ============================================================================

def configurar_openai() -> Optional[openai.OpenAI]:
    try:
        if not os.path.exists(CAMINHO_CHAVE_OPENAI):
            print(f"[ERRO] Chave OpenAI nao encontrada: {CAMINHO_CHAVE_OPENAI}")
            return None
        with open(CAMINHO_CHAVE_OPENAI, "r") as f:
            api_key = f.read().strip()
        client = openai.OpenAI(api_key=api_key)
        client.chat.completions.create(model="gpt-4", messages=[{"role":"user", "content":"teste"}], max_tokens=1)
        print("[OK] Cliente OpenAI configurado!")
        return client
    except Exception as e:
        print(f"[ERRO] Falha OpenAI: {e}")
        return None

def remover_acentos(texto: str) -> str:
    return unicodedata.normalize("NFKD", str(texto)).encode("ASCII", "ignore").decode("ASCII")

def corrigir_texto_utf8(texto: str) -> str:
    """Corrige artefatos comuns de mojibake para UTF-8 legível."""
    if not texto:
        return texto

    texto_corrigido = str(texto)

    def _score_mojibake(s: str) -> int:
        return (
            s.count("Ã")
            + s.count("Â")
            + s.count("â")
            + s.count("\ufffd")
        )

    # Tentativa de recodificação (ex.: "Visão" -> "Visão")
    if _score_mojibake(texto_corrigido) > 0:
        for _ in range(2):
            try:
                candidato = texto_corrigido.encode("latin1").decode("utf-8")
            except Exception:
                break
            if _score_mojibake(candidato) <= _score_mojibake(texto_corrigido):
                texto_corrigido = candidato
            else:
                break

    # Corrige pares UTF-8 interpretados como CP1252 (ex.: "Ã‡" -> "Ç", "Ãƒ" -> "Ã")
    for lead in (0xC2, 0xC3):
        for tail in range(0x80, 0xC0):
            try:
                errado = bytes([lead, tail]).decode("cp1252")
                certo = bytes([lead, tail]).decode("utf-8")
            except Exception:
                continue
            if errado in texto_corrigido:
                texto_corrigido = texto_corrigido.replace(errado, certo)

    substituicoes = {
        "\u00c3\u00a1": "á", "\u00c3\u00a2": "â", "\u00c3\u00a3": "ã", "\u00c3\u00a4": "ä", "\u00c3\u00a7": "ç",
        "\u00c3\u00a9": "é", "\u00c3\u00aa": "ê", "\u00c3\u00ad": "í", "\u00c3\u00b3": "ó", "\u00c3\u00b4": "ô",
        "\u00c3\u00b5": "õ", "\u00c3\u00b6": "ö", "\u00c3\u00ba": "ú", "\u00c3\u00bc": "ü",
        "\u00c3\u0081": "Á", "\u00c3\u0082": "Â", "\u00c3\u0083": "Ã", "\u00c3\u0084": "Ä", "\u00c3\u0087": "Ç",
        "\u00c3\u0089": "É", "\u00c3\u008a": "Ê", "\u00c3\u008d": "Í", "\u00c3\u0093": "Ó", "\u00c3\u0094": "Ô",
        "\u00c3\u0095": "Õ", "\u00c3\u0096": "Ö", "\u00c3\u009a": "Ú", "\u00c3\u009c": "Ü",
        "\u00e2\u20ac\u201c": "-", "\u00e2\u20ac\u201d": "-", "\u00e2\u20ac\u02dc": "~",
        "\u00e2\u20ac\u02dc": "~", "\u00e2\u20ac\u2018": "'", "\u00e2\u20ac\u2122": "'",
        "\u00e2\u20ac\u0153": "\"", "\u00e2\u20ac\ufffd": "\"", "\u00e2\u20ac\u00a6": "...",
        "\u00c2\u00a0": " ", "\u00c2": "",
        "\u00c3\u00a1": "á", "\u00c3\u00a2": "â", "\u00c3\u00a3": "ã", "\u00c3\u00a4": "ä", "\u00c3\u00a7": "ç",
        "\u00c3\u00a9": "é", "\u00c3\u00aa": "ê", "\u00c3\u00ad": "í", "\u00c3\u00b3": "ó", "\u00c3\u00b4": "ô",
        "\u00c3\u00b5": "õ", "\u00c3\u00b6": "ö", "\u00c3\u00ba": "ú", "\u00c3\u00bc": "ü",
        "ÃÁ": "Á", "ÃÂ": "Â", "ÃÃ": "Ã", "ÃÄ": "Ä", "ÃÇ": "Ç",
        "ÃÉ": "É", "ÃÊ": "Ê", "ÃÍ": "Í", "ÃÓ": "Ó", "ÃÔ": "Ô",
        "ÃÕ": "Õ", "ÃÖ": "Ö", "ÃÚ": "Ú", "ÃÜ": "Ü",
        "Ãƒ¡": "á", "Ãƒ¢": "â", "Ãƒ£": "ã", "Ãƒ¤": "ä", "Ãƒ§": "ç",
        "Ãƒ©": "é", "Ãƒª": "ê", "Ãƒ­": "í", "Ãƒ³": "ó", "Ãƒ´": "ô",
        "Ãƒµ": "õ", "Ãƒ¶": "ö", "Ãƒº": "ú", "Ãƒ¼": "ü",
        "Ãƒ": "Á", "Ãƒ‚": "Â", "Ãƒƒ": "Ã", "Ãƒ„": "Ä", "Ãƒ‡": "Ç",
        "Ãƒ‰": "É", "ÃƒŠ": "Ê", "Ãƒ": "Í", "Ãƒ“": "Ó", "Ãƒ”": "Ô",
        "Ãƒ•": "Õ", "Ãƒ–": "Ö", "Ãƒš": "Ú", "Ãƒœ": "Ü",
        "Ã‡": "Ç", "Ãƒ": "Ã", "Ã‚": "Â",
        "â€“": "-", "â€”": "-", "â€˜": "'", "â€™": "'", "â€œ": "\"", "â€": "\"", "â€¦": "...",
        "\u00c2 ": " ", "\u00c2": "",
    }

    for errado, certo in substituicoes.items():
        texto_corrigido = texto_corrigido.replace(errado, certo)

    return texto_corrigido

def _aplicar_destaque_navy(texto: str) -> str:
    return (
        f'<span style="color: {COR_AZUL_MARINHO}; font-weight:700; '
        f'font-family:inherit; font-size:inherit; line-height:inherit;">{texto}</span>'
    )

def _compilar_padrao_termo(termo: str) -> re.Pattern:
    """Compila regex com fronteira para evitar grifo dentro de outras palavras."""
    termo_escapado = re.escape(termo)
    return re.compile(rf"(?<![A-Za-z0-9\u00C0-\u00FF]){termo_escapado}(?![A-Za-z0-9\u00C0-\u00FF])", re.IGNORECASE)

def _aplicar_destaque_com_placeholders(texto: str, padroes: List[re.Pattern]) -> str:
    """Aplica destaque sem permitir sobreposicao/nesting de <strong>."""
    if not texto:
        return texto

    saida = texto
    placeholders: Dict[str, str] = {}
    contador = 0

    for padrao in padroes:
        def _repl(match: re.Match) -> str:
            nonlocal contador
            token = f"@@HL_{contador}@@"
            contador += 1
            placeholders[token] = _aplicar_destaque_navy(match.group(0))
            return token

        saida = padrao.sub(_repl, saida)

    for token, html_destaque in placeholders.items():
        saida = saida.replace(token, html_destaque)

    return saida

def _sentenca_menciona_investimento(sentenca: str) -> bool:
    s_norm = remover_acentos(sentenca).lower()
    if any(exp in s_norm for exp in EXPRESSOES_INVESTIMENTO):
        return True
    if re.search(r"r\$\s*\d", s_norm):
        return True
    if re.search(r"\b\d{1,3}(?:\.\d{3})*,\d{2}\b", s_norm):
        return True
    return False

def _sentenca_incompleta(sentenca: str) -> bool:
    """Detecta frases truncadas, incompletas ou mal formadas."""
    s = sentenca.strip()
    if not s:
        return True

    base = s.rstrip(".!?").strip()
    if not base:
        return True

    # Frase muito curta para ser valida (menos de 5 palavras)
    palavras = base.split()
    if len(palavras) < 4:
        return True

    base_norm = _norm(base)

    # Padrao: termina com "e <numero>" (frase cortada no meio de enumeracao)
    if re.search(r"\be\s+\d{1,4}$", base_norm):
        return True
    if re.search(r"\b(?:credito|creditos)\s+na\s+fase\s+curricular\s+e\s+\d{1,4}$", base_norm):
        return True

    # Verifica se a ultima palavra indica frase truncada
    ultima = base_norm.split()[-1] if base_norm.split() else ""
    if ultima in PALAVRAS_FIM_INCOMPLETO:
        return True

    # Padrao: termina com artigo + sigla curta (ex: "o CBR", "a FGV")
    if re.search(r"\b(?:o|a|os|as|do|da|dos|das|no|na|nos|nas)\s+[A-Z]{2,5}$", base):
        # Verifica se a frase realmente nao tem verbo apos a sigla (truncamento)
        if len(palavras) < 6:
            return True

    # Padrao: termina com virgula antes do ponto (ex: "algo, algo,.")
    if base.endswith(","):
        return True

    # Padrao: termina com dois-pontos (frase introdutoria sem conteudo)
    if base.endswith(":"):
        return True

    return False

def _aplicar_regras_editoriais_texto(texto: str, curso: dict) -> str:
    texto_limpo = corrigir_texto_utf8(texto or "")
    texto_limpo = re.sub(
        r"(?i)nota\s+m[aá]xima\s+na\s+CAPES\s+e\s+no\s+MEC",
        "nota máxima na CAPES",
        texto_limpo,
    )
    texto_limpo = re.sub(
        r"(?i)nota\s+maxima\s+na\s+CAPES\s+e\s+no\s+MEC",
        "nota máxima na CAPES",
        texto_limpo,
    )
    texto_limpo = re.sub(r"(?i)\bCAPES\s+e\s+no\s+MEC\b", "CAPES", texto_limpo)
    texto_limpo = re.sub(r"(?i)\bCAPES\s+e\s+MEC\b", "CAPES", texto_limpo)

    sigla = str(curso.get("sigla", "") or "").strip().upper()
    nome_curso = str(curso.get("nome", "") or "").strip()
    if sigla and nome_curso:
        texto_limpo = re.sub(rf"(?i)\b{re.escape(sigla)}\b", nome_curso, texto_limpo)

    # Regras especificas pedidas pelo time de conteudo.
    if sigla == "MPGI" and nome_curso:
        texto_limpo = re.sub(r"(?i)\bMPGI\b", nome_curso, texto_limpo)
    if sigla in ["MPAPN", "MAPI"]:
        texto_limpo = re.sub(r"(?i)\bo\s+MAP(I)?\b", "o programa", texto_limpo)
        texto_limpo = re.sub(r"(?i)\bo\s+MPAP(N)?\b", "o programa", texto_limpo)
        texto_limpo = re.sub(r"(?i)\bMAP(I)?\b", "programa", texto_limpo)
        texto_limpo = re.sub(r"(?i)\bMPAP(N)?\b", "programa", texto_limpo)

    texto_limpo = re.sub(r"(?i)\bEPPGE\b", "EPPG", texto_limpo)

    # Substituições de conteúdo: frases muito óbvias ou incorretas
    texto_limpo = re.sub(
        r"(?i)(possuem|têm|possuindo|com)\s+doutorado\s+e\s+mestrado",
        r"\1 alto nível acadêmico",
        texto_limpo,
    )
    texto_limpo = re.sub(
        r"(?i)engajamento\s+internacional",
        "integração internacional",
        texto_limpo,
    )

    return texto_limpo


# ============================================================================
# REVISÃO DE QUALIDADE TEXTUAL (Gate de Validação)
# ============================================================================

# Mapa de correções de acentuação para palavras comuns em português
_CORRECOES_ACENTOS = {
    "formacao": "formação", "formacoes": "formações",
    "unico": "único", "unica": "única", "unicos": "únicos",
    "academico": "acadêmico", "academica": "acadêmica",
    "academicos": "acadêmicos", "academicas": "acadêmicas",
    "pratica": "prática", "praticas": "práticas", "pratico": "prático",
    "experiencia": "experiência", "experiencias": "experiências",
    "excelencia": "excelência",
    "competencia": "competência", "competencias": "competências",
    "profissao": "profissão",
    "administracao": "administração",
    "gestao": "gestão",
    "educacao": "educação",
    "regulacao": "regulação",
    "atuacao": "atuação",
    "avaliacao": "avaliação",
    "aplicacao": "aplicação", "aplicacoes": "aplicações",
    "internacionalizacao": "internacionalização",
    "inovacao": "inovação",
    "informacao": "informação", "informacoes": "informações",
    "producao": "produção",
    "investigacao": "investigação",
    "comunicacao": "comunicação",
    "organizacao": "organização", "organizacoes": "organizações",
    "resolucao": "resolução",
    "decisao": "decisão", "decisoes": "decisões",
    "conclusao": "conclusão",
    "visao": "visão",
    "evolucao": "evolução",
    "conexao": "conexão", "conexoes": "conexões",
    "solucao": "solução", "solucoes": "soluções",
    "condicao": "condição", "condicoes": "condições",
    "construcao": "construção",
    "relacao": "relação", "relacoes": "relações",
    "interacao": "interação",
    "inscricao": "inscrição",
    "participacao": "participação",
    "preparacao": "preparação",
    "transformacao": "transformação",
    "colaboracao": "colaboração",
    "contribuicao": "contribuição",
    "combinacao": "combinação",
    "integracao": "integração",
    "dedicacao": "dedicação",
    "especializacao": "especialização",
    "qualificacao": "qualificação",
    "orientacao": "orientação",
    "negociacao": "negociação",
    "publicacao": "publicação", "publicacoes": "publicações",
    "metodologia": "metodologia",
    "estrategia": "estratégia", "estrategias": "estratégias",
    "estrategico": "estratégico", "estrategica": "estratégica",
    "conteudo": "conteúdo", "conteudos": "conteúdos",
    "repertorio": "repertório",
    "equilibrio": "equilíbrio",
    "curriculo": "currículo",
    "curricular": "curricular",
    "numero": "número", "numeros": "números",
    "modulo": "módulo", "modulos": "módulos",
    "metodo": "método", "metodos": "métodos",
    "titulo": "título", "titulos": "títulos",
    "credito": "crédito", "creditos": "créditos",
    "horario": "horário", "horarios": "horários",
    "necessario": "necessário", "necessaria": "necessária",
    "proprio": "próprio", "propria": "própria",
    "serio": "sério", "seria": "séria",
    "proximo": "próximo", "proxima": "próxima",
    "solido": "sólido", "solida": "sólida",
    "valido": "válido", "valida": "válida",
    "especifico": "específico", "especifica": "específica",
    "teorico": "teórico", "teorica": "teórica",
    "tecnico": "técnico", "tecnica": "técnica",
    "ciencia": "ciência", "ciencias": "ciências",
    "politica": "política", "politicas": "políticas",
    "publica": "pública", "publicas": "públicas", "publico": "público",
    "financas": "finanças",
    "financeiro": "financeiro",
    "area": "área", "areas": "áreas",
    "tambem": "também",
    "alem": "além",
    "porem": "porém",
    "atraves": "através",
    "analise": "análise", "analises": "análises",
    "voce": "você",
    "ate": "até",
    "pos-graduacao": "pós-graduação",
    "pre-requisito": "pré-requisito",
    "alunos": "alunos",
    "docencia": "docência",
    "referencia": "referência", "referencias": "referências",
    "tendencia": "tendência", "tendencias": "tendências",
    "influencia": "influência",
    "eficiencia": "eficiência",
    "frequencia": "frequência",
    "abrangencia": "abrangência",
    "carater": "caráter",
    "saude": "saúde",
    "juridico": "jurídico", "juridica": "jurídica",
    "arbitragem": "arbitragem",
    "negocio": "negócio", "negocios": "negócios",
    "comercio": "comércio",
    "equilibrio": "equilíbrio",
}


def _corrigir_acentos_texto(texto: str) -> str:
    """Corrige palavras comuns que estão sem acentuação no texto."""
    if not texto:
        return texto

    resultado = texto
    for errado, certo in _CORRECOES_ACENTOS.items():
        # Regex com fronteira de palavra para não alterar partes de palavras maiores
        padrao = re.compile(rf"\b{re.escape(errado)}\b", re.IGNORECASE)
        def _repl_acento(match):
            original = match.group(0)
            # Preservar capitalização original
            if original[0].isupper():
                return certo[0].upper() + certo[1:]
            return certo
        resultado = padrao.sub(_repl_acento, resultado)

    return resultado


def _revisar_qualidade_textual(texto_ia: str, curso: dict, tema_display: str) -> str:
    """Revisão final de qualidade: corrige acentuação e remove frases incompletas.
    
    Esta função atua como gate de validação ANTES do texto ser passado para
    a renderização HTML. Se encontrar problemas graves, reconstrói o texto.
    """
    if not texto_ia or "<em>" in texto_ia:
        return texto_ia  # Não mexer em textos N/A
    if texto_ia.startswith("__LPES__"):
        return texto_ia  # Formato estruturado de linhas de pesquisa — não processar

    nome_curso = curso.get("nome", "programa")
    escola = curso.get("escola", "FGV")

    # 1. Corrigir acentuação de palavras comuns
    texto_corrigido = _corrigir_acentos_texto(texto_ia)

    # 2. Extrair as partes (parágrafos) e validar cada sentença
    if "__PARAGRAFO_BREAK__" in texto_corrigido:
        partes_brutas = [p.strip() for p in texto_corrigido.split("__PARAGRAFO_BREAK__") if p.strip()]
    else:
        partes_brutas = [texto_corrigido.strip()]

    sentencas_validas = []
    sentencas_rejeitadas = []

    for parte in partes_brutas:
        frases = [s.strip() for s in re.split(r"(?<=[.!?])\s+", parte) if s.strip()]
        for frase in frases:
            frase_limpa = frase.strip(" ,;:")
            if not frase_limpa:
                continue
            if frase_limpa[-1] not in ".!?":
                frase_limpa += "."

            if _sentenca_incompleta(frase_limpa):
                sentencas_rejeitadas.append(frase_limpa)
                print(f"      [REVISÃO] Frase incompleta removida: \"{frase_limpa[:60]}...\"")
                continue

            if _sentenca_menciona_investimento(frase_limpa):
                sentencas_rejeitadas.append(frase_limpa)
                print(f"      [REVISÃO] Frase com investimento removida: \"{frase_limpa[:60]}...\"")
                continue

            sentencas_validas.append(frase_limpa)

    # 3. Se temos frases suficientes, reconstruir
    if len(sentencas_validas) >= 6:
        p1 = " ".join(sentencas_validas[:3])
        p2 = " ".join(sentencas_validas[3:6])
        resultado = f"__PARAGRAFO_BREAK__{p1}__PARAGRAFO_BREAK__{p2}"
    elif sentencas_rejeitadas:
        # Se perdemos frases, reconstruir via forcar_dois_paragrafos
        texto_recomposto = " ".join(sentencas_validas)
        resultado = forcar_dois_paragrafos_tres_frases(texto_recomposto, curso, tema_display)
        # Aplicar acentuação também no resultado reconstruído
        resultado = _corrigir_acentos_texto(resultado)
        print(f"      [REVISÃO] Texto reconstruído: {len(sentencas_rejeitadas)} frases descartadas.")
    else:
        resultado = texto_corrigido

    if sentencas_rejeitadas:
        print(f"      [REVISÃO CONCLUÍDA] {len(sentencas_rejeitadas)} frase(s) problemática(s) corrigida(s).")
    
    return resultado


def destacar_termos_importantes(texto: str, curso: dict) -> str:
    """Aplica negrito navy SOMENTE em termos-chave. Remove todo bold da IA primeiro."""
    if not texto:
        return texto

    # 1. Apagar qualquer bold que a IA inseriu (evita paragrafos inteiros em negrito)
    texto_saida = re.sub(r'(?i)</?strong[^>]*>', '', texto)
    texto_saida = re.sub(r'(?i)</?b(\s[^>]*)?>', '', texto_saida)

    # 2. Regras editoriais (sigla -> nome, CAPES/MEC etc.)
    texto_saida = _aplicar_regras_editoriais_texto(texto_saida, curso)

    # 3. Termos que recebem destaque navy
    termos_base = [curso.get('nome', ''), curso.get('escola', '')]
    termos_base.extend(TERMOS_DESTAQUE_FIXOS)
    termos_base.extend(['double degree', 'dual degree', 'global immersion',
                         'international module', 'study trip', 'summer school', 'visiting scholar'])

    termos: List[str] = []
    vistos = set()
    for termo in termos_base:
        termo_limpo = str(termo or '').strip()
        if not termo_limpo:
            continue
        for candidato in [termo_limpo, remover_acentos(termo_limpo)]:
            chave = candidato.lower()
            if candidato and chave not in vistos:
                vistos.add(chave)
                termos.append(candidato)

    termos.sort(key=len, reverse=True)
    padroes: List[re.Pattern] = [_compilar_padrao_termo(t) for t in termos]

    # Metodologias por nome completo
    padroes.append(re.compile(
        r'(?i)\b(Case\s+Method|SNOC|Design\s+Thinking|Problem[-\s]Based\s+Learning'
        r'|Learning\s+by\s+Doing|Blended\s+Learning)\b'
    ))
    # Universidades estrangeiras: padrao 'Words University' ou 'Words School'
    padroes.append(re.compile(r'\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){1,4}\s+University)\b'))
    padroes.append(re.compile(r'\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){1,4}\s+(?:School|Institute|Institut|College))\b'))

    # 4. Aplicar destaques apenas nos termos da whitelist
    texto_saida = _aplicar_destaque_com_placeholders(texto_saida, padroes)
    return texto_saida

def corrigir_carga_horaria_mpgc(sigla: str, texto_site: str) -> str:
    """Forca a carga horaria correta de 450h somente para MPGC."""
    if not texto_site or not sigla:
        return texto_site
    if sigla.upper() != "MPGC":
        return texto_site

    ajustes = [
        (r"(?i)\bcarga\s*hor[áa]ria\s*de\s*490\s*horas\b", "carga horária de 450 horas"),
        (r"(?i)\b490\s*horas\b", "450 horas"),
        (r"(?i)\b490\s*h\b", "450 horas"),
        (r"(?i)\b490h\b", "450 horas"),
    ]
    texto_corrigido = texto_site
    for padrao, substituto in ajustes:
        texto_corrigido = re.sub(padrao, substituto, texto_corrigido)
    return texto_corrigido

def remover_linhas_de_atuacao_mpgc(texto_site: str) -> str:
    """Remove trechos que descrevem linhas de atuacao para manter foco no MPGC geral."""
    if not texto_site:
        return texto_site

    termos_bloqueados = [
        "conheca as oito linhas de atuacao",
        "gestao da saude",
        "gestao de supply chain",
        "gestao de pessoas",
        "gestao de marketing",
        "tecnologia da informacao",
        "financas e controladoria",
        "sustentabilidade",
        "inovacao corporativa",
        "inscreva-se",
    ]

    linhas_filtradas = []
    for linha in texto_site.splitlines():
        linha_limpa = linha.strip()
        if not linha_limpa:
            continue
        linha_norm = remover_acentos(linha_limpa).lower()
        if any(termo in linha_norm for termo in termos_bloqueados):
            continue
        linhas_filtradas.append(linha_limpa)

    return "\n".join(linhas_filtradas)

def filtrar_texto_por_tema(texto_site: str, tema_display: str) -> str:
    """Seleciona os trechos mais aderentes ao tema do email."""
    if not texto_site:
        return ""

    tema = _norm(tema_display)
    linhas = [l.strip() for l in texto_site.splitlines() if len(l.strip()) > 30]
    if not linhas:
        return texto_site

    if "diferenciais" in tema:
        chaves = ["diferencial", "excelencia", "reconhecimento", "impacto", "mercado", "network", "metodologia"]
    elif "flexibilidade" in tema:
        chaves = ["flexibilidade", "hibrid", "online", "presencial", "modular", "horario", "intensiv", "snoc"]
    elif "grade" in tema:
        chaves = ["grade", "curricular", "disciplina", "estrutura", "conteudo", "modulo", "ementa"]
    elif "encantamento" in tema:
        chaves = ["experiencia", "jornada", "beneficio", "transform", "carreira", "resultado", "impacto"]
    elif "internacional" in tema:
        chaves = ["internacional", "dupla", "parceir", "exchange", "intercambio", "global", "imersa"]
    elif "corpo" in tema and "docente" in tema:
        chaves = ["docente", "professor", "coordenador", "academico", "mercado", "experiencia"]
    elif "linhas" in tema and "pesquisa" in tema:
        chaves = ["linha", "pesquisa", "tema", "projeto", "investig", "area"]
    elif "video" in tema:
        chaves = ["programa", "curso", "formacao", "carreira", "diferencial", "experiencia", "aluno"]
    else:
        chaves = []

    if not chaves:
        return "\n".join(linhas[:120])

    selecionadas: List[str] = []
    for linha in linhas:
        lnorm = _norm(linha)
        if any(ch in lnorm for ch in chaves):
            selecionadas.append(linha)

    if len(selecionadas) < 18:
        for linha in linhas:
            if linha not in selecionadas:
                selecionadas.append(linha)
            if len(selecionadas) >= 18:
                break

    return "\n".join(selecionadas[:120])

def forcar_dois_paragrafos_tres_frases(conteudo: str, curso: dict, tema_display: str, frase_final: str = "") -> str:
    """Normaliza para exatamente 2 paragrafos, cada um com 3 frases completas.
    Retorna os dois paragrafos separados por PARAGRAFO_SEP para renderização HTML posterior.
    """
    nome_curso = curso.get("nome", "programa")
    escola = curso.get("escola", "FGV")

    texto = _aplicar_regras_editoriais_texto((conteudo or "").strip(), curso)
    if "```html" in texto:
        texto = texto.replace("```html", "").replace("```", "").strip()
    elif "```" in texto:
        texto = texto.replace("```", "").strip()

    # Remove saudações iniciais e tags de parágrafo HTML
    texto = re.sub(r"(?i)^\s*(Ol[aá]|Caro|Prezado|Querido|Prezada)[^,]*,?\s*(<br\s*/?>)*\s*", "", texto).strip()
    texto = re.sub(r"^\s*%%Nome%%\s*,?\s*(<br\s*/?>)*\s*", "", texto).strip().lstrip(",").strip()
    # Remove qualquer <strong>/<b> que a IA possa ter inserido antes de dividir em sentenças
    texto = re.sub(r'(?i)</?strong[^>]*>', '', texto)
    texto = re.sub(r'(?i)</?b(?:\s[^>]*)?>', '', texto)
    texto = re.sub(r"(?i)</?p[^>]*>", "", texto)
    texto = re.sub(r"\s*[\u2012\u2013\u2014\u2015]\s*", ". ", texto)
    texto = texto.replace("<br/>", "<br>").replace("<br />", "<br>")
    texto = texto.replace("\r", " ").replace("\n", " ")
    texto = re.sub(r"(<br>\s*)+", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()

    sentencas_brutas = [s.strip() for s in re.split(r"(?<=[.!?])\s+", texto) if s.strip()]
    sentencas: List[str] = []
    for sentenca in sentencas_brutas:
        sentenca_limpa = sentenca.strip(" ,;:")
        if not sentenca_limpa:
            continue
        if sentenca_limpa[-1] not in ".!?":
            sentenca_limpa += "."
        if _sentenca_menciona_investimento(sentenca_limpa):
            continue
        if _sentenca_incompleta(sentenca_limpa):
            continue
        sentencas.append(sentenca_limpa)

    fallbacks = [
        f"O {nome_curso} da {escola} aborda {tema_display.lower()} com foco prático e aplicado.",
        "O curso combina consistência acadêmica com uso direto no contexto profissional.",
        "A proposta entrega clareza de percurso e desenvolvimento para decisões mais estratégicas.",
        "A estrutura foi desenhada para evolução profissional com objetividade.",
        "O conteúdo destaca pontos centrais para apoiar sua escolha de formação.",
        "A jornada acadêmica conecta aprofundamento técnico e resultado na prática.",
    ]

    if frase_final:
        frase_final = _aplicar_regras_editoriais_texto(frase_final, curso)
        alvo_norm = remover_acentos(frase_final.rstrip(".")).lower()
        sentencas = [s for s in sentencas if alvo_norm not in remover_acentos(s).lower()]

    while len(sentencas) < 6:
        sentencas.append(fallbacks[len(sentencas) % len(fallbacks)])

    resultado = sentencas[:6]
    if frase_final:
        frase_final_limpa = frase_final.strip()
        if frase_final_limpa and frase_final_limpa[-1] not in ".!?":
            frase_final_limpa += "."
        resultado[-1] = frase_final_limpa

    resultado_final: List[str] = []
    for frase in resultado:
        frase_limpa = frase.strip()
        if not frase_limpa:
            continue
        if frase_limpa[-1] not in ".!?":
            frase_limpa += "."
        resultado_final.append(frase_limpa)

    while len(resultado_final) < 6:
        fallback = fallbacks[len(resultado_final) % len(fallbacks)]
        resultado_final.append(fallback if fallback[-1] in ".!?" else f"{fallback}.")

    # Retorna os dois parágrafos separados pelo separador de parágrafo
    # A renderização HTML (tags <p>) é feita em injetar_novo_html()
    p1 = " ".join(resultado_final[:3])
    p2 = " ".join(resultado_final[3:6])
    return f"__PARAGRAFO_BREAK__{p1}__PARAGRAFO_BREAK__{p2}"

def gerar_titulo_html(curso: dict, tema_slug: str, tema_display: str, nivel_cadastrado: bool = False) -> str:
    """Gera títulos mais elaborados por tema, com acentuação correta."""
    nome_curso = curso.get("nome", "programa")
    if nivel_cadastrado:
        titulos = {
            "diferenciais": f"Por que o {nome_curso} é a escolha certa para finalizar sua inscrição?",
            "flexibilidade": f"Flexibilidade que se adapta ao seu ritmo: finalize sua inscrição no {nome_curso}",
            "grade-curricular": f"Tudo o que você vai aprender no {nome_curso}: finalize sua inscrição",
            "encantamento": f"Falta só um passo: garanta sua vaga no {nome_curso}",
            "internacionalizacao": f"Oportunidades internacionais que esperam por você no {nome_curso}",
            "corpo-docente": f"Aprenda com os melhores e garanta sua vaga no {nome_curso}",
            "linhas-pesquisa": f"Sua linha de pesquisa no {nome_curso} está esperando por você",
            "video": f"Fique por dentro da visão de quem faz o {nome_curso} em nosso vídeo institucional",
        }
    else:
        titulos = {
            "diferenciais": f"O que torna o {nome_curso} único para sua carreira?",
            "flexibilidade": f"Flexibilidade real para evoluir no {nome_curso}",
            "grade-curricular": f"Como a grade do {nome_curso} impulsiona sua formação?",
            "encantamento": f"Por que o {nome_curso} pode ser seu próximo grande passo",
            "internacionalizacao": f"Visão global: oportunidades internacionais no {nome_curso}",
            "corpo-docente": f"Aprenda com um corpo docente de excelência no {nome_curso}",
            "linhas-pesquisa": f"Explore linhas de pesquisa alinhadas ao seu objetivo no {nome_curso}",
            "video": f"Conheça o {nome_curso} em nosso vídeo institucional",
        }
    return titulos.get(tema_slug, f"Conheça mais sobre {tema_display} no {nome_curso}")

# ============================================================================
# WEB SCRAPER & EXCEL READER
# ============================================================================
cache_sites = {}
cache_excel = {}
cursos_from_excel = []  # Carregado dinamicamente do Excel — fonte unica de verdade

def _norm(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ASCII", "ignore").decode("ASCII").lower()

def eh_linha_mpgc(sigla: str, nome_programa: str) -> bool:
    """Identifica desdobramentos por linha de atuacao do MPGC."""
    if not sigla or not nome_programa:
        return False
    if sigla.upper() == "MPGC":
        return False
    return "gestao para a competitividade -" in _norm(nome_programa)

def load_excel_db():
    """Carrega todos os cursos da planilha como fonte unica de verdade."""
    global cache_excel, cursos_from_excel
    if cache_excel:
        return
    print(f"[INFO] Carregando a planilha: {PLANILHA}")
    try:
        df = pd.read_excel(PLANILHA, sheet_name=ABA_PROGRAMAS)
    except Exception as e:
        print(f"[ERRO] Falha ao ler {PLANILHA}: {e}")
        return

    col_sigla  = next((c for c in df.columns if _norm(c) == "sigla" or "sigla" in _norm(c)), None)
    col_nome   = next((c for c in df.columns if "nome do programa" in _norm(c)), None)
    col_escola = next((c for c in df.columns if _norm(c) == "escola"), None)
    col_link   = next((c for c in df.columns if "link da pagina" in _norm(c)), None)
    col_insc   = next((c for c in df.columns if "inscri" in _norm(c) and "link" in _norm(c)), None)
    col_video  = next((c for c in df.columns if "video" in _norm(c)), None)
    col_thumb  = next((c for c in df.columns if "thumb" in _norm(c)), None)
    print(f"[INFO] Colunas -> sigla={col_sigla!r}, nome={col_nome!r}, escola={col_escola!r}, link={col_link!r}, insc={col_insc!r}, video={col_video!r}, thumb={col_thumb!r}")

    # Fonte prioritaria de video: aba "Videos/Videos" por sigla.
    videos_por_sigla: Dict[str, str] = {}
    try:
        excel = pd.ExcelFile(PLANILHA)
        aba_videos = next(
            (s for s in excel.sheet_names if _norm(s) == _norm(ABA_VIDEOS) or _norm(s) == "videos" or "video" in _norm(s)),
            None,
        )
        if aba_videos:
            df_videos = pd.read_excel(PLANILHA, sheet_name=aba_videos)
            col_sigla_v = next((c for c in df_videos.columns if _norm(c) == "sigla" or "sigla" in _norm(c)), None)
            col_link_v = next((c for c in df_videos.columns if _norm(c) == "link" or "link" in _norm(c)), None)
            col_tipo_v = next((c for c in df_videos.columns if "tipo" in _norm(c)), None)
            print(f"[INFO] Aba videos='{aba_videos}' -> sigla={col_sigla_v!r}, link={col_link_v!r}, tipo={col_tipo_v!r}")

            if col_sigla_v and col_link_v:
                prioridade_por_sigla: Dict[str, int] = {}
                for _, row_v in df_videos.iterrows():
                    sigla_v = str(row_v[col_sigla_v] if col_sigla_v else "").strip().upper()
                    if not sigla_v or sigla_v == "NAN":
                        continue

                    link_v = corrigir_texto_utf8(str(row_v[col_link_v] if col_link_v else "").strip())
                    if not link_v or link_v.lower() == "nan":
                        continue
                    if not link_v.startswith("http"):
                        link_v = "https://" + link_v.lstrip("/")

                    tipo_v = _norm(str(row_v[col_tipo_v] if col_tipo_v else ""))
                    prioridade = 2
                    if "video sobre o programa" in tipo_v:
                        prioridade = 0
                    elif "video sobre a escola" in tipo_v:
                        prioridade = 1

                    atual = prioridade_por_sigla.get(sigla_v)
                    if atual is None or prioridade < atual:
                        prioridade_por_sigla[sigla_v] = prioridade
                        videos_por_sigla[sigla_v] = link_v

                print(f"[INFO] Links de video mapeados por sigla na aba de videos: {len(videos_por_sigla)}")
        else:
            print("[AVISO] Aba de videos nao encontrada. Mantendo fonte de video da aba Programas.")
    except Exception as e:
        print(f"[AVISO] Falha ao carregar aba de videos: {e}")

    seen_siglas = set()
    for _, row in df.iterrows():
        sigla_raw = str(row[col_sigla] if col_sigla else "").strip().upper()
        if not sigla_raw or sigla_raw == "NAN" or sigla_raw in seen_siglas:
            continue
        seen_siglas.add(sigla_raw)

        nome   = str(row[col_nome]   if col_nome   else "").strip()
        if nome   == "nan": nome   = ""
        nome = corrigir_texto_utf8(nome)

        if eh_linha_mpgc(sigla_raw, nome):
            print(f"[SKIP] {sigla_raw} ignorado (linha de atuacao do MPGC).")
            continue

        escola = str(row[col_escola] if col_escola else "").strip()
        if escola == "nan": escola = ""
        escola = corrigir_texto_utf8(escola)
        tipo   = "academico" if "acad" in nome.lower() else "profissional"

        link = str(row[col_link] if col_link else "")
        if link == "nan":
            link = ""
        link = corrigir_texto_utf8(link)

        link_inscricao = str(row[col_insc] if col_insc else "")
        if link_inscricao == "nan":
            link_inscricao = ""
        link_inscricao = corrigir_texto_utf8(link_inscricao)
        if link_inscricao and not link_inscricao.startswith("http"):
            link_inscricao = "https://" + link_inscricao

        vid = str(row[col_video] if col_video else "")
        if vid == "nan":
            vid = ""
        vid = corrigir_texto_utf8(vid)
        if vid and not vid.startswith("http"):
            vid = "https://" + vid.lstrip("/")

        thumb = str(row[col_thumb] if col_thumb else "")
        if thumb == "nan":
            thumb = ""
        thumb = corrigir_texto_utf8(thumb)
        if thumb and not thumb.startswith("http"):
            thumb = "https://" + thumb.lstrip("/")

        # Regra: o link do tema video vem preferencialmente da aba "Vídeos", por SIGLA.
        # Se a sigla não estiver na aba de vídeos, mantém o valor da aba Programas.
        if sigla_raw in videos_por_sigla:
            vid = videos_por_sigla[sigla_raw]

        # Fallback de thumbnail: se não houver thumb específico mas houver vídeo,
        # usa o thumb genérico para garantir que o bloco de vídeo seja renderizado.
        if vid and not thumb:
            thumb = THUMB_GENERICO
        
        # Override values for missing ones based on Alias
        if not link:
            link = ALIAS_LINK.get(sigla_raw, "")
        if not nome:
            nome = ALIAS_NOME.get(sigla_raw, "")

        cache_excel[sigla_raw] = {
            "nome": nome, "escola": escola, "tipo": tipo,
            "link_curso": link, "link_inscricao": link_inscricao,
            "url_video": vid, "url_thumb": thumb,
        }
        if nome:  # ignora linhas sem nome de programa
            cursos_from_excel.append({"sigla": sigla_raw, "nome": nome, "escola": escola, "tipo": tipo})

    print(f"[OK] Planilha carregada: {len(cursos_from_excel)} cursos prontos para processamento.")

def fetch_course_page(url: str) -> str:
    """Extrai conteudo textual bruto do curso para injetar no cerebro da I.A.
    Implementa retry com backoff exponencial e fallback HTTP para sites FGV
    que apresentam problemas de SSL ou DNS interno.
    """
    if not url or url.lower() == "nan" or "http" not in url:
        return ""
    if url in cache_sites:
        return cache_sites[url]

    print(f"    [SCRAPER] Baixando pagina oficial: {url} ...")

    MAX_TENTATIVAS = 3
    BACKOFF = [1, 3, 6]  # segundos entre tentativas

    for attempt in range(MAX_TENTATIVAS):
        try:
            resp = _http_session.get(url, timeout=25, allow_redirects=True)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.content, "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "header",
                                  "aside", "form", "button", "iframe", "noscript"]):
                    tag.extract()
                text = soup.get_text(separator="\n", strip=True)
                lines = [l.strip() for l in text.splitlines() if len(l.strip()) > 30]
                clean_text = "\n".join(lines[:300])
                print(f"    [SCRAPER OK] {len(clean_text)} chars extraidos de {url}.")
                cache_sites[url] = clean_text
                return clean_text
            else:
                print(f"    [SCRAPER] Status {resp.status_code} para {url}")
        except Exception as e:
            erro_str = str(e)
            print(f"    [ERRO SCRAPER tentativa {attempt + 1}] {erro_str[:120]}")

            # Diagnostico de problema de DNS interno
            if "timed out" in erro_str.lower() or "timeout" in erro_str.lower():
                if attempt == 0:
                    print(f"    [DNS CHECK] Verificando se ha problema de DNS interno...")
                    try:
                        ip_local = socket.gethostbyname(
                            url.split("/")[2] if "/" in url else url
                        )
                        if _ip_e_interno(ip_local):
                            print(f"    [DNS AVISO] IP interno detectado: {ip_local}. "
                                  f"Aguardando patch automatico de DNS ativar...")
                    except Exception:
                        pass

            if attempt < MAX_TENTATIVAS - 1:
                time.sleep(BACKOFF[attempt])

    cache_sites[url] = ""
    return ""

def _gerar_conteudo_diferenciais(client, curso: dict, texto_tema: str) -> str:
    """Gera 4 blocos de diferenciais com label dinâmico gerado pela IA."""
    nome_curso = curso["nome"]
    escola = curso["escola"]
    tipo_curso = curso.get("tipo", "profissional")
    foco = (
        "pesquisa científica, produção acadêmica, rigor metodológico e carreira acadêmica"
        if tipo_curso == "academico"
        else "carreira profissional, mercado, liderança e desenvolvimento executivo"
    )

    sys_prompt = f"""Você é um redator de e-mail marketing da FGV.
Retorne EXATAMENTE no formato abaixo, sem texto adicional fora do formato.

Formato obrigatório:
INTRO: [1 a 2 frases de abertura apresentando o programa, destacando o que o torna especial. Máximo 50 palavras.]

DIFERENCIAL: [título curto de 1 a 3 palavras em português, sem artigos]
TEXTO: [1 frase completa e específica sobre este diferencial, com sujeito, verbo e predicado]

DIFERENCIAL: [título]
TEXTO: [frase]

DIFERENCIAL: [título]
TEXTO: [frase]

DIFERENCIAL: [título]
TEXTO: [frase]

Regras:
1. Deve haver exatamente 1 linha INTRO e 4 blocos DIFERENCIAL/TEXTO.
2. Os 4 títulos (DIFERENCIAL) devem ser DISTINTOS entre si e derivados do conteúdo real do programa.
3. Cada TEXTO deve ter exatamente 1 frase completa (25 a 45 palavras).
4. NUNCA use os rótulos fixos: Reconhecimento, Internacional, Pesquisa, Formação. Crie títulos que reflitam o conteúdo real.
5. Use EXCLUSIVAMENTE fatos do conteúdo oficial fornecido. Não invente dados.
6. Foco em: {foco}.
7. JAMAIS cite investimento, mensalidade, preço ou valor do curso.
8. JAMAIS use a sigla do curso; use sempre o nome completo.
9. NÃO USE NENHUMA TAG HTML.
10. PROIBIÇÃO ABSOLUTA DE DADOS QUANTITATIVOS: NÃO cite números exatos (quantidade de disciplinas, carga horária, meses de duração, frequências precisas como '10 horas' ou '4 semestres'). Use frases qualitativas e focadas nos benefícios.
11. ESCREVA EM PORTUGUÊS CORRETO COM TODOS OS ACENTOS E CEDILHAS."""

    prompt = f"""Gere o parágrafo de abertura e os 4 diferenciais do programa abaixo.

Programa: {nome_curso} ({escola})

=== CONTEÚDO OFICIAL DO SITE (USE APENAS ISTO) ===
{texto_tema}"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=700,
        )
        raw = resp.choices[0].message.content.strip()
        # Validar que veio INTRO + pelo menos 1 par DIFERENCIAL/TEXTO
        if "DIFERENCIAL:" in raw and "TEXTO:" in raw:
            return "__DIFERENCIAIS__" + raw
        # Fallback: retornar como texto normal para o renderer padrão
        return raw
    except Exception as e:
        print(f"    [ERRO IA DIFERENCIAIS]: {e}")
        return ""


def _gerar_conteudo_flexibilidade(client, curso: dict, texto_tema: str) -> str:
    nome_curso = curso["nome"]
    escola = curso["escola"]
    sys_prompt = f"""Você é um redator de e-mail marketing da FGV.
Formato obrigatório de resposta (retorne EXATAMENTE neste formato, sem nada antes):
TOPICO: [título curto de 1 a 4 palavras, sem caracteres especiais]
TEXTO: [1 frase completa e específica sobre o tópico, com sujeito e verbo]

TOPICO: [título curto de 1 a 4 palavras]
TEXTO: [1 frase explicativa distinta da anterior]

TOPICO: [título curto de 1 a 4 palavras]
TEXTO: [1 frase explicativa distinta da anterior]

BOX: [Pequeno parágrafo final, com 1 a 2 frases focadas em resumir a facilidade da rotina ou suporte prático. Sem quebra de linha]

Regras:
1. Retorne EXATAMENTE 3 blocos TOPICO/TEXTO e 1 linha final BOX:.
2. Cada TOPICO deve ser um título construído de acordo com os dados no site. Mande o título que mais descrever o TEXTO associado a ele.
3. ADVERTÊNCIA SOBRE INVENÇÃO: NUNCA crie/invente formato 'SNOC' se ele não constar no site. Se constar, ressalte que é válido para *algumas* aulas.
4. PROIBIÇÃO ABSOLUTA: NÃO cite números exatos (quantidade de disciplinas, carga horária, frequências matemáticas precisas como '10 horas' ou '4 semestres'). Use frases qualitativas.
5. Use EXCLUSIVAMENTE o conteúdo oficial fornecido.
6. NÃO use tags HTML, Markdown, saudações, despedidas ou prefixos extras. NÃO inclua '__FLEXIBILIDADE__' na resposta.
7. PROIBÍDO: NÃO mencione dias ou horários específicos de aula (ex: 'às Quintas', 'às 19h', 'terças e quartas'). Horários variam por turma e calendário do programa.
8. Se mencionar reposição de aulas em caso de feriado, deixe claro que acontece em data alternativa agendada — NUNCA use linguagem que sugira aula realizada em feriado.
9. ATENÇÃO DE TOM E CONEXÃO (MUITO IMPORTANTE): Seja sempre POSITIVO ao falar sobre conciliação e carreira. NUNCA use frases terminadas em "sem comprometer sua carreira", "sem comprometer o trabalho" ou "não afeta seu trabalho". Escreva na afirmativa (ex: "potencializa sua trajetória", "para impulsionar a sua carreira", "integrado perfeitamente à sua rotina profissional"). Certifique-se de que cada texto explicativo (TEXTO) tenha conexão DIRETA e EVIDENTE com a o tema central do respectivo TOPICO, garantindo real significado.
"""
    prompt = f"""Gere os 3 tópicos dinâmicos de flexibilidade e o box final.
Programa: {nome_curso} ({escola})

=== CONTEÚDO OFICIAL DO SITE (USE APENAS ISTO) ===
{texto_tema}"""
    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=600,
        )
        raw = resp.choices[0].message.content.strip()
        # Limpar qualquer prefixo '__FLEXIBILIDADE__' que a IA possa ter adicionado
        if raw.startswith("__FLEXIBILIDADE__"):
            raw = raw[len("__FLEXIBILIDADE__"):].strip()
        if "TOPICO:" in raw and "TEXTO:" in raw:
            return "__FLEXIBILIDADE__\n" + raw
        return raw
    except Exception as e:
        print(f"    [ERRO IA FLEXIBILIDADE]: {e}")
        return ""



def gerar_conteudo_email(client, curso: dict, tema_display: str, texto_site: str, tema_slug: str = "") -> str:
    """Gera conteúdo temático curto em 2 parágrafos (3 frases por parágrafo)."""
    nome_curso = curso["nome"]
    escola = curso["escola"]
    tema_norm = _norm(tema_display)
    texto_tema = filtrar_texto_por_tema(texto_site, tema_display)

    # Tema diferenciais usa formato estruturado com label dinâmico por box
    if tema_slug == "diferenciais" or "diferencial" in tema_norm:
        return _gerar_conteudo_diferenciais(client, curso, texto_tema)
    if tema_slug == "flexibilidade" or "flexibilidade" in tema_norm:
        return _gerar_conteudo_flexibilidade(client, curso, texto_tema)

    # Instrução adicional específica por sigla/tema (email)
    instrucao_especifica_email = ""
    sigla_atual = curso.get("sigla", "")
    if sigla_atual == "DARJ" and tema_slug == "video":
        instrucao_especifica_email = "\n14. ATENÇÃO DOUTORADO ACADÊMICO: NÃO use 'laboratórios'. Use apenas termos adequados ao doutorado acadêmico: seminários, grupos de pesquisa, produção científica."
    elif sigla_atual == "MARJ" and tema_slug == "video":
        instrucao_especifica_email = "\n14. ATENÇÃO: Use apenas 'CAPES' como referência de avaliação — NÃO mencione MEC."
    elif sigla_atual in ["DPAP", "MGEI"] and tema_slug == "flexibilidade":
        instrucao_especifica_email = "\n14. ATENÇÃO: NÃO mencione dias ou horários específicos de aula. As aulas acontecem em diferentes dias e horários conforme calendário do programa."
    elif sigla_atual == "MPGC" and tema_slug == "flexibilidade":
        instrucao_especifica_email = "\n14. ATENÇÃO: Se mencionar reposição de aulas, deixe claro que acontece em data alternativa agendada — NUNCA use linguagem que sugira aula realizada em feriado."

    sys_prompt = f"""Você é um redator de e-mail marketing da FGV.
REGRAS OBRIGATÓRIAS:
1. Retorne EXATAMENTE 2 parágrafos de texto puro, separados por uma linha em branco.
2. Cada parágrafo deve ter EXATAMENTE 3 frases completas, com sujeito, verbo e predicado. NUNCA quebre uma oração no meio.
3. Escreva de forma cordial e direta, sem floreio.
4. Fale SOMENTE sobre o tema "{tema_display}".
5. Use EXCLUSIVAMENTE fatos presentes no conteúdo oficial fornecido. Não invente horas, valores ou metodologias.
6. Não use saudação inicial, despedida, assinatura, listas, bullets ou numeração.
7. Use o nome real "{nome_curso}" e "{escola}" quando necessário.
8. NÃO USE NENHUMA TAG HTML. Retorne apenas texto puro. O sistema de formatação aplicará o negrito automaticamente.
9. NUNCA cite investimento, mensalidade, preço ou valor do curso.
10. JAMAIS use a sigla do curso no texto; use sempre o nome completo do programa.
11. PROIBIÇÃO ABSOLUTA DE DADOS QUANTITATIVOS: NÃO cite números exatos (quantidade de disciplinas, carga horária, meses de duração, frequências precisas como '10 horas' ou '4 semestres'). Use frases qualitativas.
12. ESCREVA EM PORTUGUÊS CORRETO COM TODOS OS ACENTOS E CEDILHAS. Exemplo: formação, não formacao; único, não unico; conteúdo, não conteudo.
13. CADA FRASE DEVE SER COMPLETA, COM SENTIDO FECHADO. Nunca termine uma frase abruptamente ou deixe uma ideia sem conclusão.{instrucao_especifica_email}
"""

    if "diferencial" in tema_norm:
        sys_prompt += "\nFOCO EXTRA: cada frase deve destacar um diferencial CONCRETO e ESPECÍFICO do programa (ex: acreditação, parceria internacional, metodologia, CAPES). EVITE frases genéricas sobre 'formação de qualidade'. O conteúdo será exibido em caixas destacadas - cada frase deve ter sentido autônomo e conectar-se ao tema 'diferenciais da carreira'."
    elif "grade" in tema_norm or "curricular" in tema_norm:
        sys_prompt += (
            "\nFOCO EXTRA: comece com a estrutura da grade (ex: divis\u00e3o em ciclos, abordagens, personaliza\u00e7\u00e3o). PROIBI\u00c7\u00c3O ABSOLUTA: NÃO cite n\u00fameros exatos (quantidade de disciplinas, carga hor\u00e1ria, horas ou cr\u00e9ditos num\u00e9ricos). Os n\u00fameros do site podem estar desatualizados."
            "\nUse frases qualitativas (ex: 'O programa \u00e9 composto por disciplinas obrigat\u00f3rias e eletivas, permitindo personaliza\u00e7\u00e3o da forma\u00e7\u00e3o')."
            "\nADVERT\u00caNCIA sobre redund\u00e2ncia: o primeiro par\u00e1grafo deve apresentar a l\u00f3gica estrutural da grade. O segundo par\u00e1grafo deve trazer INFORMA\u00c7\u00c3O NOVA e DIFERENTE, como \u00e1reas de concentra\u00e7\u00e3o, trilhas de conhecimento ou diferenciais metodol\u00f3gicos."
        )
        sigla_email = curso.get("sigla", "")
        if sigla_email == "MPD":
            sys_prompt += "\nATENÇÃO: NÃO mencione número exato de disciplinas (ex: 12 disciplinas) pois essa informação não consta no site oficial do programa."
        if sigla_email == "DARJ":
            sys_prompt += "\nATENÇÃO: O Doutorado Acadêmico em Administração da FGV EBAPE é amplo e multidisciplinar — NÃO restrinja a grade apenas a finanças. O programa abrange estratégia, comportamento organizacional, gestão pública, marketing, operações e outras áreas da Administração."
        if sigla_email == "CDEB":
            sys_prompt += "\nATENÇÃO: Escreva sempre 'Economia e Finanças' com E e F maiúsculos quando mencionar essas áreas."
    elif "internacional" in tema_norm:
        sys_prompt += "\nFOCO EXTRA: destaque apenas oportunidades e parcerias internacionais comprovadas. EVITE o termo 'engajamento internacional' - use 'integração internacional', 'intercâmbio' ou 'parcerias globais'."
        sigla_intl = curso.get("sigla", "")
        if sigla_intl == "DPD":
            sys_prompt += " ATENÇÃO: Como não há dados sobre internacionalização no site, foque na visão global e abordagem internacional da pesquisa/regulação, sem listar intercâmbios ou parcerias específicas."
        if sigla_intl == "MPGC":
            sys_prompt += " ATENÇÃO: NÃO mencione HEC Paris, Harvard, Oxford ou MIT pois não foram localizados na página oficial do curso."
    elif "linhas" in tema_norm and "pesquisa" in tema_norm:
        sys_prompt += "\nFOCO EXTRA: destaque apenas linhas de pesquisa, temas e aplicações."
    elif "corpo" in tema_norm and "docente" in tema_norm:
        sys_prompt += (
            "\nFOCO EXTRA E ESTRUTURA OBRIGATÓRIA para Corpo Docente:"
            "\nAs 6 frases geradas serão mapeadas automaticamente para uma interface com bullets FIXOS."
            "\nPara evitar inconsistências, você DEVE gerar as frases na seguinte ordem temática (cada item = 1 frase exata):"
            "\n- Frases 1 e 2: Introdução geral sobre o alto nível do corpo docente (EVITE dizer que 'possuem doutorado e mestrado' - use 'formação de elite' ou 'alto nível acadêmico')."
            "\n- Frase 3: MUST focar APENAS na 'Qualificação acadêmica' dos professores."
            "\n- Frase 4: MUST focar APENAS na 'Experiência de mercado' e atuação profissional fora da academia."
            "\n- Frase 5: MUST focar APENAS na 'Produção científica', pesquisas e publicações."
            "\n- Frase 6: MUST focar APENAS na 'Conexão com a prática' e aplicação real do conhecimento."
        )
        if curso.get("sigla", "") == "MARJ":
            sys_prompt += " ATENÇÃO: NÃO mencione HEC Paris, Carnegie Mellon ou 'mais de 1000 citações na Web of Science' pois não foram validados no site oficial. Foque em publicações em diversas áreas da administração e alto nível acadêmico dos docentes."

    prompt = f"""Elabore o texto do e-mail sobre o tema: {tema_display}

Programa: {nome_curso} ({escola})

=== CONTEÚDO OFICIAL DO SITE (BASE OBRIGATÓRIA - USE APENAS ISTO) ===
{texto_tema}"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.05,
            max_tokens=1024,
        )
        conteudo = resp.choices[0].message.content.strip()
        return forcar_dois_paragrafos_tres_frases(conteudo, curso, tema_display)
    except Exception as e:
        print(f"    [ERRO IA EMAIL]: {e}")
        return forcar_dois_paragrafos_tres_frases("", curso, tema_display)


def gerar_conteudo_video(client, curso: dict, texto_site: str) -> str:
    """Gera conteúdo do tema vídeo em 2 parágrafos (3 frases por parágrafo)."""
    nome_curso = curso["nome"]
    escola = curso["escola"]
    chamada_video = f"Assista ao vídeo institucional sobre o {nome_curso}."
    texto_tema = filtrar_texto_por_tema(texto_site, "Video")

    # Instrução específica por sigla para o tema vídeo
    instrucao_video_especifica = ""
    sigla_video = curso.get("sigla", "")
    if sigla_video == "DARJ":
        instrucao_video_especifica = "\n13. ATENÇÃO DOUTORADO ACADÊMICO: NÃO use 'laboratórios'. Use apenas termos adequados ao doutorado acadêmico: seminários, grupos de pesquisa, produção científica."
    elif sigla_video == "MARJ":
        instrucao_video_especifica = "\n13. ATENÇÃO: Use apenas 'CAPES' como referência de avaliação do programa — NÃO mencione MEC."

    system_prompt = f"""Você é especialista em e-mail marketing institucional para a FGV.
REGRAS CRÍTICAS:
1. Retorne EXATAMENTE 2 parágrafos de texto puro, separados por uma linha em branco.
2. Cada parágrafo deve ter EXATAMENTE 3 frases completas, com sujeito, verbo e predicado. NUNCA quebre uma oração no meio.
3. Não use saudação inicial, despedida, assinatura, lista ou bullet.
4. O texto deve focar no curso e no valor da formação, usando apenas dados do conteúdo oficial.
5. Não mencione título do vídeo ou nome de arquivo.
6. A sexta e última frase deve ser exatamente: "{chamada_video}"
7. NÃO USE NENHUMA TAG HTML. Retorne apenas texto puro. O sistema de formatação aplicará o negrito automaticamente.
8. NUNCA cite investimento, mensalidade, preço, taxa, custo ou valor do curso.
9. JAMAIS use a sigla do curso no texto; use sempre o nome completo do programa.
10. PROIBIÇÃO ABSOLUTA DE DADOS QUANTITATIVOS: NÃO cite números exatos (quantidade de disciplinas, carga horária, meses de duração, frequências precisas como '10 horas' ou '4 semestres'). Use descrições qualitativas.
11. ESCREVA EM PORTUGUÊS CORRETO COM TODOS OS ACENTOS E CEDILHAS. Exemplo: formação, não formacao; único, não unico; conteúdo, não conteudo.
12. CADA FRASE DEVE SER COMPLETA, COM SENTIDO FECHADO. Nunca termine uma frase abruptamente.{instrucao_video_especifica}
"""

    user_prompt = f"""Crie o conteúdo do e-mail no tema Vídeo para este programa:
Programa: {nome_curso} ({escola})

=== CONTEÚDO OFICIAL DO SITE (BASE OBRIGATÓRIA) ===
{texto_tema}"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=1024,
        )
        conteudo = resp.choices[0].message.content.strip()
        return forcar_dois_paragrafos_tres_frases(conteudo, curso, "Video", frase_final=chamada_video)
    except Exception as e:
        print(f"    [ERRO IA VIDEO]: {e}")
        fallback = (
            f"O {nome_curso} da {escola} conecta base acadêmica e aplicação prática. "
            "A formação desenvolve repertório para decisões mais qualificadas no contexto profissional. "
            "A experiência integra teoria e aplicação para contextos reais. "
            "O programa fortalece visão estratégica com conteúdo atualizado. "
            "A jornada acadêmica foi desenhada para evolução profissional consistente. "
            f"{chamada_video}"
        )
        return forcar_dois_paragrafos_tres_frases(fallback, curso, "Video", frase_final=chamada_video)


def gerar_conteudo_linhas_pesquisa(client, curso: dict, texto_site: str) -> str:
    """Gera conteúdo estruturado para o tema Linhas de Pesquisa.

    Retorna texto no formato especial __LPES__ com seções:
      INTRO:<texto>
      LINHA:<nome da linha>|<descrição>
      FECHAMENTO:<texto>
    """
    nome_curso = curso["nome"]
    escola = curso["escola"]
    texto_tema = filtrar_texto_por_tema(texto_site, "Linhas de Pesquisa")

    system_prompt = f"""Você é redator de e-mail marketing acadêmico da FGV.
Sua tarefa é criar conteúdo estruturado sobre as Linhas de Pesquisa do programa indicado.

REGRAS OBRIGATÓRIAS:
1. Retorne EXATAMENTE no seguinte formato, sem nenhum texto adicional:
   INTRO:<1 frase introdutória sobre as linhas de pesquisa do programa>
   LINHA:<Nome exato da linha de pesquisa>|<1 frase descrevendo essa linha>
   LINHA:<Nome exato da linha de pesquisa>|<1 frase descrevendo essa linha>
   LINHA:<Nome exato da linha de pesquisa>|<1 frase descrevendo essa linha>
   FECHAMENTO:<1 frase de encerramento sobre o impacto acadêmico/científico>
2. Use 3 a 5 linhas de pesquisa reais do programa, extraídas do conteúdo oficial.
3. Use os NOMES EXATOS das linhas de pesquisa conforme aparecem no conteúdo.
4. Cada descrição deve ter exatamente 1 frase completa e informativa.
5. NÃO use HTML, bullets, numeração ou qualquer formatação especial.
6. PROIBIÇÃO ABSOLUTA DE DADOS QUANTITATIVOS: NÃO cite números exatos (quantidade de disciplinas, carga horária, durações precisas). Foque nas abordagens.
7. ESCREVA EM PORTUGUÊS CORRETO COM TODOS OS ACENTOS E CEDILHAS.
8. Use o nome real "{nome_curso}" e "{escola}" quando necessário.
9. NUNCA cite investimento, mensalidade ou preço do curso.
"""

    user_prompt = f"""Crie o conteúdo estruturado de Linhas de Pesquisa para:
Programa: {nome_curso} ({escola})

=== CONTEÚDO OFICIAL DO SITE (BASE OBRIGATÓRIA) ===
{texto_tema}"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=600,
        )
        conteudo = resp.choices[0].message.content.strip()
        # Validar que tem pelo menos INTRO e uma LINHA
        if "INTRO:" in conteudo and "LINHA:" in conteudo:
            return "__LPES__" + conteudo
        # Fallback: retornar como texto normal se formato inválido
        return conteudo
    except Exception as e:
        print(f"    [ERRO IA LINHAS-PESQUISA]: {e}")
        return (
            f"O {nome_curso} da {escola} desenvolve pesquisa científica de alto impacto. "
            f"__PARAGRAFO_BREAK__"
            f"As linhas de pesquisa integram rigor metodológico e aplicação prática nos campos de conhecimento do programa."
        )


def gerar_wa_e_sms(client, curso: dict, tema_display: str, nivel_nome: str, texto_email: str = "", nivel_cadastrado: bool = False, tema_slug: str = "") -> tuple:
    nome_curso = curso.get("nome", "")
    escola_curso = curso.get("escola", "")
    tipo_curso = curso.get("tipo", "profissional")

    # Detectar se é doutorado ou mestrado para ajustar linguagem
    nome_lower = nome_curso.lower()
    if "doutorado" in nome_lower:
        nivel_academico = "Doutorado"
    elif "mestrado" in nome_lower:
        nivel_academico = "Mestrado"
    else:
        nivel_academico = "Programa"

    # Instrução de foco: acadêmico = pesquisa/ciência; profissional = carreira/mercado
    if tipo_curso == "academico":
        foco_instrucao = (
            "Este é um programa ACADÊMICO. "
            "O foco deve ser em pesquisa científica, produção acadêmica, rigor metodológico, "
            "carreira acadêmica, docência e linhas de pesquisa. "
            "NÃO use linguagem de mercado executivo (ex: líderes, networking, oportunidades de negócio, "
            "expandir operações, visão estratégica de mercado). "
            "O público é pesquisador ou futuro docente, não um executivo."
        )
    else:
        foco_instrucao = (
            "Este é um programa PROFISSIONAL. "
            "O foco pode incluir carreira, mercado, liderança e desenvolvimento profissional."
        )

    # Contexto do e-mail para manter coerência
    contexto_email = ""
    if texto_email:
        # Limpar tags HTML para passar como texto puro
        texto_limpo = re.sub(r'<[^>]+>', ' ', texto_email)
        texto_limpo = re.sub(r'\s+', ' ', texto_limpo).strip()[:800]
        contexto_email = f"\n\nCONTEÚDO DO E-MAIL GERADO (use como referência de tema e linguagem):\n{texto_limpo}"

    import random
    if nivel_cadastrado:
        cta_wa = random.choice([
            "Garanta já sua vaga", 
            "Finalize já a inscrição no curso"
        ])
    else:
        cta_wa = "Inscreva-se agora"

    tom_wa = (
        "Este é um lead CADASTRADO que já demonstrou interesse. O tom deve ser de continuidade e urgência leve: "
        "reforçar o valor do programa e convidar a concluir o processo de inscrição. "
        f"Termine obrigatoriamente com a frase exata: *{cta_wa}*"
        if nivel_cadastrado else
        "Este é um lead ENGAJADO. O tom deve apresentar o diferencial do programa e despertar o interesse pela inscrição. "
        "Foco em conversão: destaque um benefício concreto e chame para a ação. "
        f"Termine obrigatoriamente com a frase exata: *{cta_wa}*"
    )

    system_wa = f"""Você é um redator de WhatsApp da FGV.
Regras obrigatórias:
1. O texto DEVE começar obrigatoriamente com: Olá, {{{{1}}}}!
2. Não pode passar de 450 caracteres no total (incluindo a saudação inicial e a frase final).
3. Use emojis adequados ao contexto para deixar a mensagem mais dinâmica, moderna e atrativa. SEM hashtags, SEM despedidas, SEM URLs explícitas.
4. OBRIGATORIAMENTE mencione o curso utilizando exatamente este texto fixo: '{nome_curso} na {escola_curso}'. NÃO USE NENHUMA variável ou tag com %%. Escreva de forma literal e elegante.
5. Use formatação nativa do WhatsApp (*negrito*, _itálico_). OBRIGATORIAMENTE use bullet points (com um emoji e um '-' ou algo similar) para listar itens e tornar a leitura rápida e escaneável.
6. O conteúdo deve ser uma versão condensada e direta do e-mail correspondente, abordando o mesmo tema. Seja objetivo e focado em conversão.
7. PROIBIÇÃO ABSOLUTA DE DADOS QUANTITATIVOS: NÃO cite números exatos (quantidade de disciplinas, carga horária, meses de duração). Use descrições qualitativas.
8. {foco_instrucao}
9. {tom_wa}
10. ESCREVA EM PORTUGUÊS CORRETO COM TODOS OS ACENTOS E CEDILHAS."""

    cta_sms = "Finalize a inscricao: %%LinkSMS%%" if nivel_cadastrado else "%%LinkSMS%%"
    system_sms = f"""Redator especializado em SMS (microtexto direto e objetivo).
Regras:
1. Retorne o texto puro, nada de prefixo (FGV: ) ou sufixo. NADA DE SAUDAÇÕES.
2. Resumir o tema em 1 frase motivacional e curta, limitando tudo a EXATOS 100 caracteres (incluindo {cta_sms}).
3. Não use TAGS GRANDES, não use `%%Programa%%`. Use linguagem simples e variada - NUNCA repita a mesma estrutura de frase usada em outros temas do mesmo curso.
4. Termine exatamente com: {cta_sms}
5. NÃO use acentos, cedilhas ou caracteres especiais. Escreva tudo sem acentuação (exemplos corretos: "gestao", "academico", "academica", "docente", "excelencia", "Administracao", "conheca", "inscricao", "publico").
6. IMPORTANTE: O programa é um {nivel_academico}. NÃO escreva "mestrado" se for doutorado e vice-versa.
7. Não repita a palavra FGV mais de uma vez no texto.
8. PROIBIÇÃO ABSOLUTA DE DADOS QUANTITATIVOS: NUNCA use números exatos (duração, vagas, horas).
9. {foco_instrucao}
"""
    if tema_slug == "flexibilidade":
        system_sms += "\nEVITE a expressão 'Aumente sua flexibilidade'. Use termos mais específicos: 'concilie carreira e estudos', 'formato hibrido', 'aprenda no seu ritmo', etc."
        system_wa += "\nATENÇÃO DE TOM: Seja POSITIVO ao falar sobre carreira. ABSOLUTAMENTE PROIBIDO usar as palavras 'sem comprometer' (ex: 'sem comprometer sua carreira', 'não comprometer o trabalho'). Em vez disso, use expressões afirmativas como 'potencializa sua trajetória', 'integra perfeitamente à sua rotina', 'impulsiona seu crescimento'."

    # Regras específicas solicitadas para o WPP também:
    if curso.get("sigla", "") == "MPD" and tema_slug == "grade-curricular":
        system_wa += "\nATENÇÃO: NÃO mencione número exato de disciplinas (ex: 12 disciplinas) pois essa informação não consta no site oficial."
    if curso.get("sigla", "") == "DPD" and tema_slug == "internacionalizacao":
        system_wa += "\nATENÇÃO: Como não há informações de intercâmbio no site, foque na pesquisa comparada e discussão global sem prometer parcerias ou imersões externas."
    if curso.get("sigla", "") in ["DPAP", "MGEI"] and tema_slug == "flexibilidade":
        system_wa += "\nATENÇÃO: NÃO mencione dias ou horários específicos de aula (ex: 'às Quintas', 'às 19h'). As aulas acontecem em diferentes dias e horários conforme o calendário do programa."
    if curso.get("sigla", "") == "DARJ" and tema_slug == "video":
        system_wa += "\nATENÇÃO: Este é um doutorado acadêmico. NÃO use a palavra 'laboratórios'. O correto para doutorado acadêmico é: seminários, grupos de pesquisa, produção científica."
    if curso.get("sigla", "") == "DARJ" and tema_slug == "grade-curricular":
        system_wa += "\nATENÇÃO: O doutorado em Administração da FGV EBAPE é amplo e multidisciplinar — NÃO restrinja a grade apenas a finanças. Abrange estratégia, comportamento organizacional, gestão pública, marketing, operações e outras áreas da Administração."
    if curso.get("sigla", "") == "MARJ" and tema_slug == "corpo-docente":
        system_wa += "\nATENÇÃO: NÃO mencione HEC Paris, Carnegie Mellon ou 'mais de 1000 citações na Web of Science' pois não foram validados no site. Use apenas: publicações em diversas áreas da administração e alto nível acadêmico."
    if curso.get("sigla", "") == "MARJ" and tema_slug == "video":
        system_wa += "\nATENÇÃO: Use apenas 'CAPES' como referência de avaliação — NÃO mencione MEC."
    if curso.get("sigla", "") == "MPGC" and tema_slug == "flexibilidade":
        system_wa += "\nATENÇÃO: Se mencionar reposição de aulas, deixe claro que acontece em data alternativa — NUNCA dê a entender que há aula em feriado."
    if curso.get("sigla", "") == "CDEB" and tema_slug == "grade-curricular":
        system_wa += "\nATENÇÃO: Escreva sempre 'Economia e Finanças' com E e F maiúsculos."
    if curso.get("sigla", "") == "MPEB" and tema_slug == "video":
        system_wa += "\nATENÇÃO: O horário das aulas do MPEB é: Quinta e sexta 19h30 às 22h50. E aos sábados 9h às 12h20 e 14h às 17h20. Inclua exatamente esse horário na mensagem."
    if curso.get("sigla", "") == "MPEB" and tema_slug == "flexibilidade":
        system_wa += "\nATENÇÃO: O horário das aulas do MPEB é: Quinta e sexta 19h30 às 22h50. E aos sábados 9h às 12h20 e 14h às 17h20. Inclua exatamente esse horário na mensagem."

    try:
        wa = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_wa},
                {"role": "user", "content": f"Tema: {tema_display} — Foco: {nivel_nome} — Curso: {nome_curso} ({escola_curso}){contexto_email}"}
            ],
            temperature=0.3,
            max_tokens=300
        ).choices[0].message.content.strip()

        sms = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_sms},
                {"role": "user", "content": f"Tema SMS: {tema_display} — Curso: {nome_curso}"}
            ],
            temperature=0.3,
            max_tokens=100
        ).choices[0].message.content.strip()

        # Pos-Processamento rigoroso de SMS
        # Corrigir mojibake ANTES de remover acentos (evita artefatos como "pAoblico")
        sms = corrigir_texto_utf8(sms)
        sms = remover_acentos(sms).replace('(p/ sair envie ENCERRAR)', '').replace('FGV: ', '').strip()
        # Garantia extra: substituições manuais de palavras acentuadas que possam escapar
        _subs_sms = {
            "excelência": "excelencia", "excelencia": "excelencia",
            "Administração": "Administracao", "administração": "Administracao",
            "acadêmica": "academica", "académica": "academica",
            "acadêmico": "academico", "académico": "academico",
            "gestão": "gestao", "gestao": "gestao",
            "conheça": "conheca", "conheca": "conheca",
            "docência": "docencia", "inscrição": "inscricao",
            "formação": "formacao", "atuação": "atuacao",
            "avaliação": "avaliacao", "pesquisa": "pesquisa",
        }
        for errado, certo in _subs_sms.items():
            sms = sms.replace(errado, certo)
        # Segunda passagem de remover_acentos para garantir limpeza total
        sms = remover_acentos(sms)
        sms_final = f"{CABECALHO_SMS}{sms}{RODAPE_SMS}"
        return wa, sms_final
    except Exception as e:
        print(f"    [ERRO IA MENSAGENS] {e}")
        return "", ""


# ============================================================================
# MONTAGEM FINAL DO HTML
# ============================================================================

def _renderizar_corpo_por_tema(tema_slug: str, partes: List[str], sigla_curso: str = "", curso: dict = None) -> str:
    """Renderiza o corpo do e-mail com layout visual diferenciado por tema."""
    ESTILO_P = 'style="font-family: Arial, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0 0 14px 0; line-height: 21px;"'

    sentencas: List[str] = []
    for parte in partes:
        frases = [s.strip() for s in re.split(r'(?<=[.!?])\s+', parte) if s.strip()]
        sentencas.extend(frases)

    p1 = partes[0] if partes else ""
    p2 = partes[1] if len(partes) > 1 else ""

    if tema_slug == "diferenciais":
        # ── Mapeamento de ícone por palavras-chave no label ──────────────────
        _ICONE_MAP = [
            (["internacional", "global", "intercambio", "parceria", "exterior", "mundo"],   "&#127760;"),
            (["pesquisa", "ciencia", "academico", "academica", "publicacao", "laboratorio"], "&#128300;"),
            (["reconhecimento", "acreditacao", "capes", "premio", "distincao", "nota"],     "&#127942;"),
            (["formacao", "metodologia", "grade", "curriculo", "disciplina", "ensino"],     "&#127891;"),
            (["docente", "professor", "corpo", "qualificacao", "mestre", "doutor"],         "&#128101;"),
            (["mercado", "carreira", "profissional", "lideranca", "negocio", "empresa"],    "&#128200;"),
            (["inovacao", "tecnologia", "digital", "transformacao"],                        "&#128161;"),
            (["rede", "network", "comunidade", "alumni", "egressos"],                       "&#129309;"),
        ]
        _ICONE_DEFAULT = "&#11088;"

        def _icone_para_label(label: str) -> str:
            label_norm = _norm(label)
            for palavras, icone in _ICONE_MAP:
                if any(p in label_norm for p in palavras):
                    return icone
            return _ICONE_DEFAULT

        # ── Negrito: siglas ALL-CAPS exceto escola ────────────────────────────
        _padrao_siglas = re.compile(
            r'(?<![A-Za-z\u00C0-\u00FF])'
            r'(?!FGV\b)(?!EAESP\b)(?!EBAPE\b)(?!EESP\b)(?!RIO\b)(?!SP\b)'
            r'[A-Z]{3,}(?![A-Za-z\u00C0-\u00FF])'
        )

        def _bold_card(texto):
            texto_limpo = re.sub(r'(?i)</?strong[^>]*>', '', texto or '')
            texto_limpo = re.sub(r'(?i)</?b(?:\s[^>]*)?>', '', texto_limpo)
            return _aplicar_destaque_com_placeholders(texto_limpo, [_padrao_siglas])

        def _card_td(icone, label, texto):
            return (
                f'<td width="240" valign="top" bgcolor="#F5F8FC" '
                f'style="background-color:#F5F8FC;border:1px solid #D0DFF0;padding:14px 12px;">'
                f'<p style="font-family:Arial,sans-serif;font-size:18px;margin:0 0 6px 0;">{icone}</p>'
                f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:11px;font-weight:bold;'
                f'margin:0 0 7px 0;text-transform:uppercase;letter-spacing:0.5px;">{label}</p>'
                f'<p style="font-family:Arial,sans-serif;color:#5b5b5f;font-size:12px;margin:0;line-height:18px;">{_bold_card(texto)}</p>'
                f'</td>'
            )

        # ── Detectar formato estruturado __DIFERENCIAIS__ ────────────────────
        texto_raw = partes[0] if partes else ""
        if texto_raw.startswith("__DIFERENCIAIS__"):
            estruturado = texto_raw[len("__DIFERENCIAIS__"):].strip()
            # Extrair INTRO (linha opcional antes dos blocos)
            intro_text = ""
            linhas_estrutura = estruturado.splitlines()
            linhas_blocos = []
            for linha in linhas_estrutura:
                linha_strip = linha.strip()
                if linha_strip.startswith("INTRO:"):
                    intro_text = linha_strip[len("INTRO:"):].strip()
                else:
                    linhas_blocos.append(linha)
            estruturado_sem_intro = "\n".join(linhas_blocos)

            # Parsear blocos DIFERENCIAL: / TEXTO:
            blocos: List[tuple] = []
            bloco_atual_label = ""
            bloco_atual_texto = ""
            for linha in estruturado_sem_intro.splitlines():
                linha = linha.strip()
                if linha.startswith("DIFERENCIAL:"):
                    if bloco_atual_label and bloco_atual_texto:
                        blocos.append((bloco_atual_label.strip(), bloco_atual_texto.strip()))
                    bloco_atual_label = linha[len("DIFERENCIAL:"):].strip()
                    bloco_atual_texto = ""
                elif linha.startswith("TEXTO:"):
                    bloco_atual_texto = linha[len("TEXTO:"):].strip()
            if bloco_atual_label and bloco_atual_texto:
                blocos.append((bloco_atual_label.strip(), bloco_atual_texto.strip()))

            # Garantir exatamente 4 blocos
            while len(blocos) < 4:
                blocos.append(("Diferencial", sentencas[len(blocos)] if len(sentencas) > len(blocos) else ""))

            cards_html = []
            for lbl, txt in blocos[:4]:
                icone = _icone_para_label(lbl)
                cards_html.append(_card_td(icone, lbl, txt))

            row1 = (f'<tr>{cards_html[0]}<td width="16"></td>{cards_html[1]}</tr>')
            row2 = (f'<tr>{cards_html[2]}<td width="16"></td>{cards_html[3]}</tr>')

            # Parágrafo de abertura (INTRO) antes dos boxes
            intro_html = ""
            if intro_text:
                intro_fmt = corrigir_texto_utf8(intro_text)
                if curso:
                    intro_fmt = destacar_termos_importantes(intro_fmt, curso)
                intro_html = (
                    f'<p style="font-family: Arial, sans-serif; color: #5b5b5f; font-size: 14px; '
                    f'margin: 0 0 16px 0; line-height: 21px;">'
                    f'{intro_fmt}</p>'
                )

            return (
                intro_html
                + f'<table width="496" border="0" cellpadding="0" cellspacing="0">'
                f'{row1}'
                f'<tr><td colspan="3" height="12"></td></tr>'
                f'{row2}'
                f'</table>'
                f'<table width="496" border="0" cellpadding="0" cellspacing="0"><tr><td height="14"></td></tr></table>'
            )

        # ── Fallback: formato texto corrido (sem __DIFERENCIAIS__) ───────────
        sentencas_p2 = [s.strip() for s in re.split(r'(?<=[.!?])\s+', p2) if s.strip()] if p2 else []
        items = (sentencas_p2 + sentencas + [""] * 4)[:4]
        icones_fb = ["&#127942;", "&#127760;", "&#128300;", "&#127891;"]
        labels_fb = ["Reconhecimento", "Internacional", "Pesquisa", "Forma\u00e7\u00e3o"]

        row1 = (f'<tr>{_card_td(icones_fb[0], labels_fb[0], items[0])}'
                f'<td width="16"></td>'
                f'{_card_td(icones_fb[1], labels_fb[1], items[1])}</tr>')
        row2 = (f'<tr>{_card_td(icones_fb[2], labels_fb[2], items[2])}'
                f'<td width="16"></td>'
                f'{_card_td(icones_fb[3], labels_fb[3], items[3])}</tr>')

        return (
            f'<p {ESTILO_P}>{p1}</p>'
            f'<table width="496" border="0" cellpadding="0" cellspacing="0">'
            f'{row1}'
            f'<tr><td colspan="3" height="12"></td></tr>'
            f'{row2}'
            f'</table>'
            f'<table width="496" border="0" cellpadding="0" cellspacing="0"><tr><td height="14"></td></tr></table>'
        )

    elif tema_slug == "flexibilidade":
        texto_raw = partes[0] if partes else ""
        if texto_raw.startswith("__FLEXIBILIDADE__"):
            estruturado = texto_raw[len("__FLEXIBILIDADE__"):].strip()
            blocos_ia = []
            bloco_atual_label = ""
            bloco_atual_texto = ""
            p2_text = ""
            for linha in estruturado.splitlines():
                linha = linha.strip()
                if linha.startswith("TOPICO:"):
                    if bloco_atual_label and bloco_atual_texto:
                        blocos_ia.append((bloco_atual_label.strip(), bloco_atual_texto.strip()))
                    bloco_atual_label = linha[len("TOPICO:"):].strip()
                    bloco_atual_texto = ""
                elif linha.startswith("TEXTO:"):
                    bloco_atual_texto = linha[len("TEXTO:"):].strip()
                elif linha.startswith("BOX:"):
                    p2_text = linha[len("BOX:"):].strip()
            if bloco_atual_label and bloco_atual_texto:
                blocos_ia.append((bloco_atual_label.strip(), bloco_atual_texto.strip()))

            while len(blocos_ia) < 3:
                blocos_ia.append(("Diferencial", sentencas[len(blocos_ia)] if len(sentencas) > len(blocos_ia) else ""))
            
            etapa_labels = [b[0] for b in blocos_ia[:3]]
            etapas = [b[1] for b in blocos_ia[:3]]
            p2 = p2_text or (partes[1] if len(partes) > 1 else "")
        else:
            etapas = (sentencas + [""] * 3)[:3]
            etapa_labels = ["Formato das aulas", "Concilia\u00e7\u00e3o com a carreira", "Suporte cont\u00ednuo"]


        # Bold para palavras-chave no parágrafo inferior
        _TERMOS_FLEX_P2 = [
            "entrevistas", "presencialmente", "online", "justi\u00e7a social",
            "equidade", "transpar\u00eancia", "flex\u00edvel", "modular",
            "h\u00edbrido", "remoto", "regular", "intensiv",
        ]
        padroes_flex = [_compilar_padrao_termo(t) for t in _TERMOS_FLEX_P2]
        p2_bold = _aplicar_destaque_com_placeholders(p2, padroes_flex)

        blocos = []
        for i, (label, texto) in enumerate(zip(etapa_labels, etapas)):
            # Círculo isolado em tabela própria para evitar distorção oval
            circulo = (
                f'<table width="28" border="0" cellpadding="0" cellspacing="0">'
                f'<tr><td width="28" height="28" bgcolor="#002D4B" align="center" valign="middle" '
                f'style="background-color:#002D4B;border-radius:14px;width:28px;height:28px;">'
                f'<span style="font-family:Arial,sans-serif;color:#FFFFFF;font-size:12px;'
                f'font-weight:bold;line-height:28px;">{i + 1}</span>'
                f'</td></tr>'
                f'</table>'
            )
            blocos.append(
                f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:8px;">'
                f'<tr>'
                f'<td width="38" valign="top">{circulo}</td>'
                f'<td valign="top">'
                f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:13px;font-weight:bold;margin:0 0 3px 0;">{label}</p>'
                f'<p style="font-family:Arial,sans-serif;color:#5b5b5f;font-size:13px;margin:0;line-height:19px;">{texto}</p>'
                f'</td>'
                f'</tr>'
                f'</table>'
            )

            if i < 2:
                # Linha conectora: centrada sob o círculo (14px de margem = centro do círculo de 28px)
                blocos.append(
                    f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:4px;">'
                    f'<tr>'
                    f'<td width="13"></td>'
                    f'<td width="2" height="14" bgcolor="#C8D8E8" style="background-color:#C8D8E8;"></td>'
                    f'<td></td>'
                    f'</tr>'
                    f'</table>'
                )

        # Parágrafo inferior: apenas 2 frases + box com fundo azul claro
        sentencas_p2 = [s.strip() for s in re.split(r'(?<=[.!?])\s+', p2) if s.strip()]
        p2_curto = " ".join(sentencas_p2[:2]) if sentencas_p2 else p2
        p2_curto_bold = _aplicar_destaque_com_placeholders(p2_curto, padroes_flex)

        caixa_p2 = (
            f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-top:16px;">'
            f'<tr>'
            f'<td width="4" bgcolor="#002D4B" style="background-color:#002D4B;"></td>'
            f'<td width="12"></td>'
            f'<td bgcolor="#F0F6FF" style="background-color:#F0F6FF;padding:14px 14px 14px 0;">'
            f'<p style="font-family:Arial,sans-serif;color:#3a3a3a;font-size:13px;margin:0;line-height:21px;">{p2_curto_bold}</p>'
            f'</td>'
            f'</tr>'
            f'</table>'
        )
        return "".join(blocos) + caixa_p2

    elif tema_slug == "grade-curricular":
        frase_destaque = sentencas[3] if len(sentencas) > 3 else (sentencas[0] if sentencas else p1)
        bullets_grade = [s for s in sentencas[4:] if s] or [s for s in sentencas[1:4] if s]

        _TERMOS_GRADE = [
            "disciplinas", "m\u00f3dulos", "cr\u00e9ditos", "eletivas", "obrigat\u00f3rias",
            "estrutura", "conte\u00fado", "metodologia", "ementa", "curr\u00edculo",
            "ciclos", "fase", "trilha", "s\u00edncrono", "ass\u00edncrono",
            "carga hor\u00e1ria", "obrigat\u00f3ria", "optativas", "n\u00facleo",
        ]
        padroes_grade = [_compilar_padrao_termo(t) for t in _TERMOS_GRADE]
        p1_boost = _aplicar_destaque_com_placeholders(p1, padroes_grade)

        def _bullet_grade(texto):
            return (
                f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:7px;">'
                f'<tr>'
                f'<td width="18" valign="top" style="padding-top:2px;">'
                f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:13px;margin:0;font-weight:bold;">&#9658;</p>'
                f'</td>'
                f'<td valign="top">'
                f'<p style="font-family:Arial,sans-serif;color:#5b5b5f;font-size:13px;margin:0;line-height:19px;">{texto}</p>'
                f'</td>'
                f'</tr>'
                f'</table>'
            )

        bullets_html = "".join(_bullet_grade(s) for s in bullets_grade)

        return (
            f'<p {ESTILO_P}>{p1_boost}</p>'
            f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin:4px 0 12px 0;">'
            f'<tr>'
            f'<td width="4" bgcolor="#4A7FB5" style="background-color:#4A7FB5;"></td>'
            f'<td width="12"></td>'
            f'<td bgcolor="#F0F6FF" style="background-color:#F0F6FF;padding:12px 14px 12px 0;">'
            f'<p style="font-family:Arial,sans-serif;color:#5b5b5f;font-size:13px;font-style:italic;margin:0;line-height:20px;">{frase_destaque}</p>'
            f'</td>'
            f'</tr>'
            f'</table>'
            + (bullets_html if bullets_html else f'<p {ESTILO_P}>{p2}</p>')
        )

    elif tema_slug == "encantamento":
        _IMPACTO = [
            "transforma\u00e7\u00e3o", "impacto", "carreira", "experi\u00eancia", "jornada",
            "resultados", "conquista", "sucesso", "crescimento", "lideran\u00e7a",
            "vis\u00e3o", "futuro", "potencial", "destaque", "reconhecimento",
            "excel\u00eancia", "diferencial", "oportunidade", "inova\u00e7\u00e3o", "mercado",
            "refer\u00eancia", "pr\u00f3ximo passo", "evolu\u00e7\u00e3o", "carga hor\u00e1ria",
            "horas", "desenvolvimento", "profissional", "estrat\u00e9gico", "lider",
        ]
        padroes_impacto = [_compilar_padrao_termo(t) for t in _IMPACTO]
        # Padrão extra: números seguidos de "horas", "anos", "cr\u00e9ditos"
        padroes_impacto.append(
            re.compile(r'(?<!\w)\d+\s*(?:horas?|anos?|cr\u00e9ditos?)\b', re.IGNORECASE)
        )

        def _quote_box(texto, cor_borda, bg):
            texto_bold = _aplicar_destaque_com_placeholders(texto, padroes_impacto)
            return (
                f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:12px;">'
                f'<tr>'
                f'<td width="4" bgcolor="{cor_borda}" style="background-color:{cor_borda};"></td>'
                f'<td width="12"></td>'
                f'<td bgcolor="{bg}" style="background-color:{bg};padding:14px 14px 14px 0;">'
                f'<p style="font-family:Arial,sans-serif;color:#3a3a3a;font-size:14px;margin:0;line-height:22px;">{texto_bold}</p>'
                f'</td>'
                f'</tr>'
                f'</table>'
            )

        return _quote_box(p1, "#002D4B", "#F0F6FF") + _quote_box(p2, "#4A7FB5", "#E8F2FF")

    elif tema_slug == "internacionalizacao":
        # Bold em termos-chave de internacionalização nos dois parágrafos
        _TERMOS_INTL = [
            "Global Public Policy Network", "GPPN", "internacional", "cenário global",
            "cooperação internacional", "rede global", "parceria", "parcerias",
            "exchange", "double degree", "dual degree", "imersão", "intercâmbio",
            "multinacional", "global", "acreditação", "acreditadas",
        ]
        padroes_intl = [_compilar_padrao_termo(t) for t in _TERMOS_INTL]
        p1_intl = _aplicar_destaque_com_placeholders(p1, padroes_intl)
        p2_intl = _aplicar_destaque_com_placeholders(p2, padroes_intl)

        sigla_base = INTERNACIONALIZACAO_ALIAS_SIGLA.get(
            str(sigla_curso or "").strip().upper(),
            str(sigla_curso or "").strip().upper(),
        )
        quadro = INTERNACIONALIZACAO_QUADROS.get(sigla_base)
        if quadro:
            bullets = list(quadro.get("bullets", []))
            while len(bullets) < 3:
                bullets.append(("&#127760;", "Oportunidades internacionais no programa"))
            _STATS = [
                (bullets[0][0], bullets[0][1]),
                (bullets[1][0], bullets[1][1]),
                (bullets[2][0], bullets[2][1]),
            ]

            apoio = str(quadro.get("apoio", "") or "").strip()
            _FLAGS = {
                "US": "&#127482;&#127480;",
                "UK": "&#127468;&#127463;",
                "FR": "&#127467;&#127479;",
                "IT": "&#127470;&#127481;",
                "AR": "&#127462;&#127479;",
                "CA": "&#127464;&#127462;",
                "SG": "&#127480;&#127468;",
            }
            instituicoes = []
            for item in [i.strip() for i in apoio.split("|") if i.strip()]:
                match = re.match(r"^([A-Z]{2})\s+(.+)$", item)
                if match:
                    cod = match.group(1).upper()
                    nome = match.group(2).strip()
                    instituicoes.append((_FLAGS.get(cod, "&#127760;"), nome))
                else:
                    instituicoes.append(("&#127760;", item))
        else:
            _STATS = [
                ("+50", "universidades<br>parceiras"),
                ("5", "continentes<br>representados"),
                ("100%", "docentes<br>doutores"),
            ]
            instituicoes = [
                ("&#127470;&#127481;", "Bocconi"),
                ("&#127480;&#127468;", "Sciences Po"),
                ("&#127462;&#127479;", "Universidad de Buenos Aires"),
            ]

        # Mantem no maximo 3 chips para preservar layout.
        instituicoes_visuais = instituicoes[:3]
        instituicoes_excedentes = instituicoes[3:]

        def _juntar_nomes(nomes: List[str]) -> str:
            if not nomes:
                return ""
            if len(nomes) == 1:
                return nomes[0]
            if len(nomes) == 2:
                return f"{nomes[0]} e {nomes[1]}"
            return ", ".join(nomes[:-1]) + f" e {nomes[-1]}"

        p2_intl_final = p2_intl
        if instituicoes_excedentes:
            extras = [nome for _, nome in instituicoes_excedentes]
            frase_extra = f"Além disso, o programa também mantém conexões com {_juntar_nomes(extras)}."
            if p2_intl_final:
                base = p2_intl_final.strip()
                if base and base[-1] not in ".!?":
                    base += "."
                p2_intl_final = f"{base} {frase_extra}".strip()
            else:
                p2_intl_final = frase_extra

        def _stat_box(valor, label):
            return (
                f'<td width="160" align="center" bgcolor="#002D4B" '
                f'style="background-color:#002D4B;padding:16px 8px;">'
                f'<p style="font-family:Arial,sans-serif;color:#7EC8E3;font-size:24px;font-weight:bold;margin:0 0 5px 0;">{valor}</p>'
                f'<p style="font-family:Arial,sans-serif;color:#AAC0D0;font-size:10px;margin:0;line-height:14px;">{label}</p>'
                f'</td>'
            )

        stats_cells = (
            _stat_box(_STATS[0][0], _STATS[0][1])
            + '<td width="10" bgcolor="#003A78" style="background-color:#003A78;"></td>'
            + _stat_box(_STATS[1][0], _STATS[1][1])
            + '<td width="10" bgcolor="#003A78" style="background-color:#003A78;"></td>'
            + _stat_box(_STATS[2][0], _STATS[2][1])
        )

        colunas_tags = [[], [], []]
        if len(instituicoes_visuais) == 1:
            # Um item: centralizado no quadro do meio.
            colunas_tags[1].append(instituicoes_visuais[0])
        elif len(instituicoes_visuais) == 2:
            # Dois itens: um em cada ponta.
            colunas_tags[0].append(instituicoes_visuais[0])
            colunas_tags[2].append(instituicoes_visuais[1])
        else:
            for idx, item in enumerate(instituicoes_visuais):
                colunas_tags[idx % 3].append(item)

        def _chip(flag, nome):
            chip_w = 146
            chip_h = 42
            return (
                f'<table width="{chip_w}" border="0" cellpadding="0" cellspacing="0" align="center" '
                f'style="margin:0 auto 6px auto;"><tr>'
                f'<td width="{chip_w}" height="{chip_h}" align="center" valign="middle" '
                f'bgcolor="#EEF4FF" style="background-color:#EEF4FF;border:1px solid #B8CEF0;'
                f'border-radius:14px;height:{chip_h}px;padding:0 8px;">'
                f'<span style="font-family:Arial,sans-serif;font-size:12px;color:#002D4B;'
                f'font-weight:bold;line-height:16px;display:inline-block;">'
                f'{flag}&nbsp;{nome}</span>'
                f'</td></tr></table>'
            )

        def _chip_col(items):
            return (
                f'<td width="160" align="center" valign="top">'
                f'{"".join(_chip(flag, nome) for flag, nome in items)}'
                f'</td>'
            )

        chips_cells = (
            _chip_col(colunas_tags[0])
            + '<td width="10"></td>'
            + _chip_col(colunas_tags[1])
            + '<td width="10"></td>'
            + _chip_col(colunas_tags[2])
        )

        return (
            f'<p {ESTILO_P}>{p1_intl}</p>'
            f'<table width="500" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:10px;">'
            f'<tr>{stats_cells}</tr>'
            f'</table>'
            f'<table width="500" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:14px;">'
            f'<tr>{chips_cells}</tr>'
            f'</table>'
            + (f'<p {ESTILO_P}>{p2_intl_final}</p>' if p2_intl_final else "")
        )
    elif tema_slug == "corpo-docente":
        _LABELS_DOCENTE = [
            "Qualifica\u00e7\u00e3o acad\u00eamica",
            "Experi\u00eancia de mercado",
            "Produ\u00e7\u00e3o cient\u00edfica",
            "Conex\u00e3o com a pr\u00e1tica",
            "Perfil dos professores",
            "Abordagem pedag\u00f3gica",
        ]

        def _bullet_docente(label, texto):
            return (
                f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:10px;">'
                f'<tr>'
                f'<td width="14" valign="top" style="padding-top:3px;">'
                f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:14px;margin:0;">&#9679;</p>'
                f'</td>'
                f'<td valign="top">'
                f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:13px;font-weight:bold;margin:0 0 2px 0;">{label}:</p>'
                f'<p style="font-family:Arial,sans-serif;color:#5b5b5f;font-size:13px;margin:0;line-height:20px;">{texto}</p>'
                f'</td>'
                f'</tr>'
                f'</table>'
            )

        frases_docente = [s for s in sentencas if s]
        intro_docente = " ".join(frases_docente[:2])
        bullets_docente = frases_docente[2:6]
        if not bullets_docente:
            bullets_docente = frases_docente[:4]

        blocos_docente = []
        for i, frase in enumerate(bullets_docente[:4]):
            label = _LABELS_DOCENTE[i % len(_LABELS_DOCENTE)]
            blocos_docente.append(_bullet_docente(label, frase))
        intro_html = f'<p {ESTILO_P}>{intro_docente}</p>' if intro_docente else ""
        return intro_html + "".join(blocos_docente)

    elif tema_slug == "linhas-pesquisa":
        # Detectar se o conteúdo veio estruturado via gerar_conteudo_linhas_pesquisa()
        texto_raw = partes[0] if partes else ""
        conteudo_completo = "__PARAGRAFO_BREAK__".join(partes)

        if conteudo_completo.startswith("__LPES__"):
            estruturado = conteudo_completo[len("__LPES__"):]
            linhas_estrutura = [l.strip() for l in estruturado.splitlines() if l.strip()]

            intro_txt = ""
            linhas_pesq: List[tuple] = []
            fechamento_txt = ""

            for linha in linhas_estrutura:
                if linha.startswith("INTRO:"):
                    intro_txt = linha[len("INTRO:"):].strip()
                elif linha.startswith("LINHA:") and "|" in linha:
                    partes_linha = linha[len("LINHA:"):].split("|", 1)
                    nome_linha = partes_linha[0].strip()
                    desc_linha = partes_linha[1].strip()
                    linhas_pesq.append((nome_linha, desc_linha))
                elif linha.startswith("FECHAMENTO:"):
                    fechamento_txt = linha[len("FECHAMENTO:"):].strip()

            def _bullet_lpes(nome, descricao):
                return (
                    f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:10px;">'
                    f'<tr>'
                    f'<td width="20" valign="top" style="padding-top:2px;">'
                    f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:18px;margin:0;font-weight:bold;">&#8250;</p>'
                    f'</td>'
                    f'<td valign="top" style="border-bottom:1px solid #E8EEF4;padding-bottom:9px;">'
                    f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:13px;font-weight:bold;margin:0 0 2px 0;">{nome}</p>'
                    f'<p style="font-family:Arial,sans-serif;color:#5b5b5f;font-size:13px;margin:0;line-height:20px;">{descricao}</p>'
                    f'</td>'
                    f'</tr>'
                    f'</table>'
                )

            caixa_fechamento = ""
            if fechamento_txt:
                caixa_fechamento = (
                    f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-top:10px;">'
                    f'<tr>'
                    f'<td width="4" bgcolor="#4A7FB5" style="background-color:#4A7FB5;"></td>'
                    f'<td width="12"></td>'
                    f'<td bgcolor="#F0F6FF" style="background-color:#F0F6FF;padding:12px 14px 12px 0;">'
                    f'<p style="font-family:Arial,sans-serif;color:#3a3a3a;font-size:13px;margin:0;line-height:20px;">{fechamento_txt}</p>'
                    f'</td>'
                    f'</tr>'
                    f'</table>'
                )

            intro_html = f'<p {ESTILO_P}>{intro_txt}</p>' if intro_txt else ""
            bullets_html = "".join(_bullet_lpes(n, d) for n, d in linhas_pesq)
            return intro_html + bullets_html + caixa_fechamento

        # Fallback: formato simples (parágrafos normais ou conteúdo sem estrutura)
        _TERMOS_PESQ = [
            "pesquisa", "linha", "investiga\u00e7\u00e3o", "publica\u00e7\u00e3o", "publica\u00e7\u00f5es",
            "metodologia", "cient\u00edfico", "cient\u00edfica", "artigo", "doutorado",
            "tese", "disserta\u00e7\u00e3o", "acad\u00eamico", "acad\u00eamica", "laborat\u00f3rio",
        ]
        padroes_pesq = [_compilar_padrao_termo(t) for t in _TERMOS_PESQ]

        def _bullet_pesq_fallback(texto):
            texto_bold = _aplicar_destaque_com_placeholders(texto, padroes_pesq)
            return (
                f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:10px;">'
                f'<tr>'
                f'<td width="20" valign="top" style="padding-top:1px;">'
                f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:18px;margin:0;font-weight:bold;">&#8250;</p>'
                f'</td>'
                f'<td valign="top" style="border-bottom:1px solid #E8EEF4;padding-bottom:9px;">'
                f'<p style="font-family:Arial,sans-serif;color:#5b5b5f;font-size:13px;margin:0;line-height:20px;">{texto_bold}</p>'
                f'</td>'
                f'</tr>'
                f'</table>'
            )

        return "".join(_bullet_pesq_fallback(s) for s in sentencas if s)

    elif tema_slug == "video":
        # Bold no p1 com termos-chave
        _TERMOS_VID = [
            "programa", "forma\u00e7\u00e3o", "carreira", "excel\u00eancia", "diferencial",
            "metodologia", "corpo docente", "mercado", "experi\u00eancia", "aplica\u00e7\u00e3o",
            "pr\u00e1tica", "estrat\u00e9gico", "profissional", "acad\u00eamica",
        ]
        padroes_vid = [_compilar_padrao_termo(t) for t in _TERMOS_VID]
        p1_bold = _aplicar_destaque_com_placeholders(p1, padroes_vid)

        bullets_video = [s.strip() for s in re.split(r'(?<=[.!?])\s+', p2) if s.strip()]

        def _dash_item(texto):
            # Última frase "Assista ao vídeo..." ganha box azul destacado, sem traço.
            if re.search(r'assista\s+ao\s+v(?:i|í|\?+)deo', texto, re.IGNORECASE):
                return (
                    f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-top:6px;margin-bottom:7px;">'
                    f'<tr>'
                    f'<td width="4" bgcolor="#4A7FB5" style="background-color:#4A7FB5;"></td>'
                    f'<td width="12"></td>'
                    f'<td bgcolor="#F0F6FF" style="background-color:#F0F6FF;padding:10px 14px 10px 0;">'
                    f'<p style="font-family:Arial,sans-serif;color:#3a3a3a;font-size:13px;'
                    f'margin:0;line-height:20px;">{texto}</p>'
                    f'</td>'
                    f'</tr>'
                    f'</table>'
                )
            return (
                f'<table width="496" border="0" cellpadding="0" cellspacing="0" style="margin-bottom:7px;">'
                f'<tr>'
                f'<td width="18" valign="top">'
                f'<p style="font-family:Arial,sans-serif;color:#002D4B;font-size:14px;margin:0;font-weight:bold;">&mdash;</p>'
                f'</td>'
                f'<td valign="top">'
                f'<p style="font-family:Arial,sans-serif;color:#5b5b5f;font-size:13px;margin:0;line-height:19px;">{texto}</p>'
                f'</td>'
                f'</tr>'
                f'</table>'
            )

        dashes_html = "".join(_dash_item(s) for s in bullets_video if s)
        return (
            f'<p {ESTILO_P}>{p1_bold}</p>'
            + (dashes_html if dashes_html else f'<p {ESTILO_P}>{p2}</p>')
        )

    else:
        return "\n".join(f'<p {ESTILO_P}>{parte}</p>' for parte in partes)


def injetar_novo_html(sigla: str, titulo: str, texto_ia: str, is_mpgc: bool, requires_mpgc_table: bool, url_btn: str, txt_btn: str, alias_btn: str, url_video: str = "", url_thumb: str = "", is_video_tema: bool = False, tema_slug: str = "", nivel_cadastrado: bool = False, curso: dict = None) -> str:
    """Agrega todas as peças (Header específico, Quadro MPGC, Conteúdo Inteligente e SFMC End) num HTML pronto para Salesforce."""
    
    header_url = f"{HEADER_BASE}/{sigla}.png"
    titulo = corrigir_texto_utf8(titulo)
    texto_ia = corrigir_texto_utf8(texto_ia)
    txt_btn = corrigir_texto_utf8(txt_btn)
    
    # Montar blocos de parágrafo separados a partir do separador especial
    # Conteúdo __LPES__ e __DIFERENCIAIS__ (estruturados) são passados direto como uma só parte
    if texto_ia.startswith("__LPES__") or texto_ia.startswith("__DIFERENCIAIS__"):
        partes = [texto_ia]  # mantém prefixo para _renderizar_corpo_por_tema detectar
    elif "__PARAGRAFO_BREAK__" in texto_ia:
        partes = [p.strip() for p in texto_ia.split("__PARAGRAFO_BREAK__") if p.strip()]
    else:
        # Compatibilidade: tenta dividir por <br><br> herdado
        partes = [p.strip() for p in re.split(r'<br\s*/?><br\s*/?>', texto_ia, flags=re.IGNORECASE) if p.strip()]
        if not partes:
            partes = [texto_ia.strip()]

    blocos_p = _renderizar_corpo_por_tema(tema_slug, partes, sigla_curso=sigla, curso=curso)

    # Bloco Master
    html = f'''<!doctype html>
<html>
<head><meta charset="utf-8"><title>FGV - {titulo}</title></head>
<body bgcolor="#FFFFFF" leftmargin="0" topmargin="0" marginwidth="0" marginheight="0">
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td><img src="{header_url}" width="600" height="auto" alt="header" style="display: block; border: 0;"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="50"></td>
    <td width="500">
    <p style="font-family: Arial, sans-serif; color: #002D4B; font-size: 18px; font-weight: bold; margin: 0 0 16px 0; line-height: 26px;">{titulo}</p>
    <p style="font-family: Arial, sans-serif; color: #5b5b5f; font-size: 14px; margin: 0 0 14px 0; line-height: 21px;">Ol&aacute;, <strong style="color: {COR_AZUL_MARINHO};">%%Nome%%</strong>,</p>
    {blocos_p}
    </td>
    <td width="50"></td>
  </tr>
  <tr><td width="50" height="20"></td><td width="500"></td><td width="50"></td></tr>
</table>'''

    # Bloco Vídeo Condicional
    if is_video_tema and url_video and url_thumb:
        html += f'''
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
    <tr><td width="50"></td><td width="500" align="center"><a href="{url_video}" target="_blank" alias="CLIQUE_VIDEO"><img src="{url_thumb}" width="500" height="auto" alt="Assista ao Vídeo" style="display:block; border:0; margin: 15px 0;" /></a></td><td width="50"></td></tr>
</table>'''

    # Bloco Tabela MPGC
    if is_mpgc and requires_mpgc_table:
        html += "\n" + QUADRO_MPGC

    # Contato Telefônico Footer
    contato_footer = f"""<table width="600" border="0" cellspacing="0" cellpadding="0" align="center" bgcolor="#dbe1e4">
<tr><td width="50" height="20"></td><td width="320"></td><td width="30"></td><td width="150"></td><td width="50"></td></tr>
<tr>
  <td width="50"></td>
  <td width="300" align="left"><p style="font-family: Arial, sans-serif; color: #003a78; font-size: 16px; line-height: 23px; margin: 0;">Caso haja d&uacute;vidas, voc&ecirc; poder&aacute; entrar em contato com a FGV pelo e-mail <a href="mailto:faleconosco@fgv.br" style="color: #002d4b;"><strong>faleconosco@fgv.br</strong></a> ou pelo telefone <strong style="color: #002d4b;">0800-334-4444</strong></p></td>
  <td width="50"></td>
  <td width="150"><a href="{WHATSAPP_URL}" target="_blank" alias="CONTATO_WHATSAPP"><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/8139_mestradao/images/tulio.png" width="150" height="auto" style="display: block; border: 0;"/></a></td>
  <td width="50"></td>
</tr>
<tr><td width="50" height="20"></td><td width="320"></td><td width="30"></td><td width="150"></td><td width="50"></td></tr>
</table>"""

    # Fechando Layout
    # Frase de conversão para N3 (Cadastrados) antes do botão CTA
    frase_conversao_n3 = ""
    if nivel_cadastrado:
        frase_conversao_n3 = f'''
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="10"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="50"></td>
    <td width="500">
    <p style="font-family: Arial, sans-serif; color: #002D4B; font-size: 14px; font-weight: bold; margin: 0 0 6px 0; line-height: 21px; text-align: center;">Aproveite essa oportunidade e garanta j&aacute; sua vaga:</p>
    </td>
    <td width="50"></td>
  </tr>
</table>'''

    html += frase_conversao_n3 + f'''
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
  <tr>
    <td width="150"></td>
    <td width="300" height="45" bgcolor="#002D4D"><p style="font-family: Arial, sans-serif; font-size: 16px; line-height: 45px; margin: 0; text-align: center;">
    <strong><a href="{url_btn}" target="_blank" style="text-decoration: none; color: #FFFFFF;" alias="{alias_btn}">{txt_btn}</a></strong></p></td>
    <td width="150"></td>
  </tr>
  <tr><td width="50" height="30"></td><td width="500"></td><td width="50"></td></tr>
</table>
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td width="50"></td><td width="500" height="1" bgcolor="#002D4D"></td><td width="50"></td></tr>
  <tr><td width="50" height="40"></td><td width="500"></td><td width="50"></td></tr>
</table>
{contato_footer}
<table width="600" border="0" cellpadding="0" cellspacing="0" align="center">
  <tr><td height="30"></td></tr>
  <tr><td><img src="https://www18.fgv.br/mailing/_EXT/2025/RJ/PRESIDENCIA/10268_mestrado/DPE/inscricao/images/footer.png" width="600" height="auto" style="display: block; border: 0;"/></td></tr>
</table>
{SFMC_TRACKING_FOOTER}
</body>
</html>'''
    return corrigir_texto_utf8(html)

def calc_url_engajados(link_curso: str, sigla: str, tema: str) -> str:
    sep = "&" if "?" in link_curso else "?"
    return f"{link_curso}{sep}utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_{sigla}&utm_content={tema}"

def calc_url_cadastrados(sigla: str, tema: str) -> str:
    return f"https://processoseletivo.fgv.br/ACOMPANHAMENTO/{sigla}?utm_source=salesforce&utm_medium=email&utm_campaign=br_mestrado-unificado_{sigla}&utm_content={tema}"

# ============================================================================
# HELPER: extrai texto de HTML já gerado para contexto do WhatsApp
# ============================================================================
def _extrair_texto_html_para_wa(caminho_html: str) -> str:
    """Lê um HTML já gerado e retorna texto limpo para usar como contexto no WA."""
    if not os.path.exists(caminho_html):
        return ""
    try:
        with open(caminho_html, "r", encoding="utf-8") as f:
            html = f.read()
        # Preservar texto de tags de destaque
        html = re.sub(r'<strong[^>]*>(.*?)</strong>', r'\1', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<em[^>]*>(.*?)</em>', r'\1', html, flags=re.DOTALL | re.IGNORECASE)
        # Remover todas as demais tags
        texto = re.sub(r'<[^>]+>', ' ', html)
        # Resolver entidades HTML comuns
        texto = texto.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&aacute;', 'á')
        texto = texto.replace('&eacute;', 'é').replace('&iacute;', 'í').replace('&oacute;', 'ó')
        texto = texto.replace('&uacute;', 'ú').replace('&atilde;', 'ã').replace('&otilde;', 'õ')
        texto = texto.replace('&ccedil;', 'ç').replace('&mdash;', '-').replace('&ndash;', '-')
        texto = re.sub(r'\s+', ' ', texto).strip()
        return texto[:900]
    except Exception as e:
        print(f"    [AVISO] Falha ao ler HTML existente: {e}")
        return ""


# ============================================================================
# MAIN ORCHESTRATOR
# ============================================================================
def main():
    inicio_total = time.perf_counter()
    print("=" * 70)
    print("FLUXO MOMENTO 2 — V2.0 SCRAPER (Dinâmico + SFMC + Excel DB)")
    print("=" * 70)

    client = configurar_openai()
    if not client: return
    
    # Pre carregar todos os links da planilha (Evitando parse multiplo do excel)
    load_excel_db()

    # Estrutura de Diretorios base dentro de N2/N3_MOMENTO2
    # EMAIL/{sigla}, WHATSAPP/{sigla} e SMS/{sigla} ficam todos dentro da mesma raiz
    for nivel in [PASTA_N2, PASTA_N3]:
        for ch in ["EMAIL", "WHATSAPP", "SMS"]:
            os.makedirs(os.path.join(nivel, ch), exist_ok=True)

    cursos_filtrados = cursos_from_excel
    if CURSOS_ATIVOS:
        cursos_filtrados = [c for c in cursos_from_excel if c["sigla"].upper() in {s.upper() for s in CURSOS_ATIVOS}]
        print(f"[FILTRO] Processando apenas {len(cursos_filtrados)} curso(s) ativo(s): {', '.join(CURSOS_ATIVOS)}")

    for c in cursos_filtrados:
        sigla = c["sigla"].upper()
        print(f"\n>> Inicializando Pipeline de Criação WebScrape p/ Curso: {sigla}")
        
        db_info = cache_excel.get(sigla, {})
        link_oficial = db_info.get("link_curso", c.get("link_curso", ""))
        link_inscricao = db_info.get("link_inscricao", c.get("link_inscricao", "https://mestrado-doutorado.fgv.br/"))
        
        vid_url = db_info.get("url_video", "")
        vid_thumb = db_info.get("url_thumb", "")
        
        # Scrape na hora
        texto_site = fetch_course_page(link_oficial)
        texto_site = corrigir_carga_horaria_mpgc(sigla, texto_site)
        if sigla == "MPGC":
            texto_site = remover_linhas_de_atuacao_mpgc(texto_site)
        if len(texto_site) < 100:
            print(f"      [AVISO N/A] Sigla {sigla}: site com pouco conteúdo ou bloqueado. Textos serão marcados como N/A.")
            texto_site = None

        temas = TEMAS_PROFISSIONAL if c["tipo"] == "profissional" else TEMAS_ACADEMICO
        if TEMAS_FILTRO:
            temas = [t for t in temas if t["tema"] in TEMAS_FILTRO]
        is_mpgc = sigla == "MPGC"

        # ── MODO WA: lê HTMLs existentes, gera só WhatsApp e avança pro próximo curso
        if MODO_SOMENTE_WA:
            print(f"  [MODO WA] Gerando WhatsApp a partir dos HTMLs existentes...")
            for t in temas:
                tema_display = t["display"]
                tema_slug = t["tema"]
                print(f"    -- Tema: {tema_display}")
                for nivel_flag, env_folder, nivel_nome in [
                    (False, PASTA_N2, "Engajados"),
                    (True,  PASTA_N3, "Cadastrados"),
                ]:
                    base_fname = f"MU_M2-{sigla}_262_26331_{tema_slug}_{nivel_nome}_V0_Regular"
                    caminho_html = os.path.join(env_folder, "EMAIL", sigla, f"{base_fname}.html")
                    texto_contexto = _extrair_texto_html_para_wa(caminho_html)
                    if not texto_contexto:
                        print(f"      [SKIP] HTML não encontrado: {caminho_html}")
                        continue
                    wa_txt, _ = gerar_wa_e_sms(
                        client, c, tema_display, nivel_nome, texto_contexto,
                        nivel_cadastrado=nivel_flag,
                        tema_slug=tema_slug,
                    )
                    import docx
                    pasta_wa_sigla = os.path.join(env_folder, "WHATSAPP", sigla)
                    os.makedirs(pasta_wa_sigla, exist_ok=True)
                    doc = docx.Document()
                    for linha in corrigir_texto_utf8(wa_txt).split('\n'):
                        doc.add_paragraph(linha)
                    doc.save(os.path.join(pasta_wa_sigla, f"{base_fname}.docx"))
                    print(f"      [OK] {base_fname}.docx salvo.")
            continue  # próximo curso, sem scraping nem HTML

        for t in temas:
            tema_display = t["display"]
            tema_slug = t["tema"]
            print(f"  -- Compilando Tema: {tema_display} ... ")

            if tema_slug == "video":
                if texto_site:
                    texto_ia = gerar_conteudo_video(client, c, texto_site)
                else:
                    texto_ia = f"<em>[N/A — conteúdo do site de {sigla} não pôde ser extraído. Revisar manualmente.]</em>"
            elif tema_slug == "linhas-pesquisa":
                if texto_site:
                    texto_ia = gerar_conteudo_linhas_pesquisa(client, c, texto_site)
                else:
                    texto_ia = f"<em>[N/A — conteúdo do site de {sigla} não pôde ser extraído. Revisar manualmente.]</em>"
            else:
                if texto_site:
                    texto_ia = gerar_conteudo_email(client, c, tema_display, texto_site, tema_slug=tema_slug)
                else:
                    texto_ia = f"<em>[N/A — conteúdo do site de {sigla} não pôde ser extraído. Revisar manualmente.]</em>"
            # Pular pipeline de pós-processamento para conteúdo estruturado (__LPES__ e __DIFERENCIAIS__)
            if not texto_ia.startswith("__LPES__") and not texto_ia.startswith("__DIFERENCIAIS__"):
                texto_ia = _aplicar_regras_editoriais_texto(texto_ia, c)
                texto_ia = _revisar_qualidade_textual(texto_ia, c, tema_display)
                texto_ia = destacar_termos_importantes(texto_ia, c)

            req_mpgc_table = is_mpgc  # Apenas MPGC exibe o quadro de linhas.

            # Gerar para as Duas Abordagens Psicológicas N2 e N3 (Diferem no Call to Action)
            for nivel_flag, env_folder, nivel_nome in [(False, PASTA_N2, "Engajados"), (True, PASTA_N3, "Cadastrados")]:
                # Título diferenciado por nível (N3 com foco em conversão)
                titulo_h1 = corrigir_texto_utf8(gerar_titulo_html(c, tema_slug, tema_display, nivel_cadastrado=nivel_flag))

                # Definir Botão
                link_n2_base = (link_oficial or "").strip()
                if not link_n2_base:
                    link_n2_base = (link_inscricao or "").strip()
                if not link_n2_base:
                    link_n2_base = "https://mestrado-doutorado.fgv.br/"
                if link_n2_base and not link_n2_base.startswith("http"):
                    link_n2_base = "https://" + link_n2_base.lstrip("/")

                url_btn = calc_url_cadastrados(sigla, tema_slug) if nivel_flag else calc_url_engajados(link_n2_base, sigla, tema_slug)
                txt_btn = "FINALIZE SUA INSCRIÇÃO" if nivel_flag else "INSCREVA-SE"
                alias_btn = f"{txt_btn.replace(' ', '_')}_{tema_slug.replace('-', '_')}"

                # Render HTML
                html_code = injetar_novo_html(
                    sigla=sigla,
                    titulo=titulo_h1,
                    texto_ia=texto_ia,
                    is_mpgc=is_mpgc,
                    requires_mpgc_table=req_mpgc_table,
                    url_btn=url_btn,
                    txt_btn=txt_btn,
                    alias_btn=alias_btn,
                    url_video=vid_url,
                    url_thumb=vid_thumb,
                    is_video_tema=(tema_slug == "video"),
                    tema_slug=tema_slug,
                    nivel_cadastrado=nivel_flag,
                    curso=c,
                )

                # Render SMS & WA (passa texto_html + nivel para coerência e CTA correto)
                wa_txt, sms_txt = gerar_wa_e_sms(
                    client, c, tema_display, nivel_nome, texto_ia,
                    nivel_cadastrado=nivel_flag,
                    tema_slug=tema_slug,
                )

                # Salvar arquivos
                base_fname = f"MU_M2-{sigla}_262_26331_{tema_slug}_{nivel_nome}_V0_Regular"

                # EMAIL — subpasta por sigla dentro de N2/N3_MOMENTO2
                pasta_email_sigla = os.path.join(env_folder, "EMAIL", sigla)
                os.makedirs(pasta_email_sigla, exist_ok=True)
                with open(os.path.join(pasta_email_sigla, f"{base_fname}.html"), "w", encoding="utf-8") as fe:
                    fe.write(corrigir_texto_utf8(html_code))

                # WHATSAPP - subpasta por sigla dentro de N2/N3_MOMENTO2/WHATSAPP
                import docx
                pasta_wa_sigla = os.path.join(env_folder, "WHATSAPP", sigla)
                os.makedirs(pasta_wa_sigla, exist_ok=True)
                doc = docx.Document()
                for linha in corrigir_texto_utf8(wa_txt).split('\n'):
                    doc.add_paragraph(linha)
                doc.save(os.path.join(pasta_wa_sigla, f"{base_fname}.docx"))

                # SMS - subpasta por sigla dentro de N2/N3_MOMENTO2/SMS
                pasta_sms_sigla = os.path.join(env_folder, "SMS", sigla)
                os.makedirs(pasta_sms_sigla, exist_ok=True)
                with open(os.path.join(pasta_sms_sigla, f"{base_fname}.txt"), "w", encoding="utf-8") as fs:
                    fs.write(corrigir_texto_utf8(sms_txt))

                # Cópia plana para preview (só quando TEMAS_FILTRO ativo)
                if TEMAS_FILTRO:
                    nivel_label = "N2" if not nivel_flag else "N3"
                    preview_dir = os.path.join("PREVIEW_DIFERENCIAIS", nivel_label)
                    os.makedirs(preview_dir, exist_ok=True)
                    with open(os.path.join(preview_dir, f"{base_fname}.html"), "w", encoding="utf-8") as fp:
                        fp.write(corrigir_texto_utf8(html_code))

    print(f"\nFluxo V2 (Crawler) Concluído em {time.perf_counter() - inicio_total:.1f}s.")

if __name__ == "__main__":
    main()

      
