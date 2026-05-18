import os
import pandas as pd
import shutil
import zipfile

def main():
    print("=" * 60)
    print("GERADOR DE HEADERS WHATSAPP POR SIGLA")
    print("=" * 60)
    
    excel_path = 'SIGLAS POR CURSO.xlsx'
    source_image = 'headerwhatsapp.png'
    base_dir = "HEADERS_WHATSAPP"
    zip_name = "HEADERS_WHATSAPP.zip"
    
    if not os.path.exists(excel_path):
        print(f"Erro: O arquivo '{excel_path}' não foi encontrado.")
        return
        
    if not os.path.exists(source_image):
        print(f"Erro: O arquivo '{source_image}' não foi encontrado.")
        return
        
    print(f"\nLendo as siglas do arquivo: {excel_path}...")
    try:
        df = pd.read_excel(excel_path)
        if 'SIGLA' not in df.columns:
            print("Erro: A coluna 'SIGLA' não foi encontrada na planilha.")
            return
        
        # Obter lista limpa e única de siglas
        siglas = [str(s).strip() for s in df['SIGLA'].dropna().unique() if str(s).strip()]
        print(f"-> Encontradas {len(siglas)} siglas válidas da planilha.")
    except Exception as e:
        print(f"Erro ao ler a planilha: {e}")
        return
        
    # Limpa a pasta se já existir
    if os.path.exists(base_dir):
        print(f"Limpando o diretório {base_dir}/ existente...")
        shutil.rmtree(base_dir)
    os.makedirs(base_dir, exist_ok=True)
    
    # Adicionar "institucional" conforme solicitado
    if "institucional" not in siglas:
        siglas.append("institucional")
        print("-> Adicionada a sigla extra 'institucional'.\n")
        
    print(f"Iniciando cópia da imagem '{source_image}' para {len(siglas)} arquivos...")
    count = 0
    for sigla in siglas:
        dest_path = os.path.join(base_dir, f"{sigla}.png")
        shutil.copy2(source_image, dest_path)
        count += 1
        
    print(f"\n[OK] Foram gerados {count} arquivos na pasta '{base_dir}/'.")
    
    print(f"Criando arquivo ZIP '{zip_name}'...")
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(base_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.join(base_dir, file)
                zipf.write(file_path, arcname)
                
    print(f"\n[OK] Arquivo ZIP '{zip_name}' gerado com sucesso!")
    print("Fluxo finalizado com sucesso!")

if __name__ == '__main__':
    main()
