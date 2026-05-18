#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pipeline Completo: Geração de HTMLs + Upload para SFMC
======================================================
Este script:
1. Executa todos os agentes de geração de HTML em sequência
2. Após conclusão, faz upload de todos os HTMLs para o Content Builder

Autor: Pipeline de Automação
Data: 2026
"""

import os
import sys
import glob
import subprocess
import traceback
from datetime import datetime
from typing import Dict, List, Tuple

# Configuração dos agentes e suas pastas de saída
AGENTES_CONFIG = [
    {
        "arquivo": "agente_altera_html_2_diferen 1.py",
        "pasta_saida": "HTML_DIFERE",
        "descricao": "Emails de Diferenciais"
    },
    {
        "arquivo": "agente_altera_html_3_video_enc.py",
        "pasta_saida": "HTML_VIDEO_ENCONTROS",
        "descricao": "Emails com Vídeos de Encontros"
    },
    {
        "arquivo": "agente_html_4_flexibilidade.py",
        "pasta_saida": "HTML_FLEXIBILIDADE",
        "descricao": "Emails de Flexibilidade"
    },
    {
        "arquivo": "agente_html_gradecurricular_5.py",
        "pasta_saida": "HTML_GRADE_CURRICULAR",
        "descricao": "Emails de Grade Curricular"
    },
    {
        "arquivo": "agente_html_oportunidade_6.py",
        "pasta_saida": "HTML_OPORTUNIDADE_INSCRICAO",
        "descricao": "Emails de Oportunidade de Inscrição"
    },
    {
        "arquivo": "agente_html_encantamento_7.py",
        "pasta_saida": "HTML_ENCANTAMENTO",
        "descricao": "Emails de Encantamento"
    },

    {
        "arquivo": "agente_html_condicoesespeciais_10.py",
        "pasta_saida": "HTML_CONDICOES_ESPECIAIS",
        "descricao": "Emails de Condições Especiais"
    },
    {
        "arquivo": "agente_html_internacionalizacao_11.py",
        "pasta_saida": "HTML_INTERNACIONALIZACAO",
        "descricao": "Emails de Internacionalização"
    },
    {
        "arquivo": "agente_html_conhecimento_12.py",
        "pasta_saida": "HTML_AREAS_CONHECIMENTO",
        "descricao": "Emails de Áreas de Conhecimento"
    },
]

# ============================================================================
# CONFIGURAÇÕES DO PIPELINE
# ============================================================================
EXECUTAR_AGENTES = True      # Define se executa os agentes de geração
ENVIAR_PARA_SFMC = True      # Define se envia para o Salesforce
SFMC_FOLDER_ID = None        # ID da pasta no Content Builder (None = raiz)
CONTINUAR_SE_AGENTE_FALHAR = True  # Continua mesmo se um agente falhar
# ============================================================================


def carregar_e_executar_agente(arquivo: str, descricao: str) -> Tuple[bool, str]:
    """
    Executa um agente como subprocesso Python.
    
    Usa subprocess para garantir que o agente rode no ambiente Python
    correto com acesso a todos os módulos instalados.
    
    Args:
        arquivo: Nome do arquivo do agente
        descricao: Descrição do agente para logs
        
    Returns:
        Tupla (sucesso, mensagem)
    """
    try:
        # Verificar se o arquivo existe
        if not os.path.exists(arquivo):
            return False, f"Arquivo não encontrado: {arquivo}"
        
        print(f"\n{'='*60}")
        print(f"EXECUTANDO: {descricao}")
        print(f"Arquivo: {arquivo}")
        print(f"{'='*60}")
        
        # Executar o agente como subprocesso
        # Usa sys.executable para garantir que usa o mesmo Python
        result = subprocess.run(
            [sys.executable, arquivo],
            capture_output=False,  # Mostra output em tempo real
            text=True,
            cwd=os.path.dirname(os.path.abspath(__file__)) or '.'
        )
        
        if result.returncode == 0:
            return True, "Executado com sucesso"
        else:
            return False, f"Processo terminou com código de erro: {result.returncode}"
        
    except subprocess.SubprocessError as e:
        error_msg = f"Erro ao executar subprocesso: {str(e)}"
        return False, error_msg
    except Exception as e:
        error_msg = f"Erro: {str(e)}\n{traceback.format_exc()}"
        return False, error_msg


def executar_todos_agentes() -> Dict[str, bool]:
    """
    Executa todos os agentes de geração de HTML.
    
    Returns:
        Dicionário com status de cada agente
    """
    print("\n" + "=" * 70)
    print("FASE 1: GERAÇÃO DE HTMLs")
    print("=" * 70)
    
    resultados = {}
    
    for idx, config in enumerate(AGENTES_CONFIG, 1):
        arquivo = config["arquivo"]
        descricao = config["descricao"]
        
        print(f"\n[{idx}/{len(AGENTES_CONFIG)}] Iniciando: {descricao}")
        
        sucesso, mensagem = carregar_e_executar_agente(arquivo, descricao)
        resultados[arquivo] = sucesso
        
        if sucesso:
            print(f"[OK] {descricao} - Concluído!")
        else:
            print(f"[ERRO] {descricao}")
            print(f"       {mensagem}")
            
            if not CONTINUAR_SE_AGENTE_FALHAR:
                print("\n[ABORTANDO] Pipeline interrompido devido a erro.")
                break
    
    return resultados


def upload_todas_pastas_sfmc() -> Dict[str, Dict]:
    """
    Faz upload de todas as pastas de HTML para o SFMC.
    
    Returns:
        Dicionário com resultados de cada pasta
    """
    print("\n" + "=" * 70)
    print("FASE 2: UPLOAD PARA SALESFORCE MARKETING CLOUD")
    print("=" * 70)
    
    # Importar serviço SFMC
    try:
        from sfmc_service import SalesforceMarketingCloudService
        sfmc = SalesforceMarketingCloudService()
        
        # Testar conexão
        print("\n[SFMC] Testando conexão...")
        test_result = sfmc.test_connection()
        
        if not test_result['success']:
            print(f"[ERRO] Falha na conexão: {test_result['message']}")
            return {"erro": "Falha na conexão com SFMC"}
        
        print(f"[OK] Conectado ao SFMC")
        print(f"     REST URL: {test_result['rest_instance_url']}")
        
    except ValueError as e:
        print(f"\n[ERRO] Configuração SFMC inválida: {e}")
        print("       Configure o arquivo .env com as credenciais.")
        return {"erro": str(e)}
    except ImportError as e:
        print(f"\n[ERRO] Não foi possível importar sfmc_service: {e}")
        return {"erro": str(e)}
    
    resultados = {}
    total_enviados = 0
    total_erros = 0
    
    for config in AGENTES_CONFIG:
        pasta = config["pasta_saida"]
        descricao = config["descricao"]
        
        print(f"\n[PROCESSANDO] {descricao} ({pasta})")
        print("-" * 50)
        
        if not os.path.exists(pasta):
            print(f"  [AVISO] Pasta não encontrada: {pasta}")
            resultados[pasta] = {"status": "pasta_nao_encontrada", "enviados": 0, "erros": 0}
            continue
        
        arquivos_html = glob.glob(os.path.join(pasta, "*.html"))
        
        if not arquivos_html:
            print(f"  [AVISO] Nenhum HTML encontrado em: {pasta}")
            resultados[pasta] = {"status": "sem_arquivos", "enviados": 0, "erros": 0}
            continue
        
        print(f"  Encontrados {len(arquivos_html)} arquivos HTML")
        
        pasta_enviados = 0
        pasta_erros = 0
        
        for arquivo_path in arquivos_html:
            nome_arquivo = os.path.basename(arquivo_path)
            nome_asset = os.path.splitext(nome_arquivo)[0]
            
            # Prefixar com a categoria para organização no Content Builder
            nome_completo = f"{descricao} - {nome_asset}"
            
            try:
                with open(arquivo_path, 'r', encoding='utf-8') as f:
                    html_content = f.read()
                
                result = sfmc.upload_html(
                    nome=nome_completo,
                    html_content=html_content,
                    folder_id=SFMC_FOLDER_ID,
                    description=f"Gerado pelo pipeline em {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                )
                
                if result['success']:
                    print(f"  [OK] {nome_arquivo} → ID: {result['asset_id']}")
                    pasta_enviados += 1
                    total_enviados += 1
                else:
                    print(f"  [ERRO] {nome_arquivo}: {result['error']}")
                    pasta_erros += 1
                    total_erros += 1
                    # Se for erro de permissão, interromper para evitar 100% falhas
                    if "Erro HTTP 403" in result.get("error", ""):
                        print("  [ABORTANDO] Erro de permissão no SFMC. Corrija as permissões e rode novamente.")
                        resultados[pasta] = {
                            "status": "erro_permissao",
                            "enviados": pasta_enviados,
                            "erros": pasta_erros
                        }
                        resultados["_total"] = {
                            "enviados": total_enviados,
                            "erros": total_erros
                        }
                        return resultados
                    
            except Exception as e:
                print(f"  [ERRO] {nome_arquivo}: {e}")
                pasta_erros += 1
                total_erros += 1
        
        resultados[pasta] = {
            "status": "processado",
            "enviados": pasta_enviados,
            "erros": pasta_erros
        }
        
        print(f"  Resumo: {pasta_enviados} enviados, {pasta_erros} erros")
    
    resultados["_total"] = {
        "enviados": total_enviados,
        "erros": total_erros
    }
    
    return resultados


def gerar_relatorio(resultados_agentes: Dict, resultados_sfmc: Dict):
    """Gera relatório final do pipeline."""
    
    print("\n" + "=" * 70)
    print("RELATÓRIO FINAL DO PIPELINE")
    print("=" * 70)
    print(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    
    if EXECUTAR_AGENTES:
        print("\n--- FASE 1: GERAÇÃO DE HTMLs ---")
        agentes_ok = sum(1 for v in resultados_agentes.values() if v)
        agentes_erro = len(resultados_agentes) - agentes_ok
        print(f"Agentes executados com sucesso: {agentes_ok}")
        print(f"Agentes com erro: {agentes_erro}")
    
    if ENVIAR_PARA_SFMC and "erro" not in resultados_sfmc:
        print("\n--- FASE 2: UPLOAD PARA SFMC ---")
        total = resultados_sfmc.get("_total", {})
        print(f"Total de HTMLs enviados: {total.get('enviados', 0)}")
        print(f"Total de erros: {total.get('erros', 0)}")
        
        print("\nDetalhes por pasta:")
        for pasta, info in resultados_sfmc.items():
            if pasta != "_total" and isinstance(info, dict):
                status = info.get('status', 'desconhecido')
                enviados = info.get('enviados', 0)
                erros = info.get('erros', 0)
                print(f"  - {pasta}: {enviados} enviados, {erros} erros ({status})")
    
    print("\n" + "=" * 70)
    print("PIPELINE CONCLUÍDO!")
    print("=" * 70)


def main():
    """Função principal do pipeline."""
    
    print("\n" + "=" * 70)
    print("PIPELINE COMPLETO - FGV MARKETING CLOUD")
    print("=" * 70)
    print(f"Início: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"Executar agentes: {'SIM' if EXECUTAR_AGENTES else 'NÃO'}")
    print(f"Enviar para SFMC: {'SIM' if ENVIAR_PARA_SFMC else 'NÃO'}")
    print(f"Agentes configurados: {len(AGENTES_CONFIG)}")
    
    resultados_agentes = {}
    resultados_sfmc = {}
    
    # FASE 1: Executar agentes de geração
    if EXECUTAR_AGENTES:
        resultados_agentes = executar_todos_agentes()
    else:
        print("\n[INFO] Fase de geração de HTMLs DESATIVADA")
    
    # FASE 2: Upload para SFMC
    if ENVIAR_PARA_SFMC:
        resultados_sfmc = upload_todas_pastas_sfmc()
    else:
        print("\n[INFO] Upload para SFMC DESATIVADO")
    
    # Relatório final
    gerar_relatorio(resultados_agentes, resultados_sfmc)


if __name__ == "__main__":
    main()
