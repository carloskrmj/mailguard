import os
import glob
from sfmc_service import SalesforceMarketingCloudService
from html_utils import extrair_assunto_do_html, injetar_alias_links

def main():
    sfmc = SalesforceMarketingCloudService()
    test_result = sfmc.test_connection()
    if not test_result['success']:
        print("Erro de conexão com SFMC")
        return

    # Pastas e caminhos no Content Builder
    path_n2_html = ["MU", "MU 2026", "Nivel 2", "MOMENTO 2"]
    path_n2_sms = ["MU", "MU 2026", "Nivel 2", "SMS", "MOMENTO 2"]
    path_n3_html = ["MU", "MU 2026", "Nivel 3", "M2"]
    path_n3_sms = ["MU", "MU 2026", "Nivel 3", "SMS", "M2"]
    
    # 1. Obter ou criar as pastas no SFMC
    print("Criando/Obtendo pastas no Content Builder...")
    folder_n2_html_id = sfmc.get_or_create_folder_path(path_n2_html)
    folder_n2_sms_id = sfmc.get_or_create_folder_path(path_n2_sms)
    folder_n3_html_id = sfmc.get_or_create_folder_path(path_n3_html)
    folder_n3_sms_id = sfmc.get_or_create_folder_path(path_n3_sms)

    tasks = [
        ("Nivel 2/MOMENTO 2", ".html", folder_n2_html_id, "html"),
        ("Nivel 2/SMS/MOMENTO 2", ".txt", folder_n2_sms_id, "sms"),
        ("Nivel 3/M2", ".html", folder_n3_html_id, "html"),
        ("Nivel 3/SMS/M2", ".txt", folder_n3_sms_id, "sms")
    ]

    for source_dir, ext, folder_id, tipo in tasks:
        print(f"\nProcessando {source_dir} -> SFMC Folder ID: {folder_id} ({tipo})")
        
        pattern = os.path.join(source_dir, f"*{ext}")
        files = glob.glob(pattern)
        
        if not files:
            print(f"  Nenhum arquivo {ext} encontrado em {source_dir}.")
            continue

        for f in files:
            nome_arquivo = os.path.basename(f)
            nome_asset = os.path.splitext(nome_arquivo)[0]
            
            with open(f, 'r', encoding='utf-8') as file:
                content = file.read()

            print(f"  Enviando {nome_arquivo}...")
            
            if tipo == "html":
                # Extrair assunto e alias
                content = injetar_alias_links(content, "MPA")
                subject_line = extrair_assunto_do_html(content)
                
                atributos = {
                    "Parâmetro 1": "",
                    "Parâmetro 2": "",
                    "Parâmetro 3": "",
                    "Parâmetro 4": "",
                    "Parâmetro 5": ""
                }
                
                result = sfmc.upload_html(
                    nome=nome_asset,
                    html_content=content,
                    folder_id=folder_id,
                    description=f"Importado automaticamente (M2)",
                    attributes=atributos,
                    subject_line=subject_line
                )
            else:
                # Para SMS
                result = sfmc.upload_sms(
                    nome=nome_asset,
                    message_content=content,
                    folder_id=folder_id,
                    description=f"Importado automaticamente (M2)"
                )
            
            if result['success']:
                print(f"    OK (ID: {result['asset_id']})")
            else:
                print(f"    ERRO: {result.get('error', 'Desconhecido')}")

if __name__ == '__main__':
    main()
