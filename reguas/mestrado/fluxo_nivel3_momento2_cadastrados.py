#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fluxo Nivel III - Momento 2 (Cadastrados) | Detalhes do Curso
=============================================================

Este fluxo gera os HTMLs do Nivel III / Momento 2 para os cursos
listados, organizados por praca (Sao Paulo, Rio de Janeiro, Brasilia).

Funcionalidades:
- Execucao opcional dos agentes geradores de HTML base.
- Leitura da planilha para obter dados dos cursos.
- Montagem dos HTMLs finais com CTA, link e alias ajustados.
- Organizacao em subpastas por praca.
- Relatorio detalhado ao final.

Pre-requisitos:
- Dependencias Python necessarias para os agentes (ex.: pandas, openpyxl).
- Chave OpenAI valida (quando o agente exigir).
- Planilha "Banco_de_videos_e_thumbs_Mestradao.xlsx" com aba "Programas".
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import threading
from datetime import datetime
import unicodedata
from typing import Dict, List, Optional, Tuple

import openpyxl

# Forcar saida em tempo real (sem buffer)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)


# =========================
# CONFIGURAÇÕES
# =========================

PLANILHA = "Banco_de_videos_e_thumbs_Mestradao.xlsx"
ABA_PROGRAMAS = "Programas"

PASTA_SAIDA = "HTML_MOMENTO2_CADASTRADOS"

CTA_TEXTO = "Finalize sua inscri&ccedil;&atilde;o"
CTA_ALIAS = "Clique_%%Sigla%%"

TIMEOUT_AGENTE = 600  # 10 minutos por agente

# Pastas de origem por seção
SECOES = [
    ("DIFERENCIAIS", "HTML_DIFERE"),
    ("CORPO_DOCENTE", "HTML_CORPO_DOCENTE"),
    ("CARREIRA_ACADEMICA", "HTML_CARREIRA_ACADEMICA"),
    ("GRADE_CURRICULAR", "HTML_GRADE_CURRICULAR"),
    ("ENCANTAMENTO", "HTML_ENCANTAMENTO"),
    ("INTERNACIONALIZACAO", "HTML_INTERNACIONALIZACAO"),
]

SECAO_DISPLAY = {
    "DIFERENCIAIS": "Diferenciais",
    "CORPO_DOCENTE": "Corpo Docente & Pesquisa",
    "CARREIRA_ACADEMICA": "Carreira Academica",
    "GRADE_CURRICULAR": "Grade Curricular",
    "ENCANTAMENTO": "Encantamento",
    "INTERNACIONALIZACAO": "Internacionalizacao",
    "VIDEO": "Video",
}

PASTAS_VIDEO = [
    "HTML_VIDEO_ENCONTROS",
    "HTML_VIDEOS",
]

# Agentes responsaveis por gerar os HTMLs base
AGENTES = [
    ("DIFERENCIAIS", "agente_altera_html_2_diferen 1.py"),
    ("CORPO_DOCENTE", "agente_html_corpodocente_8.py"),
    ("CARREIRA_ACADEMICA", "agente_html_carreiraacademica_9.py"),
    ("GRADE_CURRICULAR", "agente_html_gradecurricular_5.py"),
    ("ENCANTAMENTO", "agente_html_encantamento_7.py"),
    ("INTERNACIONALIZACAO", "agente_html_internacionalizacao_11.py"),
    ("VIDEO_ENCONTROS", "agente_altera_html_3_video_enc.py"),
    ("VIDEOS", "agente_html_videos.py"),
]

# Siglas organizadas por praca
SIGLAS_POR_PRACA = {
    "SAO_PAULO": [
        "MPGC", "MPGPP", "DPA", "MPGI", "DPGPP", "MPA", "CMAE", "CDAE",
        "CMAPG", "CDAPG", "MPRI", "MPE", "DPE", "CMEE", "CDEE", "MD",
        "DAD", "MPD", "DPD",
    ],
    "RIO_DE_JANEIRO": [
        "MPDNA", "MIM", "MGE", "DPAP", "MPAP", "MFEEM", "DPEF", "CMEAN",
        "CDE", "MADR", "DADR", "CMMI", "DMM", "MARJ", "DARJ", "CMH",
        "CDH", "DPBCP", "MPB", "MPCDC",
    ],
    "BRASILIA": [
        "MPPG", "MPEB", "CDEB",
    ],
}

