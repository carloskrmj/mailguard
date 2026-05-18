#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Upload de HTMLs para Salesforce Marketing Cloud
================================================
Script para enviar apenas os HTMLs já gerados para o Content Builder.
Não executa os agentes de geração, apenas faz o upload.

USO:
    python upload_sfmc.py                    # Upload de todas as pastas
    python upload_sfmc.py HTML_INSCRICAO     # Upload de uma pasta específica
    python upload_sfmc.py --test             # Apenas testa a conexão
"""

import os
import re
import sys
import glob
from datetime import datetime
from html_utils import extrair_assunto_do_html, injetar_alias_links

# Mapeamento de pastas para descrições
PASTAS_CONFIG = {
    "HTML_INSCRICAO": "Emails de Inscricao",
    "HTML_DIFERE": "Emails de Diferenciais",
    "HTML_VIDEO_ENCONTROS": "Emails com Videos de Encontros",
    "HTML_VIDEOS": "Emails com Videos de Programas",
    "HTML_FLEXIBILIDADE": "Emails de Flexibilidade",
    "HTML_GRADE_CURRICULAR": "Emails de Grade Curricular",
    "HTML_OPORTUNIDADE_INSCRICAO": "Emails de Oportunidade de Inscricao",
    "HTML_ENCANTAMENTO": "Emails de Encantamento",
    "HTML_ULTIMAS_SEMANAS": "Emails de Ultimas Semanas",
    "HTML_ULTIMOS_DIAS": "Emails de Ultimos Dias",
    "HTML_CONDICOES_ESPECIAIS": "Emails de Condicoes Especiais",
    "HTML_INTERNACIONALIZACAO": "Emails de Internacionalizacao",
    "HTML_AREAS_CONHECIMENTO": "Emails de Areas de Conhecimento",
    "HTML_MOMENTO1_ENGAJADOS": "Emails Momento 1 - Engajados",
    "HTML_MOMENTO1_CADASTRADOS": "Emails Momento 1 - Cadastrados",
    "HTML_MOMENTO3_CADASTRADOS": "Emails Momento 3 - Cadastrados",
    "HTML_MOMENTO3_ENGAJADOS": "Emails Momento 3 - Engajados",
    "HTML_NIVEL0_AVISEME": "Emails Nivel 0 - Avise-me",
    "HTML_NIVEL1_HUB": "Emails Nivel 1 - Hub",
    "HTML_AB_TEST_MPGC": "Emails de Teste A/B MPGC",
    "HTML_MPGC_TEMAS": "Emails de Temas MPGC",
    "HTML_VEST_GERAL": "Emails Vestibular Geral",
    "HTML_VEST_ENGAJADOS": "Emails Vestibular Engajados",
    "HTML_VEST_CADASTRADOS": "Emails Vestibular Cadastrados",
    "HTML_VEST_BOLETOS": "Emails Vestibular Boletos",
    # Pastas com nome direto (sem prefixo HTML_)
    "Nivel 0": "Emails Nivel 0",
    "Nivel 1": "Emails Nivel 1",
    "Nivel 2": "Emails Nivel 2",
    "Nivel 3": "Emails Nivel 3",
}

# Configurações de upload
CRIAR_PASTAS_AUTOMATICAMENTE = True  # Cria pastas no Content Builder com mesmo nome

# =============================================================================
# Caminhos de pastas no SFMC Content Builder (hierarquia aninhada)
# =============================================================================
# Configure aqui o caminho completo para cada pasta local.
# O script criará automaticamente as pastas que não existirem.
#
# Estrutura atual:
#   Content Builder > MU > MU 2026 > Nivel 0   → HTML_NIVEL0_AVISEME
#   Content Builder > MU > MU 2026 > Nivel 1   → HTML_NIVEL1_HUB
#   Content Builder > MU > MU 2026 > Nivel 2   → (configurar abaixo)
#   Content Builder > MU > MU 2026 > Nivel 3   → (configurar abaixo)
#
# Pastas sem entrada aqui usam o comportamento padrão (pasta plana com
# o mesmo nome da pasta local).
# =============================================================================
SFMC_PATHS = {
    # Pastas com prefixo HTML_ (nomes antigos)
    "HTML_NIVEL0_AVISEME": ["MU", "MU 2026", "Nivel 0"],
    "HTML_NIVEL1_HUB":     ["MU", "MU 2026", "Nivel 1"],

    # Pastas com nome direto (novas)
    "Nivel 0": ["MU", "MU 2026", "Nivel 0"],
    "Nivel 1": ["MU", "MU 2026", "Nivel 1"],
    "Nivel 2": ["MU", "MU 2026", "Nivel 2"],
    "Nivel 3": ["MU", "MU 2026", "Nivel 3"],

    # --- Nivel 2 com subpastas (configurar depois) ---
    # "HTML_MOMENTO1_ENGAJADOS":   ["MU", "MU 2026", "Nivel 2"],
    # "HTML_MOMENTO1_CADASTRADOS": ["MU", "MU 2026", "Nivel 2"],

    # --- Nivel 3 com subpastas (configurar depois) ---
    # "HTML_MOMENTO3_ENGAJADOS":   ["MU", "MU 2026", "Nivel 3"],
    # "HTML_MOMENTO3_CADASTRADOS": ["MU", "MU 2026", "Nivel 3"],

    "HTML_VEST_GERAL":       ["DICOM", "Vestibular", "26.2", "Geral"],
    "HTML_VEST_ENGAJADOS":   ["DICOM", "Vestibular", "26.2", "Engajados"],
    "HTML_VEST_CADASTRADOS": ["DICOM", "Vestibular", "26.2", "Cadastrados"],
    "HTML_VEST_BOLETOS":     ["DICOM", "Vestibular", "26.2", "Cadastrados"],
}

# Atributos padrão para todos os emails (campos customizados)
# Estes valores deveriam aparecer nos campos "Parâmetro 1", "Parâmetro 2", etc.
ATRIBUTOS_EMAIL_PADRAO = {
    "Parâmetro 1": "",
    "Parâmetro 2": "",
    "Parâmetro 3": "",
    "Parâmetro 4": "",
    "Parâmetro 5": "",
}

# Mapeamento de nome de curso → sigla
# Usado para extrair sigla automaticamente do nome do arquivo HTML
MAPEAMENTO_CURSO_SIGLA = {
    # Administração Pública e Governo (SP)
    "Mestrado Profissional em Gestão e Políticas Públicas": "MPGPP",
    "Doutorado Profissional em Gestão e Políticas Públicas": "DPGPP",
    "Mestrado Acadêmico em Administração Pública e Governo": "CMAPG",
    "Doutorado Acadêmico em Administração Pública e Governo": "CDAPG",
    # Administração Pública (RJ)
    "Mestrado Profissional em Administração Pública": "MPAP",
    "Mestrado Profissional em Administração Pública - Intensivo": "MPAP",
    "Doutorado Profissional em Administração Pública": "DPAP",
    # Políticas Públicas (BSB)
    "Mestrado Acadêmico em Políticas Públicas e Governo": "MPPG",
    # Administração de Empresas (SP)
    "Mestrado Profissional em Administração": "MPA",
    "Mestrado Profissional em Gestão Internacional": "MPGI",
    "Mestrado Profissional em Gestão para a Competitividade": "MPGC",
    "Mestrado Acadêmico em Administração de Empresas": "CMAE",
    "Doutorado Acadêmico em Administração de Empresas": "CDAE",
    "Doutorado Profissional em Administração": "DPA",
    # Administração (RJ)
    "Mestrado Acadêmico em Administração": "MARJ",
    "Doutorado Acadêmico em Administração": "DARJ",
    "Master in Management": "MIM",
    "Mestrado Profissional em Gestão Empresarial": "MGE",
    "Mestrado Profissional em Gestão Empresarial - Intensivo": "MGE",
    # Economia (SP)
    "Mestrado Profissional em Finanças e Economia": "MPE",
    "Doutorado Profissional em Economia": "DPE",
    "Mestrado Acadêmico em Economia": "CMEE",
    "Doutorado Acadêmico em Economia": "CDE",
    # Economia (RJ)
    "Mestrado Profissional em Economia e Finanças": "MFEEM",
    "Doutorado Profissional em Economia e Finanças": "DPEF",
    # Direito (SP)
    "Mestrado Profissional em Direito e Empreendimento": "MPD",
    "Doutorado Profissional em Direito e Empreendimento": "DPD",
    "Mestrado Acadêmico em Direito e Desenvolvimento": "MD",
    "Doutorado Acadêmico em Direito e Desenvolvimento": "DAD",
    # Direito (RJ)
    "Mestrado Acadêmico em Direito da Regulação": "MADR",
    "Doutorado Acadêmico em Direito da Regulação": "DADR",
    "Mestrado Profissional em Direito dos Negócios e Arbitragem": "MPDNA",
    # Matemática (RJ)
    "Mestrado Acadêmico em Matemática Aplicada e Ciência de Dados": "CMMMI",
    "Doutorado Acadêmico em Matemática Aplicada e Ciência de Dados": "DMM",
    # Cultura e Sociedade (RJ)
    "Mestrado Profissional em Bens Culturais e Projetos Sociais": "MPB",
    "Doutorado Profissional em Bens Culturais e Projetos Sociais": "DPBCP",
    "Mestrado Acadêmico em História, Política e Bens Culturais": "CMH",
    "Doutorado Acadêmico em História, Política e Bens Culturais": "CDH",
    # Comunicação (RJ)
    "Mestrado Profissional em Comunicação Digital e Cultura de Dados": "MPCDC",
    # Sustentabilidade (SP)
    "Mestrado Profissional em Gestão para a Competitividade - Sustentabilidade": "MPS",
    # TI (SP)
    "Mestrado Profissional em Gestão para a Competitividade - Tecnologia da Informação": "MPTI",
    # Finanças e Controladoria (SP)
    "Mestrado Profissional em Gestão para a Competitividade - Finanças e Controladoria": "MPFC",
    # Saúde (SP)
    "Mestrado Profissional em Gestão para a Competitividade - Gestão da Saúde": "MPGS",
    # Marketing (SP)
    "Mestrado Profissional em Gestão para a Competitividade - Gestão de Marketing": "MPMK",
    # Pessoas (SP)
    "Mestrado Profissional em Gestão para a Competitividade - Gestão de Pessoas": "MPGP",
    # Supply Chain (SP)
    "Mestrado Profissional em Gestão para a Competitividade - Gestão de Supply Chain": "MPSC",
    # Inovação (SP)
    "Mestrado Profissional em Gestão para a Competitividade - Inovação Corporativa": "MPGIC",
}


def extrair_sigla_do_arquivo(nome_arquivo: str, pasta: str) -> str:
    """
    Extrai a sigla do curso a partir do nome do arquivo e da pasta.
    
    Padrões reconhecidos:
      - VIDEO_SIGLA_...       → SIGLA
      - MU_MPGC_...           → MPGC
      - MPGC_...              → MPGC
      - N1_HUB_XX_...         → XX
      - TEMA_CIDADE_Curso.html → busca no mapeamento
      - Fallback              → pasta sem prefixo HTML_
    
    Args:
        nome_arquivo: Nome do arquivo (sem caminho).
        pasta: Nome da pasta que contém o arquivo.
    
    Returns:
        Sigla do curso extraída.
    """
    nome = os.path.splitext(nome_arquivo)[0]  # sem extensão
    
    # Padrão: VIDEO_SIGLA_...
    match = re.match(r'^VIDEO_([A-Z0-9]+)_', nome)
    if match:
        return match.group(1)
    
    # Padrão: MU_MPGC_...
    match = re.match(r'^MU_([A-Z0-9]+)_', nome)
    if match:
        return match.group(1)
    
    # Padrão: N1_HUB_XX_...
    match = re.match(r'^N1_HUB_([A-Z0-9]+)_', nome)
    if match:
        return match.group(1)
    
    # Padrão: MPGC_... (arquivo começa com sigla conhecida)
    if nome.startswith('MPGC_'):
        return 'MPGC'
    
    # Padrão: TEMA_CIDADE_NomeCurso (ex: INSCRICAO_SÃO PAULO_Mestrado...)
    # Tenta extrair o nome do curso e buscar no mapeamento
    match = re.match(r'^[A-Z]+_(?:SÃO PAULO|RIO DE JANEIRO|BRASÍLIA|BRASILIA)_(.+)$', nome)
    if match:
        nome_curso = match.group(1).strip()
        # Busca exata
        if nome_curso in MAPEAMENTO_CURSO_SIGLA:
            return MAPEAMENTO_CURSO_SIGLA[nome_curso]
        # Busca parcial (para variantes com/sem sufixo)
        for curso, sigla in MAPEAMENTO_CURSO_SIGLA.items():
            if nome_curso.startswith(curso) or curso.startswith(nome_curso):
                return sigla
    
    # Padrão: CIDADE_NomeCurso (sem tema no início)
    match = re.match(r'^(?:SÃO PAULO|RIO DE JANEIRO|BRASÍLIA|BRASILIA)_(.+)$', nome)
    if match:
        nome_curso = match.group(1).strip()
        if nome_curso in MAPEAMENTO_CURSO_SIGLA:
            return MAPEAMENTO_CURSO_SIGLA[nome_curso]
        for curso, sigla in MAPEAMENTO_CURSO_SIGLA.items():
            if nome_curso.startswith(curso) or curso.startswith(nome_curso):
                return sigla
    
    # Fallback: usar o nome da pasta sem prefixo HTML_
    sigla_pasta = pasta.replace('HTML_', '').replace('_', ' ').strip()
    # Pegar apenas a primeira palavra significativa
    partes = sigla_pasta.split()
    if partes:
        return partes[0]
    
    return ''


def testar_conexao():
    """Testa a conexão com o SFMC e mostra diagnóstico."""
    print("\n" + "=" * 60)
    print("TESTE DE CONEXÃO COM SFMC")
    print("=" * 60)
    
    try:
        from sfmc_service import SalesforceMarketingCloudService
        
        print("\n[1] Carregando credenciais do .env...")
        sfmc = SalesforceMarketingCloudService()
        print("    [OK] Credenciais carregadas")
        
        print("\n[2] Testando autenticação OAuth 2.0...")
        result = sfmc.test_connection()
        
        if result['success']:
            print("    [OK] Autenticação bem sucedida!")
            print(f"    REST URL: {result['rest_instance_url']}")
            
            # Tentar criar uma pasta de teste
            print("\n[3] Testando criação de pasta...")
            test_folder_name = f"_TESTE_PASTA_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            folder_id = sfmc.get_or_create_folder(test_folder_name)
            
            if folder_id:
                print(f"    [OK] Pasta criada: ID {folder_id}")
            else:
                print("    [AVISO] Não foi possível criar pasta (pode ser permissão)")
            
            # Tentar criar um asset de teste com atributos
            print("\n[4] Testando criação de asset com atributos...")
            test_html = "<html><body><p>Teste de permissão com atributos</p></body></html>"
            test_result = sfmc.upload_html(
                nome=f"_TESTE_ATRIBUTOS_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                html_content=test_html,
                folder_id=folder_id,
                description="Teste de permissão - pode ser deletado",
                attributes={
                    "Parâmetro 1": "Teste de atributo 1",
                    "Parâmetro 2": "Teste de atributo 2",
                    "Parâmetro 3": "Teste de atributo 3",
                }
            )
            
            if test_result['success']:
                print("    [OK] Permissão de criação confirmada!")
                print(f"    Asset de teste criado: ID {test_result['asset_id']}")
                if folder_id:
                    print(f"    Salvo na pasta: {test_folder_name} (ID: {folder_id})")
                print("\n    *** Você pode deletar os itens de teste no Content Builder ***")
                return True
            else:
                print(f"    [ERRO] {test_result['error']}")
                print("\n" + "=" * 60)
                print("DIAGNÓSTICO: FALTA PERMISSÃO NO INSTALLED PACKAGE")
                print("=" * 60)
                print("""
