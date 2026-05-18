import os
import glob
import base64
from sfmc_service import SalesforceMarketingCloudService

def upload_headers():
    pasta = "HEADERS"
    print(f"Iniciando upload das imagens da pasta: {pasta}")
    
    sfmc = SalesforceMarketingCloudService()
    
    test_result = sfmc.test_connection()
    if not test_result['success']:
        print(f"Erro de conexão: {test_result['message']}")
        return
        
    print(f"[{test_result['message']}]")
    
    # Busca ou cria a pasta HEADERS no Content Builder
    folder_id = sfmc.get_or_create_folder(pasta)
    if not folder_id:
        print(f"Erro ao obter/criar pasta {pasta} no SFMC")
        return
        
    print(f"Pasta {pasta} confirmada no SFMC. ID: {folder_id}")
    
    arquivos = glob.glob(os.path.join(pasta, "*.png")) + glob.glob(os.path.join(pasta, "*.jpg"))
    if not arquivos:
        print("Nenhuma imagem encontrada na pasta.")
        return
        
    print(f"Encontradas {len(arquivos)} imagens. Iniciando envio...")
    
    enviados = 0
    erros = 0
    
    for arquivo in arquivos:
        nome_arquivo = os.path.basename(arquivo)
        nome_asset = os.path.splitext(nome_arquivo)[0]
        extensao = os.path.splitext(nome_arquivo)[1].replace('.', '').lower()
        
        print(f"Enviando {nome_arquivo}...", end=" ")
        
        with open(arquivo, 'rb') as f:
            conteudo = f.read()
            
        result = sfmc.upload_image(
            nome=nome_asset,
            file_content=conteudo,
            extension=extensao,
            folder_id=folder_id,
            description=f"Imagem enviada do diretório {pasta}"
        )
        
        if result['success']:
            print(f"OK (ID: {result['asset_id']})")
            enviados += 1
        else:
            print(f"ERRO: {result.get('error')}")
            erros += 1
            
    print(f"\nUpload concluído! Enviados: {enviados}, Erros: {erros}")

if __name__ == "__main__":
    upload_headers()
