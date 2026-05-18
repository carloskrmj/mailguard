#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Regera SOMENTE os arquivos de WhatsApp do Fluxo Momento 2.
HTML e SMS não são tocados.
"""

import sys
import os

# Importa tudo do script principal (configurações, funções, cache, etc.)
sys.path.insert(0, os.path.dirname(__file__))
from fluxo_momento2_cursos import (
    configurar_openai,
    load_excel_db,
    cursos_from_excel,
    cache_excel,
    TEMAS_PROFISSIONAL,
    TEMAS_ACADEMICO,
    PASTA_N2,
    PASTA_N3,
    gerar_wa_e_sms,
)

def main():
    print("=" * 60)
    print("REGERAR WHATSAPP — Fluxo Momento 2")
    print("=" * 60)

    client = configurar_openai()
    if not client:
        return

    load_excel_db()

    total = 0
    erros = 0

    for c in cursos_from_excel:
        sigla = c["sigla"].upper()
        print(f"\n>> {sigla}")

        temas = TEMAS_PROFISSIONAL if c["tipo"] == "profissional" else TEMAS_ACADEMICO

        for t in temas:
            tema_display = t["display"]
            tema_slug    = t["tema"]

            for nivel_flag, env_folder, nivel_nome in [
                (False, PASTA_N2, "Engajados"),
                (True,  PASTA_N3, "Cadastrados"),
            ]:
                base_fname = f"MU_M2-{sigla}_262_26331_{tema_slug}_{nivel_nome}_V0_Regular"
                pasta_wa   = os.path.join(env_folder, "WHATSAPP")
                os.makedirs(pasta_wa, exist_ok=True)
                caminho_wa = os.path.join(pasta_wa, f"{base_fname}.txt")

                print(f"  -- {tema_display} / {nivel_nome} ... ", end="", flush=True)

                wa_txt, _ = gerar_wa_e_sms(client, c, tema_display, nivel_nome)

                if wa_txt:
                    with open(caminho_wa, "w", encoding="utf-8") as fw:
                        fw.write(wa_txt)
                    print("OK")
                    total += 1
                else:
                    print("ERRO (texto vazio)")
                    erros += 1

    print(f"\n{'='*60}")
    print(f"Concluído: {total} WhatsApps gerados, {erros} erros.")

if __name__ == "__main__":
    main()
