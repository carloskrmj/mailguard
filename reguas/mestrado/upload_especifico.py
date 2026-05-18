import os
import glob
import re
from sfmc_service import SalesforceMarketingCloudService
from html_utils import extrair_assunto_do_html, injetar_alias_links

def remover_flight(nome_arquivo):
    # Novo padrão: MU_M2-SIGLA_262_26331_tema_Segmento_V0_Regular → mantém como está
    # Padrão antigo (legado): remove 'Flight_12345_' para compatibilidade com arquivos gerados antes da correção
    return re.sub(r'Flight_\d+_', '', nome_arquivo)

def main():
    sfmc = SalesforceMarketingCloudService()
    test_result = sfmc.test_connection()
    if not test_result['success']:
        print("Erro de conexão com SFMC")
        return

    # Pastas e caminhos no Content Builder conforme solicitado pelo usuário
    path_n2_html = ["MU", "MU 2026", "Nivel 2", "MOMENTO 2 (HTML)"]
    path_n2_sms = ["MU", "MU 2026", "Nivel 2", "SMS", "MOMENTO 2 (SMS)"]
    path_n3_html = ["MU", "MU 2026", "Nivel 3", "M3 (HTML)"]
    path_n3_sms = ["MU", "MU 2026", "Nivel 3", "SMS", "M2 (SMS)"]
    
    # 1. Obter ou criar as pastas no SFMC
    print("Criando/Obtendo pastas no Content Builder...")
    folder_n2_html_id = sfmc.get_or_create_folder_path(path_n2_html)
    folder_n2_sms_id = sfmc.get_or_create_folder_path(path_n2_sms)
    folder_n3_html_id = sfmc.get_or_create_folder_path(path_n3_html)
    folder_n3_sms_id = sfmc.get_or_create_folder_path(path_n3_sms)

    cursos_filtros = {
        "MPAPN": ["_video_"],
        "MGEI": ["_video_"],
        "MPDNA": ["_video_"],
        "MPGI": ["_video_", "_encantamento_"],
        "MPGPP": ["_video_", "_encantamento_"]
    }

    base_dirs = ["N2_MOMENTO2", "N3_MOMENTO2"]
    sub_dirs = ["EMAIL", "SMS"]

    for base in base_dirs:
        for sub in sub_dirs:
            # Determinando Folder ID e tipo
            if base == "N2_MOMENTO2" and sub == "EMAIL":
                folder_id = folder_n2_html_id
                ext = ".html"
                tipo = "html"
            elif base == "N2_MOMENTO2" and sub == "SMS":
                folder_id = folder_n2_sms_id
                ext = ".txt"
                tipo = "sms"
            elif base == "N3_MOMENTO2" and sub == "EMAIL":
                folder_id = folder_n3_html_id
                ext = ".html"
                tipo = "html"
            elif base == "N3_MOMENTO2" and sub == "SMS":
                folder_id = folder_n3_sms_id
                ext = ".txt"
                tipo = "sms"
            else:
                continue
                
            for curso, temas in cursos_filtros.items():
                source_dir = os.path.join(base, sub, curso)
                if not os.path.exists(source_dir):
                    continue
                
                print(f"\nProcessando {source_dir} -> SFMC Folder ID: {folder_id} ({tipo})")
                
                pattern = os.path.join(source_dir, f"*{ext}")
                files = glob.glob(pattern)
                
                if not files:
                    print(f"  Nenhum arquivo {ext} encontrado em {source_dir}.")
                    continue

                for f in files:
                    nome_arquivo = os.path.basename(f)
                    
                    # Checar se o arquivo corresponde a um dos temas solicitados para esse curso
                    if not any(tema in nome_arquivo for tema in temas):
                        continue
                    
                    nome_asset = os.path.splitext(nome_arquivo)[0]
                    # Remover o flight do nome do asset
                    nome_asset_clean = remover_flight(nome_asset)
                    
                    # Adicionar sufixo para evitar coliso de nomes entre HTML e SMS
                    if tipo == "sms":
                        nome_asset_final = f"{nome_asset_clean}_SMS"
                    else:
                        nome_asset_final = nome_asset_clean
                    
                    try:
                        with open(f, 'r', encoding='utf-8') as file:
                            content = file.read()
                    except UnicodeDecodeError:
                        with open(f, 'r', encoding='latin-1') as file:
                            content = file.read()

                    print(f"  Enviando arquivo '{nome_arquivo}' como Asset '{nome_asset_final}'...")
                    
                    if tipo == "html":
                        # Extrair assunto e alias
                        content = injetar_alias_links(content, curso)
                        subject_line = extrair_assunto_do_html(content)
                        
                        atributos = {
                            "Parâmetro 1": "",
                            "Parâmetro 2": "",
                            "Parâmetro 3": "",
                            "Parâmetro 4": "",
                            "Parâmetro 5": ""
                        }
                        
                        result = sfmc.upload_html(
                            nome=nome_asset_final,
                            html_content=content,
                            folder_id=folder_id,
                            description=f"Importado automaticamente sem Flight ({curso})",
                            attributes=atributos,
                            subject_line=subject_line
                        )
                    else:
                        # Para SMS
                        result = sfmc.upload_sms(
                            nome=nome_asset_final,
                            message_content=content,
                            folder_id=folder_id,
                            description=f"Importado automaticamente sem Flight ({curso})"
                        )
                    
                    if result['success']:
                        print(f"    [OK] (ID: {result['asset_id']}) - Upload com sucesso!")
                    else:
                        print(f"    [ERRO] {result.get('error', 'Desconhecido')}")

if __name__ == '__main__':
    main()
