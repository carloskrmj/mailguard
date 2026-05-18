#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Script temporário para ler os prompts dos arquivos .docx"""

import docx
import os

pasta_prompts = r"C:\Users\batis\Documents\PTK\FGV\PROJETOS\HTML\PROMPTS"

arquivos = [
    "PROMPT-BASE — NÍVEL 2 ENGAJADOS e CONSULTOR DE NEGÓCIOS.docx",
    "PROMPT-BASE NÍVEL 2  MOMENTO 3 ÚLTIMAS SEMANAS + consultor de negócios.docx",
    "PROMPT-BASE — NÍVEL 3  CADASTRADOS NÃO CONFIRMADOS — MOMENTO 1.docx"
]

for arquivo in arquivos:
    caminho = os.path.join(pasta_prompts, arquivo)
    if os.path.exists(caminho):
        print(f"\n{'='*80}")
        print(f"ARQUIVO: {arquivo}")
        print('='*80)
        doc = docx.Document(caminho)
        for para in doc.paragraphs:
            if para.text.strip():
                print(para.text)
    else:
        print(f"Arquivo não encontrado: {arquivo}")
