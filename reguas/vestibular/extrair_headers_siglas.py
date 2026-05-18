import os
import re
import urllib.request
import pandas as pd
import shutil

def extract_headers():
    """
    Extrai URLs dos headers especificamente do script agente_html_vest_geral.py.
    """
    headers = []
    file_path = 'agente_html_vest_geral.py'
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # Encontra a lista URL_HEADERS
            match = re.search(r'URL_HEADERS\s*=\s*\[(.*?)\]', content, re.DOTALL)
            if match:
                urls_str = match.group(1)
                # Extrai cada URL da lista
                urls = re.findall(r'https://[^\s\'"]*\.png', urls_str, re.IGNORECASE)
                for u in urls:
                    if u not in headers:
                        headers.append(u)
    return headers

def extrair_headers_cadastrados():
    """Fallback para buscar em outros arquivos se precisar."""
    headers = []
    for f_name in ['agente_html_vest_cadastrados.py']:
        if os.path.exists(f_name):
            with open(f_name, 'r', encoding='utf-8') as f:
                content = f.read()
                match = re.search(r'URL_HEADERS\s*=\s*\[(.*?)\]', content, re.DOTALL)
                if match:
                    urls_str = match.group(1)
                    urls = re.findall(r'https://[^\s\'"]*\.png', urls_str, re.IGNORECASE)
                    for u in urls:
                        if u not in headers:
                            headers.append(u)
    return headers

def main():
    print("=" * 60)
    print("GERADOR DE HEADERS MESCLADOS POR SIGLA")
    print("=" * 60)
    
    print("\nProcurando configurações de headers no projeto...")
    # Tenta usar os headers gerais (inscrevase). Se o usuário quiser os cadastrados, pode trocar.
    urls = extract_headers()
    if not urls:
        urls = extrair_headers_cadastrados()
        
    if not urls:
        print("Nenhum header foi encontrado nos scripts. Usando fallback...")
        urls = [
            "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/inscrevase_v1.png",
            "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/inscrevase_v2.png",
            "https://www18.fgv.br/mailing/_EXT/2026/RJ/VESTIBULAR/27333_header26/inscrevase_v3.png"
        ]
    
    print(f"-> Encontrados {len(urls)} modelos de headers:")
    for u in urls:
        print(f"   - {u.split('/')[-1]}")
    
    # Processar a planilha Excel
    excel_path = 'SIGLAS POR CURSO.xlsx'
    if not os.path.exists(excel_path):
        print(f"\nErro: O arquivo '{excel_path}' não foi encontrado.")
        return
        
    print(f"\nLendo as siglas do arquivo: {excel_path}...")
    try:
        df = pd.read_excel(excel_path)
        if 'SIGLA' not in df.columns:
            print("Erro: A coluna 'SIGLA' não foi encontrada na planilha.")
            return
        
        # Obter lista limpa e única de siglas
        siglas = [str(s).strip() for s in df['SIGLA'].dropna().unique() if str(s).strip()]
        print(f"-> Encontradas {len(siglas)} siglas válidas.\n")
    except Exception as e:
        print(f"Erro ao ler a planilha: {e}")
        return
    
    # Criar diretório base para os resultados
    base_dir = "HEADERS_MESCLADOS"
    
    # Limpa a pasta se já existir para não misturar conteúdos
    if os.path.exists(base_dir):
        print(f"Limpando o diretório {base_dir}/ existente...")
        shutil.rmtree(base_dir)
    os.makedirs(base_dir, exist_ok=True)
    
    print(f"Iniciando download e cópia dos headers (Saída: {base_dir}/)...")
    
    # Baixar todos os modelos unicos para a maquina antes
    cache_headers = {}
    for i, url in enumerate(urls):
        base_name = url.split('/')[-1]
        temp_path = f"temp_header_{i}.png"
        print(f"  Baixando modelo {i+1}: {base_name}...")
        try:
            urllib.request.urlretrieve(url, temp_path)
            cache_headers[i] = temp_path
        except Exception as e:
            print(f"    [ERRO] Falha ao baixar {url}: {e}")
    
    # Faz o Round-Robin (mesclagem) das siglas com as imagens baixadas
    count = 0
    if cache_headers:
        total_modelos = len(cache_headers)
        for i, sigla in enumerate(siglas):
            # Alterna sequencialmente entre os modelos baixados
            modelo_index = i % total_modelos
            
            src_path = cache_headers[modelo_index]
            dest_path = os.path.join(base_dir, f"{sigla}.png")
            shutil.copy2(src_path, dest_path)
            count += 1
            
        # Limpar arquivos baixados
        for temp_path in cache_headers.values():
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
        print(f"\n[OK] Foram gerados {count} arquivos na pasta '{base_dir}/', distribuindo os {total_modelos} headers de forma cíclica entre as siglas.")
    else:
        print("\n[ERRO] Nenhum modelo de imagem pôde ser baixado.")
    
    print("Fluxo finalizado com sucesso!")

if __name__ == '__main__':
    main()