PRACA_LABELS = {
    "SAO_PAULO": "SAO PAULO",
    "RIO_DE_JANEIRO": "RIO DE JANEIRO",
    "BRASILIA": "BRASILIA",
}

# Lista flat derivada (para compatibilidade)
SIGLAS_ALVO = []
for _siglas in SIGLAS_POR_PRACA.values():
    SIGLAS_ALVO.extend(_siglas)

# Correcoes de sigla (quando o usuario escreve diferente da planilha)
SIGLA_ALIASES = {
    "CMMI": "CMMMI",  # Planilha usa CMMMI
}

# Override de URL de CTA por sigla (cursos com link especifico fora do padrao processoseletivo)
CTA_URL_OVERRIDE: Dict[str, str] = {
    "CDEB": "https://mestrado-doutorado.fgv.br/curso/doutorado-profissional/brasilia/economia",
}


# =========================
# UTILITÁRIOS
# =========================

def _normalize(txt: str) -> str:
    if txt is None:
        return ""
    txt = str(txt)
    txt = unicodedata.normalize("NFKD", txt)
    txt = txt.encode("ascii", "ignore").decode("ascii")
    txt = txt.lower()
    txt = re.sub(r"[^a-z0-9]+", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _pastas_origem_tem_conteudo() -> bool:
    """Verifica se as pastas de origem ja possuem HTMLs."""
    for _, pasta in SECOES:
        if os.path.isdir(pasta):
            htmls = [f for f in os.listdir(pasta) if f.lower().endswith(".html")]
            if htmls:
                return True
    return False


def _mostrar_pastas_existentes() -> None:
    """Mostra quais pastas de origem ja possuem HTMLs."""
    print("[INFO] Pastas com conteudo:")
    for _, pasta in SECOES:
        if os.path.isdir(pasta):
            n = len([f for f in os.listdir(pasta) if f.lower().endswith(".html")])
            if n > 0:
                print(f"  - {pasta}: {n} arquivos HTML", flush=True)
    for pasta in PASTAS_VIDEO:
        if os.path.isdir(pasta):
            n = len([f for f in os.listdir(pasta) if f.lower().endswith(".html")])
            if n > 0:
                print(f"  - {pasta}: {n} arquivos HTML", flush=True)


def _executar_agentes() -> Dict[str, List[Dict[str, str]]]:
    print("\n" + "=" * 70, flush=True)
    print("GERANDO HTMLS BASE COM OS AGENTES", flush=True)
    print("=" * 70, flush=True)

    resultados: List[Dict[str, str]] = []

    def _ler_pipe(pipe, buffer: List[str], prefixo: str = "") -> None:
        for linha in iter(pipe.readline, ""):
            buffer.append(linha)
            if prefixo:
                print(f"{prefixo}{linha}", end="", flush=True)
            else:
                print(linha, end="", flush=True)
        pipe.close()

    for idx, (nome, script) in enumerate(AGENTES, 1):
        inicio = time.perf_counter()
        print(f"\n[AGENTE {idx}/{len(AGENTES)}] {nome} -> {script}", flush=True)

        if not os.path.exists(script):
            print(f"  [SKIP] arquivo nao encontrado ({script})", flush=True)
            resultados.append({
                "agente": nome,
                "status": "skip",
                "detalhe": "arquivo nao encontrado",
                "duracao_s": 0.0,
                "stdout": "",
                "stderr": "",
            })
            continue

        try:
            process = subprocess.Popen(
                [sys.executable, script],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
        except Exception as exc:
            resultados.append({
                "agente": nome,
                "status": "erro",
                "detalhe": str(exc),
                "duracao_s": round(time.perf_counter() - inicio, 2),
                "stdout": "",
                "stderr": str(exc),
            })
            continue

        stdout_buf: List[str] = []
        stderr_buf: List[str] = []
        t_out = threading.Thread(target=_ler_pipe, args=(process.stdout, stdout_buf))
        t_err = threading.Thread(target=_ler_pipe, args=(process.stderr, stderr_buf, "[stderr] "))
        t_out.start()
        t_err.start()

        try:
            returncode = process.wait(timeout=TIMEOUT_AGENTE)
        except subprocess.TimeoutExpired:
            print(f"  [TIMEOUT] Agente {nome} excedeu {TIMEOUT_AGENTE}s - encerrando...", flush=True)
            process.kill()
            process.wait()
            t_out.join(timeout=5)
            t_err.join(timeout=5)
            resultados.append({
                "agente": nome,
                "status": "timeout",
                "detalhe": f"excedeu {TIMEOUT_AGENTE}s",
                "duracao_s": round(time.perf_counter() - inicio, 2),
                "stdout": "".join(stdout_buf),
                "stderr": "".join(stderr_buf),
            })
            continue

        t_out.join()
        t_err.join()
        duracao = round(time.perf_counter() - inicio, 2)

        if returncode != 0:
            resultados.append({
                "agente": nome,
                "status": "falha",
                "detalhe": f"retorno {returncode}",
                "duracao_s": duracao,
                "stdout": "".join(stdout_buf),
                "stderr": "".join(stderr_buf),
            })
        else:
            resultados.append({
                "agente": nome,
                "status": "ok",
                "detalhe": "",
                "duracao_s": duracao,
                "stdout": "".join(stdout_buf),
                "stderr": "".join(stderr_buf),
            })
            print(f"  [OK] Concluido em {duracao}s", flush=True)

    falhas = [r for r in resultados if r["status"] in {"erro", "falha", "timeout"}]
    if falhas:
        print("\n[AVISO] Um ou mais agentes falharam:", flush=True)
        for item in falhas:
            detalhe = f" ({item['detalhe']})" if item["detalhe"] else ""
            print(f"  - {item['agente']}: {item['status']}{detalhe}", flush=True)

    return {"resultados": resultados}


def _carregar_programas() -> List[Dict[str, str]]:
    if not os.path.exists(PLANILHA):
        raise FileNotFoundError(f"Planilha nao encontrada: {PLANILHA}")

    wb = openpyxl.load_workbook(PLANILHA, read_only=True, data_only=True)
    if ABA_PROGRAMAS not in wb.sheetnames:
        raise ValueError(f"Aba '{ABA_PROGRAMAS}' nao encontrada na planilha.")

    ws = wb[ABA_PROGRAMAS]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []

    header = [str(h).strip() if h is not None else "" for h in rows[0]]
    col_map = {h: i for i, h in enumerate(header) if h}

    def col(name: str) -> Optional[int]:
        return col_map.get(name)

    idx_sigla = col("SIGLA")
    idx_nome = col("Nome do Programa")
    idx_praca = col("PRAÇA")
    idx_video = col("URL VÍDEO (Gerências)")

    programas = []
    for row in rows[1:]:
        if idx_sigla is None or idx_nome is None or idx_praca is None:
            continue
        sigla = row[idx_sigla]
        if not sigla:
            continue
        sigla = str(sigla).strip().upper()
        sigla = SIGLA_ALIASES.get(sigla, sigla)
        raw_video = row[idx_video] if idx_video is not None else None
        raw_video_str = str(raw_video).strip().lower() if raw_video is not None else ""
        tem_video = bool(raw_video_str) and raw_video_str not in {"nan", "none"}

        programas.append({
            "sigla": sigla,
            "nome": str(row[idx_nome]).strip() if row[idx_nome] else "",
            "praca": str(row[idx_praca]).strip() if row[idx_praca] else "",
            "tem_video": tem_video,
        })

    return programas


def _encontrar_html_base(
    pasta: str,
    nome: str,
    praca: str,
    sigla: str,
    conflitos: Optional[List[str]] = None,
) -> Optional[str]:
    if not os.path.isdir(pasta):
        return None

    nome_norm = _normalize(nome)
    praca_norm = _normalize(praca)
    sigla_norm = _normalize(sigla)

    arquivos = [f for f in os.listdir(pasta) if f.lower().endswith(".html")]
    if not arquivos:
        return None

    # 1) Tentar casar por nome + praça
    candidatos = []
    for f in arquivos:
        base_norm = _normalize(os.path.splitext(f)[0])
        if nome_norm and nome_norm in base_norm and praca_norm and praca_norm in base_norm:
            candidatos.append(f)

    if candidatos:
        if conflitos is not None and len(candidatos) > 1:
            conflitos.append(
                f"Conflito {pasta}: multiplos arquivos por nome/praca para {sigla} ({praca})"
            )
        # Preferir o mais "curto" (evita pegar variacoes/sublinhas)
        return min(candidatos, key=len)

    # 2) Tentar casar por sigla
    candidatos = []
    for f in arquivos:
        base_norm = _normalize(os.path.splitext(f)[0])
        if sigla_norm and sigla_norm in base_norm:
            candidatos.append(f)

    if candidatos:
        if conflitos is not None and len(candidatos) > 1:
            conflitos.append(
                f"Conflito {pasta}: multiplos arquivos por sigla para {sigla} ({praca})"
            )
        return min(candidatos, key=len)

    return None


def _encontrar_html_video(
    nome: str,
    praca: str,
    sigla: str,
    conflitos: Optional[List[str]] = None,
) -> Optional[Tuple[str, str]]:
    for pasta in PASTAS_VIDEO:
        if not os.path.isdir(pasta):
            continue
        arquivos = [f for f in os.listdir(pasta) if f.lower().endswith(".html")]
        if not arquivos:
            continue

        # Preferir por sigla em HTML_VIDEOS
        if pasta == "HTML_VIDEOS":
            prefix = f"video_{sigla.lower()}_"
            candidatos = [f for f in arquivos if f.lower().startswith(prefix)]
            if candidatos:
                if conflitos is not None and len(candidatos) > 1:
                    conflitos.append(
                        f"Conflito {pasta}: multiplos videos para {sigla} ({praca})"
                    )
                return pasta, min(candidatos, key=len)

        # Fallback: casar por nome + praça
        match = _encontrar_html_base(pasta, nome, praca, sigla, conflitos)
        if match:
            return pasta, match

    return None


def _tema_utm(secao: str) -> str:
    mapa = {
        "DIFERENCIAIS": "diferenciais",
        "CORPO_DOCENTE": "corpo-docente",
        "CARREIRA_ACADEMICA": "carreira-academica",
        "GRADE_CURRICULAR": "grade-curricular",
        "ENCANTAMENTO": "encantamento",
        "INTERNACIONALIZACAO": "internacionalizacao",
        "VIDEO": "video",
    }
    return mapa.get(secao.upper(), _normalize(secao).replace(" ", "-"))


def _cta_url(tema: str, override_url: Optional[str] = None) -> str:
    if override_url:
        return override_url
    return (
        "https://processoseletivo.fgv.br/ACOMPANHAMENTO/%%SIGLA%%"
        "?utm_source=salesforce&utm_medium=email"
        "&utm_campaign=br_mestrado-unificado_%%SIGLA%%"
        f"&utm_content={tema}"
    )


def _atualizar_cta(html: str, tema: str, sigla: Optional[str] = None) -> str:
    override_url = CTA_URL_OVERRIDE.get(sigla.upper(), None) if sigla else None
    url = _cta_url(tema, override_url)

    def _repl(match: re.Match) -> str:
        abertura = match.group(1).rstrip()
        resto = match.group(2)
        fechamento = match.group(3)
        # Remover alias antigo se existir
        abertura = re.sub(r'\s+alias="[^"]*"', "", abertura, flags=re.IGNORECASE)
        resto = re.sub(r'\s+alias="[^"]*"', "", resto, flags=re.IGNORECASE)
        return f'{abertura} href="{url}" alias="{CTA_ALIAS}"{resto}{CTA_TEXTO}{fechamento}'

    # Atualizar href e alias em CTAs com texto "INSCREVA-SE" ou variantes
    html = re.sub(
        r'(<a\b[^>]*?)\s+href="[^"]*"(.*?>\s*)(?:INSCREVA-SE|FINALIZE SUA INSCRICAO|Finalize sua inscricao|Finalize sua inscri&ccedil;&atilde;o)(\s*</a>)',
        _repl,
        html,
        flags=re.IGNORECASE,
    )

    # Garantir texto final do CTA
    html = re.sub(
        r'(INSCREVA-SE|FINALIZE SUA INSCRICAO|Finalize sua inscricao|Finalize sua inscri&ccedil;&atilde;o)',
        CTA_TEXTO,
        html,
        flags=re.IGNORECASE,
    )
    return html


def _salvar_html(destino: str, html: str) -> bool:
    try:
        with open(destino, "w", encoding="utf-8") as f:
            f.write(html)
        return True
    except Exception:
        return False


# =========================
# FLUXO PRINCIPAL
# =========================

def main() -> None:
    print("=" * 70, flush=True)
    print("FLUXO NIVEL III - MOMENTO 2 (CADASTRADOS)", flush=True)
    print("=" * 70, flush=True)

    # ---- Verificar se os HTMLs base ja existem ----
    if _pastas_origem_tem_conteudo():
        print("\n[INFO] As pastas de origem ja possuem HTMLs base.", flush=True)
        _mostrar_pastas_existentes()
        resposta = input("\nDeseja re-executar os agentes? (S/N) [N]: ").strip().upper()
        if resposta == "S":
            rel_agentes = _executar_agentes()
        else:
            print("[INFO] Pulando execucao dos agentes.\n", flush=True)
            rel_agentes = {"resultados": []}
    else:
        print("\n[INFO] Pastas de origem sem HTMLs. Executando agentes...", flush=True)
        rel_agentes = _executar_agentes()

    # ---- Criar pastas de saida ----
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    for praca_key in SIGLAS_POR_PRACA:
        os.makedirs(os.path.join(PASTA_SAIDA, praca_key), exist_ok=True)

    # ---- Carregar programas da planilha ----
    programas = _carregar_programas()
    if not programas:
        print("[ERRO] Nenhum curso encontrado na planilha.", flush=True)
        return

    # Indexar por sigla normalizada
    prog_por_sigla: Dict[str, Dict] = {}
    for p in programas:
        key = _normalize(p["sigla"])
        if key not in prog_por_sigla:
            prog_por_sigla[key] = p

    # ---- Variaveis de controle ----
    total_gerados = 0
    total_esperado = 0
    conflitos: List[str] = []
    faltas: List[Dict[str, str]] = []
    falhas_salvar: List[Dict[str, str]] = []
    videos_sem_url: List[str] = []
    cursos_info: Dict[str, Dict] = {}
    nao_encontrados: List[str] = []
    resultados_por_praca: Dict[str, Dict[str, int]] = {}

    # ---- Processar por praca ----
    for praca_key, siglas in SIGLAS_POR_PRACA.items():
        praca_label = PRACA_LABELS.get(praca_key, praca_key)
        subpasta = os.path.join(PASTA_SAIDA, praca_key)

        print(f"\n{'=' * 70}", flush=True)
        print(f"  {praca_label}", flush=True)
        print(f"{'=' * 70}", flush=True)

        gerados_praca = 0
        esperado_praca = 0
        num = 0

        for sigla_original in siglas:
            sigla_busca = SIGLA_ALIASES.get(sigla_original, sigla_original)
            sigla_norm = _normalize(sigla_busca)
            curso = prog_por_sigla.get(sigla_norm)

            if not curso:
                print(f"\n  [AVISO] {sigla_original}: nao encontrado na planilha", flush=True)
                nao_encontrados.append(sigla_original)
                continue

            num += 1
            sigla = curso["sigla"]
            nome = curso["nome"]
            praca = curso["praca"]

            cursos_info[sigla_original] = {
                "sigla_planilha": sigla,
                "nome": nome,
                "praca": praca,
                "praca_key": praca_key,
                "secoes_ok": [],
                "secoes_faltantes": [],
                "video_ok": False,
                "video_faltante": None,
                "falhas_salvar": [],
            }

            print(f"\n  {num}. {sigla_original} | {nome}", flush=True)

            # ---- Secoes principais ----
            for secao, pasta in SECOES:
                esperado_praca += 1
                tema = _tema_utm(secao)
                display = SECAO_DISPLAY.get(secao, secao)

                origem = _encontrar_html_base(pasta, nome, praca, sigla, conflitos)
                if not origem:
                    print(f"     [-] {display}", flush=True)
                    cursos_info[sigla_original]["secoes_faltantes"].append(secao)
                    faltas.append({
                        "sigla": sigla_original,
                        "secao": secao,
                        "motivo": f"HTML base nao encontrado em {pasta}",
                    })
                    continue

                origem_path = os.path.join(pasta, origem)
                with open(origem_path, "r", encoding="utf-8") as f:
                    html = f.read()

                html = _atualizar_cta(html, tema, sigla=sigla_original)

                nome_saida = f"MU_M2-{sigla_original}_262_26331_{tema}_Cadastrados_V0_Regular.html"
                destino = os.path.join(subpasta, nome_saida)

                if _salvar_html(destino, html):
                    gerados_praca += 1
                    print(f"     [OK] {display}", flush=True)
                    cursos_info[sigla_original]["secoes_ok"].append(secao)
                else:
                    print(f"     [ERRO] {display} - falha ao salvar", flush=True)
                    cursos_info[sigla_original]["falhas_salvar"].append(secao)
                    falhas_salvar.append({
                        "sigla": sigla_original,
                        "secao": secao,
                        "arquivo": nome_saida,
                    })

            # ---- Video ----
            if curso["tem_video"]:
                esperado_praca += 1
                encontrado = _encontrar_html_video(nome, praca, sigla, conflitos)
                if encontrado:
                    pasta_v, arquivo_v = encontrado
                    origem_path = os.path.join(pasta_v, arquivo_v)
                    with open(origem_path, "r", encoding="utf-8") as f:
                        html = f.read()

                    tema_video = _tema_utm("VIDEO")
                    html = _atualizar_cta(html, tema_video, sigla=sigla_original)

                    nome_saida = f"MU_M2-{sigla_original}_262_26331_{tema_video}_Cadastrados_V0_Regular.html"
                    destino = os.path.join(subpasta, nome_saida)

                    if _salvar_html(destino, html):
                        gerados_praca += 1
                        print(f"     [OK] Video", flush=True)
                        cursos_info[sigla_original]["video_ok"] = True
                    else:
                        print(f"     [ERRO] Video - falha ao salvar", flush=True)
                        cursos_info[sigla_original]["falhas_salvar"].append("VIDEO")
                        falhas_salvar.append({
                            "sigla": sigla_original,
                            "secao": "VIDEO",
                            "arquivo": nome_saida,
                        })
                else:
                    print(f"     [-] Video (HTML base nao encontrado)", flush=True)
                    cursos_info[sigla_original]["video_faltante"] = "HTML base nao encontrado"
                    faltas.append({
                        "sigla": sigla_original,
                        "secao": "VIDEO",
                        "motivo": "HTML base nao encontrado",
                    })
            else:
                print(f"     [-] Video (sem URL na planilha)", flush=True)
                videos_sem_url.append(sigla_original)

        total_gerados += gerados_praca
        total_esperado += esperado_praca
        resultados_por_praca[praca_key] = {
            "gerados": gerados_praca,
            "esperados": esperado_praca,
        }

        print(f"\n  [{praca_label}] Gerados: {gerados_praca}/{esperado_praca}", flush=True)

    # =========================
    # RELATORIO FINAL (console)
    # =========================
    print("\n" + "=" * 70, flush=True)
    print("RELATORIO FINAL", flush=True)
    print("=" * 70, flush=True)

    resultados_agentes = rel_agentes.get("resultados", [])
    if resultados_agentes:
        ok = sum(1 for r in resultados_agentes if r["status"] == "ok")
        falha = sum(1 for r in resultados_agentes if r["status"] in {"falha", "erro", "timeout"})
        skip = sum(1 for r in resultados_agentes if r["status"] == "skip")
        print(f"Agentes executados: {len(resultados_agentes)} | ok={ok} | falha={falha} | skip={skip}", flush=True)
        for r in resultados_agentes:
            detalhe = f" ({r['detalhe']})" if r.get("detalhe") else ""
            duracao = f" | duracao_s={r.get('duracao_s', 0)}"
            print(f"  - {r['agente']}: {r['status']}{detalhe}{duracao}", flush=True)

    print(f"\nHTMLs esperados: {total_esperado}", flush=True)
    print(f"HTMLs gerados:   {total_gerados}", flush=True)

    for praca_key, dados in resultados_por_praca.items():
        label = PRACA_LABELS.get(praca_key, praca_key)
        print(f"  {label}: {dados['gerados']}/{dados['esperados']}", flush=True)

    if nao_encontrados:
        print(f"\nSiglas nao encontradas na planilha: {', '.join(nao_encontrados)}", flush=True)
    if faltas:
        print(f"HTMLs faltantes: {len(faltas)}", flush=True)
    if falhas_salvar:
        print(f"Falhas ao salvar: {len(falhas_salvar)}", flush=True)
    if videos_sem_url:
        print(f"Videos sem URL na planilha: {len(videos_sem_url)}", flush=True)

    if conflitos:
        print("\nConflitos encontrados:", flush=True)
        for item in conflitos:
            print(f"  - {item}", flush=True)

    if faltas:
        print("\nFaltas por praca:", flush=True)
        for praca_key in SIGLAS_POR_PRACA:
            label = PRACA_LABELS.get(praca_key, praca_key)
            faltas_praca = [
                s for s, info in cursos_info.items()
                if info.get("praca_key") == praca_key
                and (info["secoes_faltantes"] or info["video_faltante"])
            ]
            if not faltas_praca:
                continue
            print(f"\n  {label}:", flush=True)
            for s in faltas_praca:
                info = cursos_info[s]
                faltantes = info["secoes_faltantes"]
                video_f = info["video_faltante"]
                print(f"    - {s} | {info['nome']}", flush=True)
                if faltantes:
                    nomes = [SECAO_DISPLAY.get(x, x) for x in faltantes]
                    print(f"      Secoes faltantes: {', '.join(nomes)}", flush=True)
                if video_f:
                    print(f"      Video faltante: {video_f}", flush=True)

    if falhas_salvar:
        print("\nFalhas ao salvar HTML:", flush=True)
        for item in falhas_salvar:
            print(f"  - {item['sigla']} | {item['secao']} | {item['arquivo']}", flush=True)

    # =========================
    # RELATORIO EM ARQUIVO .txt
    # =========================
    relatorio_linhas: List[str] = []
    relatorio_linhas.append("RELATORIO FINAL - NIVEL III / MOMENTO 2 (CADASTRADOS)")
    relatorio_linhas.append(f"Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    relatorio_linhas.append("")

    # Agentes
    relatorio_linhas.append("AGENTES")
    if resultados_agentes:
        for r in resultados_agentes:
            detalhe = f" | detalhe={r['detalhe']}" if r.get("detalhe") else ""
            relatorio_linhas.append(
                f"- {r['agente']}: {r['status']}{detalhe} | duracao_s={r.get('duracao_s', 0)}"
            )
    else:
        relatorio_linhas.append("- agentes nao executados (HTMLs base ja existiam)")

    if resultados_agentes:
        relatorio_linhas.append("")
        relatorio_linhas.append("SAIDA DOS AGENTES (STDOUT/STDERR)")
        for r in resultados_agentes:
            relatorio_linhas.append("")
            relatorio_linhas.append(f"--- AGENTE: {r['agente']} | status={r['status']} ---")
            stdout_txt = r.get("stdout", "")
            stderr_txt = r.get("stderr", "")
            if stdout_txt:
                relatorio_linhas.append("[STDOUT]")
                relatorio_linhas.extend(stdout_txt.rstrip().splitlines())
            else:
                relatorio_linhas.append("[STDOUT] (vazio)")
            if stderr_txt:
                relatorio_linhas.append("[STDERR]")
                relatorio_linhas.extend(stderr_txt.rstrip().splitlines())
            else:
                relatorio_linhas.append("[STDERR] (vazio)")

    # Resumo geral
    relatorio_linhas.append("")
    relatorio_linhas.append("RESUMO HTMLS")
    relatorio_linhas.append(f"- HTMLs esperados: {total_esperado}")
    relatorio_linhas.append(f"- HTMLs gerados:   {total_gerados}")
    relatorio_linhas.append(f"- HTMLs faltantes: {len(faltas)}")
    relatorio_linhas.append(f"- Falhas ao salvar: {len(falhas_salvar)}")
    relatorio_linhas.append(f"- Videos sem URL na planilha: {len(videos_sem_url)}")

    # Resumo por praca
    relatorio_linhas.append("")
    relatorio_linhas.append("RESUMO POR PRACA")
    for praca_key, dados in resultados_por_praca.items():
        label = PRACA_LABELS.get(praca_key, praca_key)
        relatorio_linhas.append(f"- {label}: {dados['gerados']}/{dados['esperados']}")

    # Detalhamento por praca
    for praca_key, siglas in SIGLAS_POR_PRACA.items():
        label = PRACA_LABELS.get(praca_key, praca_key)
        relatorio_linhas.append("")
        relatorio_linhas.append(f"{'=' * 50}")
        relatorio_linhas.append(f"  {label}")
        relatorio_linhas.append(f"{'=' * 50}")

        num = 0
        for sigla_original in siglas:
            info = cursos_info.get(sigla_original)
            if not info:
                relatorio_linhas.append(f"  [AVISO] {sigla_original}: nao encontrado na planilha")
                continue

            num += 1
            relatorio_linhas.append(f"")
            relatorio_linhas.append(f"  {num}. {sigla_original} | {info['nome']}")

            for secao, _ in SECOES:
                display = SECAO_DISPLAY.get(secao, secao)
                if secao in info["secoes_ok"]:
                    relatorio_linhas.append(f"     [OK] {display}")
                elif secao in info["secoes_faltantes"]:
                    relatorio_linhas.append(f"     [-]  {display}")
                elif secao in info.get("falhas_salvar", []):
                    relatorio_linhas.append(f"     [ERRO] {display}")

            if info.get("video_ok"):
                relatorio_linhas.append(f"     [OK] Video")
            elif info.get("video_faltante"):
                relatorio_linhas.append(f"     [-]  Video ({info['video_faltante']})")
            elif sigla_original in videos_sem_url:
                relatorio_linhas.append(f"     [-]  Video (sem URL na planilha)")

    if conflitos:
        relatorio_linhas.append("")
        relatorio_linhas.append("CONFLITOS")
        for item in conflitos:
            relatorio_linhas.append(f"- {item}")

    if nao_encontrados:
        relatorio_linhas.append("")
        relatorio_linhas.append("SIGLAS NAO ENCONTRADAS NA PLANILHA")
        for s in nao_encontrados:
            relatorio_linhas.append(f"- {s}")

    relatorio_nome = f"relatorio_M2_Cadastrados_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    relatorio_path = os.path.join(PASTA_SAIDA, relatorio_nome)
    try:
        with open(relatorio_path, "w", encoding="utf-8") as f:
            f.write("\n".join(relatorio_linhas))
        print(f"\nRelatorio salvo em: {relatorio_path}", flush=True)
    except Exception as exc:
        print(f"\n[ERRO] Falha ao salvar relatorio: {exc}", flush=True)

    print("\nProcesso concluido.", flush=True)
    print(f"Pasta de saida: {PASTA_SAIDA}", flush=True)
    for praca_key in SIGLAS_POR_PRACA:
        label = PRACA_LABELS.get(praca_key, praca_key)
        caminho = os.path.join(PASTA_SAIDA, praca_key)
        n = len([f for f in os.listdir(caminho) if f.lower().endswith(".html")]) if os.path.isdir(caminho) else 0
        print(f"  {label}: {caminho} ({n} arquivos)", flush=True)


if __name__ == "__main__":
    main()