Para corrigir, acesse o Setup do SFMC:
1. Setup → Apps → Installed Packages
2. Edite seu pacote de integração
3. Na seção 'API Integration', adicione os scopes:
   - Documents and Images → Read/Write
   - Saved Content → Read/Write
4. Salve as alterações
""")
                return False
        else:
            print(f"    [ERRO] {result['message']}")
            return False
            
    except ValueError as e:
        print(f"\n[ERRO] Configuração inválida: {e}")
        print("\nVerifique se o arquivo .env está configurado corretamente.")
        return False
    except ImportError:
        print("\n[ERRO] Não foi possível importar sfmc_service.py")
        return False


def upload_pasta(pasta: str, descricao: str, sfmc, folder_id: int = None) -> dict:
    """
    Faz upload de todos os HTMLs de uma pasta.
    
    Args:
        pasta: Nome da pasta local com os HTMLs
        descricao: Descrição amigável da pasta
        sfmc: Instância do serviço SFMC
        folder_id: ID da pasta no Content Builder (opcional)
    
    Returns:
        Dict com estatísticas de upload
    """
    print(f"\n[PROCESSANDO] {descricao} ({pasta})")
    print("-" * 50)
    
    if not os.path.exists(pasta):
        print(f"  [AVISO] Pasta não encontrada: {pasta}")
        return {"status": "pasta_nao_encontrada", "enviados": 0, "erros": 0}
    
    arquivos_html = glob.glob(os.path.join(pasta, "*.html"))
    if not arquivos_html:
        print(f"  [AVISO] Nenhum HTML encontrado em {pasta}")
        return {"status": "sem_arquivos", "enviados": 0, "erros": 0}
        
    if getattr(sfmc, '_single_file_mode', False):
        arquivos_html = arquivos_html[:1]
        print(f"  [MODO EXEMPLO] Apenas 1 arquivo será enviado.")
    
    print(f"  Encontrados {len(arquivos_html)} arquivos HTML")
    
    # Criar/encontrar pasta no Content Builder
    sfmc_folder_id = folder_id
    if CRIAR_PASTAS_AUTOMATICAMENTE and sfmc_folder_id is None:
        sfmc_path = SFMC_PATHS.get(pasta)

        if sfmc_path:
            caminho_str = "Content Builder > " + " > ".join(sfmc_path)
            print(f"  Hierarquia: {caminho_str}")
            sfmc_folder_id = sfmc.get_or_create_folder_path(sfmc_path)
        else:
            print(f"  Criando/buscando pasta no Content Builder: '{pasta}'...")
            sfmc_folder_id = sfmc.get_or_create_folder(pasta)

        if sfmc_folder_id:
            print(f"  [OK] Pasta no Content Builder: ID {sfmc_folder_id}")
        else:
            print(f"  [ERRO] Não foi possível criar/encontrar pasta no Content Builder.")
            print(f"  [ABORTANDO] Upload cancelado para evitar salvar na raiz.")
            return {"status": "erro_pasta", "enviados": 0, "erros": 0}
    
    enviados = 0
    erros = 0
    
    for idx, arquivo_path in enumerate(arquivos_html, 1):
        nome_arquivo = os.path.basename(arquivo_path)
        nome_asset = os.path.splitext(nome_arquivo)[0]
        
        print(f"  [{idx}/{len(arquivos_html)}] {nome_arquivo}...", end=" ")
        
        try:
            with open(arquivo_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            # Injetar alias nos links <a> com a sigla do curso
            sigla = extrair_sigla_do_arquivo(nome_arquivo, pasta)
            if sigla:
                html_content = injetar_alias_links(html_content, sigla)
            
            # Preparar atributos (incluindo nome do arquivo como referência)
            atributos = ATRIBUTOS_EMAIL_PADRAO.copy()

            # Extrair linha de assunto da meta tag ou <title>
            subject_line = extrair_assunto_do_html(html_content)

            result = sfmc.upload_html(
                nome=nome_asset,
                html_content=html_content,
                folder_id=sfmc_folder_id,
                description=f"Importado em {datetime.now().strftime('%d/%m/%Y %H:%M')} | Pasta: {pasta}",
                attributes=atributos,
                subject_line=subject_line
            )
            
            if result['success']:
                print(f"OK (ID: {result['asset_id']})")
                enviados += 1
            else:
                # Se for erro de permissão, parar tudo
                if "403" in str(result.get('error', '')) or "Insufficient" in str(result.get('error', '')):
                    print(f"ERRO DE PERMISSÃO")
                    print(f"\n  [ABORTANDO] Erro de permissão detectado. Corrija as permissões no SFMC.")
                    return {"status": "erro_permissao", "enviados": enviados, "erros": erros + 1}
                print(f"ERRO: {result['error']}")
                erros += 1
                
        except Exception as e:
            print(f"ERRO: {e}")
            erros += 1
    
    print(f"  Resumo: {enviados} enviados, {erros} erros")
    return {"status": "processado", "enviados": enviados, "erros": erros}


def upload_todas_pastas():
    """Faz upload de todas as pastas configuradas."""
    print("\n" + "=" * 60)
    print("UPLOAD DE TODAS AS PASTAS PARA SFMC")
    print("=" * 60)
    print(f"Criar pastas automaticamente: {'SIM' if CRIAR_PASTAS_AUTOMATICAMENTE else 'NÃO'}")
    print(f"Atributos configurados: {len([v for v in ATRIBUTOS_EMAIL_PADRAO.values() if v])}")
    
    try:
        from sfmc_service import SalesforceMarketingCloudService
        sfmc = SalesforceMarketingCloudService()
        
        print("\n[SFMC] Testando conexão...")
        test_result = sfmc.test_connection()
        
        if not test_result['success']:
            print(f"[ERRO] {test_result['message']}")
            return
        
        print(f"[OK] Conectado ao SFMC")
        
    except Exception as e:
        print(f"[ERRO] {e}")
        return
    
    total_enviados = 0
    total_erros = 0
    
    for pasta, descricao in PASTAS_CONFIG.items():
        resultado = upload_pasta(pasta, descricao, sfmc)
        
        if resultado["status"] == "erro_permissao":
            print("\n[ABORTADO] Upload interrompido por erro de permissão.")
            break
        
        total_enviados += resultado.get("enviados", 0)
        total_erros += resultado.get("erros", 0)
    
    print("\n" + "=" * 60)
    print("RESUMO FINAL")
    print("=" * 60)
    print(f"Total enviados: {total_enviados}")
    print(f"Total erros: {total_erros}")
    print("=" * 60)


def upload_pasta_especifica(nome_pasta: str):
    """Faz upload de uma pasta específica."""

    # Tentar encontrar a pasta: nome exato → uppercase → com prefixo HTML_
    nome_encontrado = None
    for candidato in [nome_pasta, nome_pasta.upper(), f"HTML_{nome_pasta.upper()}"]:
        if candidato in PASTAS_CONFIG:
            nome_encontrado = candidato
            break

    if nome_encontrado is None:
        print(f"\n[ERRO] Pasta '{nome_pasta}' não encontrada.")
        print("\nPastas disponíveis:")
        for p in PASTAS_CONFIG:
            print(f"  - {p}")
        return

    nome_pasta = nome_encontrado
    descricao = PASTAS_CONFIG[nome_pasta]
    
    print("\n" + "=" * 60)
    print(f"UPLOAD DA PASTA: {nome_pasta}")
    print("=" * 60)
    print(f"Criar pastas automaticamente: {'SIM' if CRIAR_PASTAS_AUTOMATICAMENTE else 'NÃO'}")
    
    try:
        from sfmc_service import SalesforceMarketingCloudService
        sfmc = SalesforceMarketingCloudService()
        
        print("\n[SFMC] Testando conexão...")
        test_result = sfmc.test_connection()
        
        if not test_result['success']:
            print(f"[ERRO] {test_result['message']}")
            return
        
        print(f"[OK] Conectado ao SFMC")
        
    except Exception as e:
        print(f"[ERRO] {e}")
        return
    
    resultado = upload_pasta(nome_pasta, descricao, sfmc)
    
    print("\n" + "=" * 60)
    print("RESUMO")
    print("=" * 60)
    print(f"Enviados: {resultado.get('enviados', 0)}")
    print(f"Erros: {resultado.get('erros', 0)}")
    print("=" * 60)


def mostrar_ajuda():
    """Mostra instrucoes de uso."""
    print("""
