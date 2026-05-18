#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente SMS Vestibular FGV
====================
Gera as 6 mensagens institucionais de SMS para as réguas Geral, Engajados e Cadastrados.
Faz o envio imediato para a pasta do Salesforce: Content Builder > DICOM > Vestibular > 26.2 > SMS.
"""

import os
import re
import sys
import unicodedata
from datetime import datetime
from typing import Dict, List, Tuple

try:
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_DISPONIVEL = True
except ImportError:
    DOCX_DISPONIVEL = False

from sfmc_service import SalesforceMarketingCloudService

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================
PASTA_SAIDA = "SMS_VESTIBULAR"
CAMINHO_SFMC = ["DICOM", "Vestibular", "26.2", "SMS"]

CABECALHO_SMS = "FGV: "
RODAPE_SMS = " (p/ sair digite ENCERRAR)"
TAG_LINK = "%%LinkSMS%%"
LINK_MOCK = "go.fgv.br/5XOk95s79Do" # 21 caracteres para contagem

PUBLICOS = ["GERAL", "ENGAJADOS", "CADASTRADOS"]

TEMPLATES = [
    {
        "id": "InscricoesAbertas",
        "texto": "Olá, %%Nome%%. As inscrições para a graduação FGV estão abertas. Garanta sua participação até 30/04."
    },
    {
        "id": "ProcessoSeletivo",
        "texto": "Olá, %%Nome%%. O processo seletivo FGV está com inscrições abertas. Dê o primeiro passo até 30/04."
    },
    {
        "id": "Diferencial",
        "texto": "Olá, %%Nome%%. A FGV é referência nacional em graduação. Inscreva-se no processo seletivo até 30/04."
    },
    {
        "id": "ContagemRegressiva",
        "texto": "%%Nome%%, faltam poucos dias para fechar as inscrições FGV. Não deixe sua vaga escapar."
    },
    {
        "id": "UltimaSemana",
        "texto": "%%Nome%%, última semana para se inscrever no processo seletivo FGV. Prazo: 30/04. Faca sua historia."
    },
    {
        "id": "UltimoDia",
        "texto": "%%Nome%%, hoje é o último dia de inscrições FGV (30/04). É para a vida toda, é FGV. INSCREVA-SE."
    }
]

# ============================================================================
# FUNÇÕES DE TEXTO
# ============================================================================

def remover_acentos(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ASCII", "ignore").decode("ASCII")
    return texto

def renderizar_sms(texto_base: str) -> Tuple[str, int, str]:
    miolo = remover_acentos(texto_base).strip()
    # Adicionamos espaço entre frase normal, tag e rodapé
    sms_completo = f"{CABECALHO_SMS}{miolo} {TAG_LINK}{RODAPE_SMS}"
    
    # 3) Cálculo de tamanho projetado
    sms_simulado = sms_completo.replace(TAG_LINK, LINK_MOCK)
    tamanho = len(sms_simulado)
    
    if tamanho > 160:
        aviso = f"[⚠ {tamanho}/160 chars! ESTOUROU O LIMITE]"
    else:
        aviso = f"[{tamanho}/160 chars]"
        
    return sms_completo, tamanho, aviso

# ============================================================================
# DOCX E RELATÓRIOS
# ============================================================================

def gerar_docx(resultados: List[Dict], caminho_saida: str):
    if not DOCX_DISPONIVEL:
        return
    doc = Document()
    titulo = doc.add_heading("FGV — SMS Vestibular", 0)
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("Lembre-se do máximo absoluto de 160 caracteres totais do SMS!")

    for item in resultados:
        tax_p = doc.add_paragraph()
        tax_p.add_run(f"Taxonomia: {item['taxonomia']}").bold = True 
        
        mensagem = item.get("mensagem_sms", "")
        tamanho = item.get("tamanho_projetado", 0)
        
        msg_p = doc.add_paragraph()
        run = msg_p.add_run(mensagem)
        run.font.size = Pt(11)
        
        if tamanho > 160:
            run.font.color.rgb = RGBColor(180, 0, 0)
        else:
            run.font.color.rgb = RGBColor(0, 100, 0)
            
        c_p = doc.add_paragraph()
        c_run = c_p.add_run(f"Revisão ({tamanho} char): {item['aviso']}")
        c_run.font.size = Pt(9)
        if tamanho > 160:
            c_run.font.color.rgb = RGBColor(180, 0, 0)
            c_run.bold = True
        else:
            c_run.font.color.rgb = RGBColor(91, 91, 95)
        doc.add_paragraph("─" * 55)

    doc.save(caminho_saida)

# ============================================================================
# FLUXO PRINCIPAL
# ============================================================================

def main():
    print("=" * 70)
    print("GERADOR E UPLOADER DE SMS VESTIBULAR FGV")
    print("=" * 70)

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    resultados = []

    print("\n[1] GERANDO TEXTOS LOCAIS...\n")
    for publico in PUBLICOS:
        print(f"--- PÚBLICO: {publico} ---")
        for tpl in TEMPLATES:
            taxonomia = f"Graduacao_Todos_262_27741_{tpl['id']}_{publico}_SMS"
            sms_final, tamanho, aviso = renderizar_sms(tpl['texto'])
            
            print(f"{taxonomia}\n{aviso} -> {sms_final}\n")
            
            # Salvar em txt local
            caminho_txt = os.path.join(PASTA_SAIDA, f"{taxonomia}.txt")
            with open(caminho_txt, "w", encoding="utf-8") as f:
                f.write(sms_final)
                
            resultados.append({
                "taxonomia": taxonomia,
                "mensagem_sms": sms_final,
                "tamanho_projetado": tamanho,
                "aviso": aviso
            })

    if DOCX_DISPONIVEL:
        caminho_docx = os.path.join(PASTA_SAIDA, "Relatorio_SMS_Vestibular.docx")
        gerar_docx(resultados, caminho_docx)
        print(f"\n[OK] Relatório DOCX salvo: {caminho_docx}")

    fazer_upload = True # Removi a flag do sys.argv para garantir um clique e já subir nativo
    
    if fazer_upload:
        print("\n[2] UPLOAD PARA O SALESFORCE MARKETING CLOUD...")
        try:
            sfmc = SalesforceMarketingCloudService()
            if not sfmc.test_connection().get('success'):
                print("[ERRO] Falha na conexão com SFMC.")
                return

            folder_id = sfmc.get_or_create_folder_path(CAMINHO_SFMC)
            if not folder_id:
                print(f"[ERRO] Não foi possível encontrar a pasta: {' > '.join(CAMINHO_SFMC)}")
                return
                
            print(f" Pasta Destino Encontrada: ID {folder_id} ({' > '.join(CAMINHO_SFMC)})")

            for item in resultados:
                nome_asset = item["taxonomia"]
                print(f"  Subindo: {nome_asset}...", end=" ")
                
                res = sfmc.upload_sms(
                    nome=nome_asset,
                    message_content=item["mensagem_sms"],
                    folder_id=folder_id,
                    description=f"SMS Automático Vestibular FGV"
                )
                
                if res.get('success'):
                    print(f"OK (ID: {res.get('asset_id')})")
                else:
                    print(f"ERRO: {res.get('error')}")

        except Exception as e:
            print(f"[ERRO GERAL NO SFMC] {e}")

if __name__ == "__main__":
    main()
