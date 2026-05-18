#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Upload de HTMLs para Salesforce Marketing Cloud — Régua Avise-me (Vestibular)
=============================================================================
Este script envia os HTMLs da pasta `HTML_REGUA_AVISEME_VEST` para a estrutura:
Content Builder > DICOM > Vestibular > 26.2 > Avise-me

Funcionalidades implementadas de acordo com as especificações:
1. Geração de Assunto do email pelo Tema utilizando o `html_utils.py`
2. Envio da peça com views 'html', 'text' e 'subjectline' para o SFMC.
"""

import os
import glob
import logging
from sfmc_service import SalesforceMarketingCloudService
from html_utils import processar_html_completo, extrair_assunto_do_html
import openai
from datetime import datetime
import time

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s - %(message)s')

def get_openai_client():
    try:
        with open("Chave_openAI.txt", "r", encoding="utf-8") as f:
            api_key = f.read().strip()
    except FileNotFoundError:
        api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        raise ValueError("Chave da API do OpenAI não encontrada. Crie o arquivo Chave_openAI.txt na raiz ou defina OPENAI_API_KEY no .env.")
    
    return openai.OpenAI(api_key=api_key)

def upload_pasta_vestibular():
    pasta_local = "HTML_REGUA_AVISEME_VEST"
    caminho_sfmc = ["DICOM", "Vestibular", "26.2", "Avise-me"]
    
    if not os.path.exists(pasta_local):
        logging.error(f"Pasta local '{pasta_local}' não encontrada!")
        return

    arquivos_html = glob.glob(os.path.join(pasta_local, "*.html"))
    if not arquivos_html:
        logging.warning("Nenhum arquivo HTML encontrado na pasta.")
        return

    logging.info(f"Encontrados {len(arquivos_html)} arquivos HTML. Inicializando serviços...")
    
    try:
        sfmc = SalesforceMarketingCloudService()
        test_result = sfmc.test_connection()
        if not test_result.get('success'):
            logging.error(f"Falha ao conectar no SFMC: {test_result.get('message')}")
            return
    except Exception as e:
        logging.error(f"Erro ao inicializar o serviço do SFMC: {e}")
        return

    client = get_openai_client()
    
    # Criar/obter pasta no Content Builder
    logging.info(f"Acessando hierarquia no SFMC: {' > '.join(caminho_sfmc)}")
    sfmc_folder_id = sfmc.get_or_create_folder_path(caminho_sfmc)
    
    if not sfmc_folder_id:
        logging.error("Falha ao criar ou encontrar a estrutura de pastas no SFMC. Upload abortado.")
        return
        
    logging.info(f"Pasta identificada (ID: {sfmc_folder_id}). Iniciando uploads...")
    
    enviados = 0
    erros = 0
    
    for idx, arquivo_path in enumerate(arquivos_html, 1):
        nome_arquivo = os.path.basename(arquivo_path)
        nome_asset = os.path.splitext(nome_arquivo)[0]
        
        logging.info(f"[{idx}/{len(arquivos_html)}] Processando '{nome_arquivo}'")
        
        try:
            with open(arquivo_path, 'r', encoding='utf-8') as f:
                html_content = f.read()

            # Processar assunto com base no nome do arquivo usando openai (tema = nome_asset)
            # A função processar_html_completo já gera o text version injetado e cria a linha de subject do arquivo.
            logging.info(f"  > Gerando assunto via OpenAI para o tema do arquivo...")
            # Definir "gerar_assunto=True" exige do html_utils.py usar o openai para criar meta tag
            # Porém, os arquivos já têm texto de conteúdo, vamos enviar o nome e o tema para contexto
            html_processado, assunto = processar_html_completo(
                html=html_content,
                client=client,
                tema=f"Vestibular Avise-me - {nome_asset}",
                gerar_assunto=True
            )
            
            logging.info(f"  > Assunto gerado: {assunto}")

            atributos = {
                "Parâmetro 1": "Vestibular 26.2",
                "Parâmetro 2": "Avise-me",
            }
            
            # Subir pro SFMC (O views.text é gerado automaticamente pelo sfmc.upload_html -> _create_asset_payload)
            result = sfmc.upload_html(
                nome=nome_asset,
                html_content=html_processado,
                folder_id=sfmc_folder_id,
                description=f"Automático do Vestibular Avisa-me - {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                attributes=atributos,
                subject_line=assunto
            )
            
            if result.get('success'):
                logging.info(f"  [OK] Enviado (Asset ID: {result['asset_id']})")
                enviados += 1
            else:
                logging.error(f"  [ERRO] {result.get('error')}")
                erros += 1
                
        except Exception as e:
            logging.error(f"  [ERRO EXCEÇÃO] Falha ao processar {nome_arquivo}: {e}")
            erros += 1
            
        # Pequena pausa pra não estourar rate limit da OpenAI e do SFMC
        time.sleep(2)

    logging.info("====================================")
    logging.info(f"UPLOAD CONCLUÍDO | Enviados: {enviados} | Erros: {erros}")
    logging.info("====================================")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] in ["--test", "-t", "test"]:
        sfmc = SalesforceMarketingCloudService()
        res = sfmc.test_connection()
        print(f"Test result: {res}")
    else:
        upload_pasta_vestibular()