+==============================================================+
|     UPLOAD DE HTMLs PARA SALESFORCE MARKETING CLOUD          |
+==============================================================+
|                                                              |
|  USO:                                                        |
|    python upload_sfmc.py              # Todas as pastas      |
|    python upload_sfmc.py HTML_INSCRICAO  # Pasta especifica  |
|    python upload_sfmc.py --test       # Testa conexao        |
|    python upload_sfmc.py --help       # Mostra esta ajuda    |
|                                                              |
|  PASTAS DISPONIVEIS:                                         |
|    - HTML_INSCRICAO                                          |
|    - HTML_DIFERE                                             |
|    - HTML_VIDEO_ENCONTROS                                    |
|    - HTML_VIDEOS                                             |
|    - HTML_FLEXIBILIDADE                                      |
|    - HTML_GRADE_CURRICULAR                                   |
|    - HTML_OPORTUNIDADE_INSCRICAO                             |
|    - HTML_ENCANTAMENTO                                       |
|    - HTML_ULTIMAS_SEMANAS                                    |
|    - HTML_ULTIMOS_DIAS                                       |
|    - HTML_CONDICOES_ESPECIAIS                                |
|    - HTML_INTERNACIONALIZACAO                                |
|    - HTML_AREAS_CONHECIMENTO                                 |
|    - HTML_MOMENTO1_ENGAJADOS                                 |
|    - HTML_MOMENTO1_CADASTRADOS                               |
|    - HTML_MOMENTO3_CADASTRADOS                               |
|    - HTML_MOMENTO3_ENGAJADOS                                 |
|    - HTML_NIVEL0_AVISEME                                     |
|    - HTML_NIVEL1_HUB                                         |
|    - HTML_AB_TEST_MPGC                                       |
|    - HTML_MPGC_TEMAS                                         |
|                                                              |
|  FUNCIONALIDADES:                                            |
|    - Cria pastas automaticamente no Content Builder          |
|    - Preenche atributos customizados (Parametro 1-5)         |
|    - Organiza HTMLs por pasta igual ao local                 |
|                                                              |
|  REQUISITOS:                                                 |
|    1. Arquivo .env configurado com credenciais SFMC          |
|    2. Installed Package com permissoes de Assets             |
|                                                              |
+==============================================================+
""")


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    
    single_file_mode = False
    if "--single" in args:
        single_file_mode = True
        args.remove("--single")

    if len(args) > 0:
        arg = args[0]
        
        if arg in ["--help", "-h", "help"]:
            mostrar_ajuda()
        elif arg in ["--test", "-t", "test"]:
            testar_conexao()
        else:
            from sfmc_service import SalesforceMarketingCloudService
            SalesforceMarketingCloudService._single_file_mode = single_file_mode
            upload_pasta_especifica(arg)
    else:
        upload_todas_pastas()
