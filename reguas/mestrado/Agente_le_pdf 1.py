
"""
Processador de Editais de Cursos - Versão Melhorada
Extrai informações de forma mais precisa usando análise de texto + GPT
"""
import sys
import io

# Configurar encoding UTF-8 para Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import json
import requests
import re
import pandas as pd
from pypdf import PdfReader
from tqdm import tqdm
import openai
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE

# Lista de cursos específicos organizados por região
CURSOS_ESPECIFICOS = {
    "BRASÍLIA": [
        "Mestrado e Doutorado Profissional em Economia e Finanças",
        "Mestrado Acadêmico em Políticas Públicas e Governo"
    ],
    "RIO DE JANEIRO": [
        "Mestrado Profissional em Administração Pública (MAP)",
        "Mestrado Profissional em Comunicação Digital e Cultura de Dados",
        "Mestrado Profissional em Gestão Empresarial (MEX)",
        "Master in Management (MIM)",
        "Doutorado Profissional em Administração Pública",
        "Mestrado Profissional em Direito dos Negócios e Arbitragem",
        "Mestrado e Doutorado Acadêmico em Administração",
        "Mestrado e Doutorado Acadêmico em Direito da Regulação",
        "Mestrado e Doutorado Acadêmico em Economia",
        "Mestrado e Doutorado Acadêmico em História, Política e Bens Culturais",
        "Mestrado e Doutorado Acadêmico em Matemática Aplicada e Ciência de Dados",
        "Mestrado e Doutorado Profissional em Bens Culturais e Projetos Sociais",
        "Mestrado e Doutorado Profissional em Economia e Finanças"
    ],
    "SÃO PAULO": [
        "Mestrado Profissional em Administração (MPA)",
        "Mestrado Profissional em Gestão para a Competitividade (MPGC)",
        "Mestrado Profissional em Gestão Internacional (MPGI)",
        "Mestrado Profissional em Gestão e Políticas Públicas (MPGPP)",
        "Mestrado Profissional em Finanças e Economia (MPE)",
        "Mestrado Profissional em Direito e Empreendimento (MPD)",
        "Mestrado Profissional em Relações Internacionais",
        "Doutorado Profissional em Administração de Empresas",
        "Doutorado Profissional em Gestão e Políticas Públicas (DPGPP)",
        "Doutorado Profissional em Finanças e Economia",
        "Doutorado Profissional em Direito e Empreendimento",
        "Mestrado e Doutorado Acadêmico em Administração de Empresas",
        "Mestrado e Doutorado Acadêmico em Administração Pública e Governo",
        "Mestrado e Doutorado Acadêmico em Economia",
        "Mestrado e Doutorado Acadêmico em Direito e Desenvolvimento"
    ]
}

def download_pdf(url: str) -> bytes:
    """Baixa o PDF da URL e retorna os bytes"""
    print(f"📥 Baixando PDF de: {url}")
    resp = requests.get(url)
    resp.raise_for_status()
    print(f"✅ PDF baixado com sucesso ({len(resp.content)} bytes)")
    return resp.content

def extract_text_from_pdf(pdf_bytes: bytes) -> list:
    """Extrai texto de cada página do PDF"""
    pdf_io = io.BytesIO(pdf_bytes)
    reader = PdfReader(pdf_io)
    num_pages = len(reader.pages)
    print(f"📄 PDF tem {num_pages} páginas")
    
    texts = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        texts.append(text)
    
    return texts

def extract_basic_info_from_text(text: str, course_name: str) -> dict:
    """Extrai informações básicas usando regex antes de usar GPT"""
    
    info = {}
    
    # Padrões melhorados para extrair informações específicas
    patterns = {
        'coordenador': [
            # Coordenador com nome completo (parar antes de palavras comuns)
            r'coordenador[ao]?\s+do\s+curso\s+([A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][A-ZÁÀÂÃÉÊÍÓÔÕÚÇ\s]+?)(?:\s+(?:COM|COM\s+UM|PERMITIR|DESENVOLVER|DAR|VICE|DO\s+CURSO|SAIBA|RIO|SÃO|EM|PARA|NO|NA|DE|DA|DO|DOS|DAS|E|OU|&|–|-|\.|,|\n|$))',
            r'coordenação[ao]?\s+([A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][A-ZÁÀÂÃÉÊÍÓÔÕÚÇ\s]+?)(?:\s+(?:COM|COM\s+UM|PERMITIR|DESENVOLVER|DAR|VICE|DO\s+CURSO|SAIBA|RIO|SÃO|EM|PARA|NO|NA|DE|DA|DO|DOS|DAS|E|OU|&|–|-|\.|,|\n|$))',
            # Padrão mais simples para nomes em maiúsculas
            r'coordenador[ao]?\s+do\s+curso\s+([A-ZÁÀÂÃÉÊÍÓÔÕÚÇ]{2,}(?:\s+[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ]{2,}){1,3})',
            r'coordenação[ao]?\s+([A-ZÁÀÂÃÉÊÍÓÔÕÚÇ]{2,}(?:\s+[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ]{2,}){1,3})'
        ],
        'carga_horaria': [
            r'carga\s+horária[ao]?\s*:?\s*(\d+)\s*horas?',
            r'(\d+)\s*horas?\s*de\s+carga\s+horária',
            r'carga\s+horária[ao]?\s*(\d+)\s*horas?',
            # Buscar por padrões como "600 horas"
            r'(\d{3,4})\s*horas?'
        ],
        'duracao': [
            # Duração com unidades completas
            r'duração[ao]?\s*:?\s*(\d+\s*(?:meses?|anos?|mês|ano))',
            r'(\d+\s*(?:meses?|anos?|mês|ano))\s*de\s+duração',
            r'duração[ao]?\s*:?\s*(\d+\s*(?:meses?|anos?|mês|ano))',
            # Duração com descrições mais complexas
            r'duração[ao]?\s*:?\s*([^,\n]+(?:meses?|anos?|mês|ano)[^,\n]*)',
            # Duração em formato "até X anos para Y, até Z anos para W"
            r'duração[ao]?\s*:?\s*([^,\n]+(?:meses?|anos?)[^,\n]*)',
            # Buscar por números seguidos de meses/anos em qualquer lugar
            r'(\d+\s*(?:meses?|anos?|mês|ano))'
        ],
        'modalidade': [
            r'modalidade[ao]?\s*:?\s*(presencial[^,\n]*)',
            r'modalidade[ao]?\s*:?\s*(online[^,\n]*)',
            r'modalidade[ao]?\s*:?\s*(híbrido[^,\n]*)',
            r'modalidade[ao]?\s*:?\s*(a\s+distância[^,\n]*)',
            # Buscar por "presencial, em [cidade]"
            r'modalidade[ao]?\s*:?\s*([^,\n]+presencial[^,\n]*)',
            r'modalidade[ao]?\s*:?\s*([^,\n]+)'
        ],
        'trabalho_conclusao': [
            r'trabalho\s+de\s+conclusão[ao]?\s*:?\s*([^,\n]+)',
            r'dissertação[ao]?\s*:?\s*([^,\n]+)',
            r'tese[ao]?\s*:?\s*([^,\n]+)',
            r'projeto\s+final\s*:?\s*([^,\n]+)',
            # Buscar por "produção técnico-intelectual"
            r'produção\s+técnico-intelectual[^,\n]*',
            # Buscar por "trabalho final"
            r'trabalho\s+final[^,\n]*'
        ],
        'titulacao': [
            r'titulação[ao]?\s*:?\s*([^,\n]+)',
            r'grau\s*:?\s*([^,\n]+)',
            r'diploma\s*:?\s*([^,\n]+)',
            # Buscar por "Mestre em..." ou "Doutor em..."
            r'(?:Mestre|Doutor|Mestra|Doutora)\s+em\s+[^,\n]+'
        ],
        'horario': [
            r'horário[ao]?\s*:?\s*([^,\n]+)',
            r'funcionamento\s*:?\s*([^,\n]+)',
            r'período\s*:?\s*([^,\n]+)',
            # Buscar por padrões de horário como "dois encontros por semana"
            r'(?:dois|três|quatro|cinco)\s+encontros?\s+[^,\n]*',
            r'entre\s+\d+h\s+e\s+\d+h\d*[^,\n]*'
        ]
    }
    
    
    text_upper = text.upper()
    text_original = text  # Manter texto original também
    
    for campo, pattern_list in patterns.items():
        for pattern in pattern_list:
            # Para coordenador, tentar no texto original e upper
            if campo == 'coordenador':
                matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
                if not matches:
                    matches = re.findall(pattern, text_upper, re.IGNORECASE | re.MULTILINE)
            else:
                matches = re.findall(pattern, text_upper, re.IGNORECASE | re.MULTILINE)
            
            if matches:
                valor = matches[0].strip()
                
                # Limpeza adicional para coordenador
                if campo == 'coordenador':
                    # Remover quebras de linha e espaços múltiplos
                    valor = re.sub(r'\s+', ' ', valor)
                    # Remover palavras comuns que não fazem parte do nome
                    stop_words = ['COM UM', 'PERMITIR', 'DESENVOLVER', 'DAR ACESSO', 'FORMAR', 
                                  'TRANSFORMANDO', 'VICE', 'DO CURSO', 'SAIBA MAIS', 'RIO DE JANEIRO',
                                  'SÃO PAULO', 'BRASÍLIA', 'O CURSO TEM']
                    for word in stop_words:
                        if word in valor.upper():
                            valor = valor[:valor.upper().find(word)].strip()
                
                # Limpeza adicional para duração
                if campo == 'duracao':
                    valor = re.sub(r'\s+', ' ', valor)
                
                info[campo] = valor
                break
        else:
            info[campo] = "Não encontrado"
    
    # Detectar tipo de curso
    if 'PROFISSIONAL' in text_upper:
        info['tipo_curso'] = 'Profissional'
    elif 'ACADÊMICO' in text_upper or 'ACADEMICO' in text_upper:
        info['tipo_curso'] = 'Acadêmico'
    else:
        info['tipo_curso'] = 'Não especificado'
    
    # Detectar nível
    if 'MESTRADO E DOUTORADO' in text_upper:
        info['nivel'] = 'Mestrado e Doutorado'
    elif 'DOUTORADO' in text_upper:
        info['nivel'] = 'Doutorado'
    elif 'MESTRADO' in text_upper:
        info['nivel'] = 'Mestrado'
    else:
        info['nivel'] = 'Não especificado'
    
    return info

def find_course_pages_improved(texts: list) -> dict:
    """Encontra páginas dos cursos usando busca mais inteligente, evitando índices"""
    
    course_pages = {}
    
    # Identificar páginas que parecem ser índice/sumário (muitos cursos em uma página)
    index_pages = set()
    for i, text in enumerate(texts, start=1):
        # Se uma página tem muitas ocorrências de "Mestrado" ou "Doutorado", é provavelmente um índice
        mestrado_count = text.upper().count('MESTRADO')
        doutorado_count = text.upper().count('DOUTORADO')
        coordenador_count = text.upper().count('COORDENADOR')
        
        if (mestrado_count + doutorado_count) > 20 and coordenador_count < 2:
            index_pages.add(i)
            print(f"📑 Página {i} identificada como índice (M:{mestrado_count} D:{doutorado_count})")
    
    for regiao, cursos in CURSOS_ESPECIFICOS.items():
        print(f"\n🏙️ Processando região: {regiao} com {len(cursos)} cursos")
        course_pages[regiao] = {}
        
        for curso in cursos:
            print(f"🔍 Procurando: {curso} em {regiao}")
    
            curso_upper = curso.upper().strip()
            regiao_upper = regiao.upper().strip()

            candidates = []

            for i, text in enumerate(texts, start=1):
                if i in index_pages:
                    continue
                
                text_upper = text.replace("\n", " ").replace("  ", " ").upper()
                
                # Verificar se a região está presente (match exato, sem case sensitive)
                if regiao_upper not in text_upper:
                    continue
                
                # Verificar se há outras regiões (evitar páginas com múltiplas regiões)
                other_regions = [r for r in CURSOS_ESPECIFICOS.keys() if r != regiao]
                if any(other_reg.upper() in text_upper for other_reg in other_regions):
                    continue
                
                # Verificar se o curso aparece exatamente igual (sem case sensitive)
                if curso_upper not in text_upper:
                    continue
                
                # Se passou em todos os filtros, guardar candidato
                candidates.append((i, text))
            
            # Exibir resultados
            if candidates:
                print(f"✅ {len(candidates)} páginas encontradas para {curso} em {regiao}: {[i for i, _ in candidates]}")
            else:
                print(f"❌ Nenhuma página encontrada para {curso} em {regiao}")
            
    
            if candidates:
                # Escolher a melhor página
                best_page,text_full = candidates[0]
                text_len = len(text_full)
               
                # Verificar se 'Carga horária' está presente na página candidata
                text_current = texts[best_page-1].upper() if best_page-1 < len(texts) else ""
                found_carga = 'CARGA HORÁRIA' in text_current or 'CARGA HORARIA' in text_current
                extra_pages = None
                if not found_carga and best_page < len(texts):
                    text_next = texts[best_page].upper()
                    found_carga_next = 'CARGA HORÁRIA' in text_next or 'CARGA HORARIA' in text_next
                    if found_carga_next:
                        # Se encontrar na próxima página, associar ambas
                        extra_pages = [best_page, best_page+1]
                        print(f"   ⚠️ 'Carga horária' encontrada na página {best_page+1}, associando páginas {best_page} e {best_page+1}")
                        course_pages[regiao][curso] = extra_pages
                    else:
                        course_pages[regiao][curso] = best_page
                        print(f"   ✅ Encontrado na página {best_page} ")
                else:
                    course_pages[regiao][curso] = best_page
                    print(f"   ✅ Encontrado na página {best_page}")
            else:
                print(f"   ❌ Não encontrado")
                course_pages[regiao][curso] = None
    
    return course_pages

def extract_course_details_improved(client, text: str) -> dict:
    """Extrai detalhes do curso usando análise local + GPT"""
    
    # Depois, usar GPT para informações mais complexas
    SYSTEM_PROMPT = f"""
    ### PERSONA ###
    Você é um especialista em extrair informações de editais de cursos stricto sensu.

    ### TAREFA ###
    Analisar o texto do edital e extrair informações específicas do curso.

    ### INSTRUÇÕES DETALHADAS ###
0. NOME DO CURSO: Procure por "Nome do curso:" seguido do nome.
1. COORDENADOR: Procure por "Coordenador do curso:" seguido do nome. Extraia APENAS o nome completo, parando antes de palavras como "COM", "PERMITIR", "DESENVOLVER", etc.
2. CARGA HORÁRIA: Procure por números seguidos de "horas" (ex: "600 horas", "525 horas")
3. DURAÇÃO: Procure por números seguidos de "meses" ou "anos" (ex: "24 meses", "2 anos", "até 48 meses")
4. MODALIDADE: Procure por "presencial", "online", "híbrido", "a distância"
5. TRABALHO DE CONCLUSÃO: Procure por "dissertação", "tese", "projeto final", "produção técnico-intelectual"
6. TITULAÇÃO: Procure por "Mestre em...", "Doutor em...", ou descrições de diploma
7. HORÁRIO: Procure por informações sobre dias da semana, horários, encontros
8. PÚBLICO-ALVO: Procure por quem pode se inscrever no curso
9. OBJETIVOS: Procure por objetivos, competências, habilidades que o curso desenvolve
10. LINHA DE PESQUISA: Procure por linha de pesquisa do curso

### GUARDRAILS ###
- Responda APENAS o JSON válido
- Se uma informação estiver no texto, extraia-a exatamente como está
- Garanta que todo o conteúdo de cada tópico esteja completo de acordo com o arquivo de entrada
- Mantenha o texto na íntegra e não faça resumos
- Se não estiver disponível, responda "Não informado"
- Para coordenador: extraia apenas o nome, sem texto adicional
- Para duração: sempre inclua a unidade (meses/anos)
- Manter a norma de escrita de acordo com a lingua portuguesa do Brasil (Exemplo: Maíusculo no início de cada frase, etc)

### FORMATO DE RESPOSTA ###
Formato de resposta (JSON):
{{
    "nome_curso": "Nome completo do curso",
    "regiao": "Região/Cidade",
    "coordenador": "Nome completo do coordenador (sem texto extra), somente com a primeira letra maiúscula",
    "abertura": "Texto resumido do curso com frase de efeito, na maioria das vezes, está logo após o nome do coordenador"
    "tipo_curso": "Acadêmico ou Profissional",
    "nivel": "Mestrado, Doutorado ou Mestrado e Doutorado",
    "carga_horaria": "Carga horária com unidades (manter nesse formato apenas: 600 horas)",
    "duracao": "Duração com unidades (ex: 24 meses, 2 anos)",
    "modalidade": "Modalidade completa (ex: Presencial, em São Paulo)",
    "trabalho_conclusao": "Tipo de trabalho (ex: Dissertação, Tese, Projeto Final)",
    "titulacao": "Titulação completa (ex: Mestre em Administração)",
    "horario": "Horário detalhado (ex: Dois encontros por semana, às terças e quintas)",
    "publico_alvo": "Público-alvo específico",
    "objetivos": "Objetivos do curso completo sem resumos",
    "linha_de_pesquisa": "linha de pesquisa, apenas o nomes, sem resumos",
    "diferenciais": "Diferenciais do curso baseado em todo o contexto do curso que gere engajamento e mostre o diferencial",
    "requisitos": "Requisitos para ingresso"
  }}

"""
    resp = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Texto do edital para análise:\n\n{text}"}  # Limitar texto para não exceder tokens
        ],
        temperature=0,
        max_tokens=3500  # Aumentar limite para respostas mais completas
    )

    response_text = resp.choices[0].message.content.strip()
    print(f"response_text: {response_text}")   
    # Tentar extrair JSON da resposta
      
    return response_text    

def main():
    course_details = {}

    try:
        # 1. Configuração
        url = "https://www18.fgv.br/Mailing/2025/EAESP/Catalogo_Unificado_Scricto_Sensu_FGV/Catalogo_Unificado_Scricto_Sensu_FGV.pdf"
        
        # 2. Baixar e extrair PDF
        pdf_bytes = download_pdf(url)
        texts = extract_text_from_pdf(pdf_bytes)
        
        # 3. Encontrar páginas dos cursos específicos (método melhorado)
        print("\n🔍 Procurando cursos específicos (método melhorado)...")
        course_pages = find_course_pages_improved(texts)
        print(f"course_pages: {course_pages}")
    # except Exception as e:
    #     print(f"❌ Erro ao processar: {e}")
    #     import traceback
    #     traceback.print_exc()

        # 4. Configurar cliente OpenAI
        print("\n🤖 Configurando cliente OpenAI...")
        
        try:
            with open('Chave_openAI.txt', 'r') as f:
                api_key = f.read().strip()
        except FileNotFoundError:
            print("❌ Arquivo 'Chave_openAI.txt' não encontrado!")
            print("📝 Criando arquivo de exemplo...")
            with open('Chave_openAI.txt', 'w') as f:
                f.write("SUA_API_KEY_AQUI")
            print("✅ Arquivo criado. Edite com sua API key e execute novamente.")
        
        
        client = openai.OpenAI(api_key=api_key)
        
        # Teste de conexão
        test_resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": "Teste"}],
            max_tokens=10
        )
        print("✅ Conexão com OpenAI estabelecida!")
        
        # 5. Extrair detalhes dos cursos encontrados
        print("\n📝 Extraindo detalhes dos cursos (método melhorado)...")
        
        for regiao, cursos in course_pages.items():
            course_details[regiao] = {}
            
            for curso, pagina in tqdm(cursos.items(), desc=f"Processando {regiao}"):
                if pagina:
                    if isinstance(pagina, list):
                        selected_page = [p-1 for p in pagina if 0 <= p-1 < len(texts)]
                        text_content = "\n\n".join([texts[p] for p in selected_page])
                        print(f"curso: {curso} - pagina: {pagina}")
                    else:
                        idx = pagina-1 if 0<=pagina-1<len(texts) else None
                        if idx is not None:
                            text_content = texts[idx]
                            print(f"curso: {curso} - pagina: {pagina}")
                        else:
                            text_content = "Valor inválido"
                            print(f"pagina fora do esperado")
                    # Extrair texto da página e páginas adjacentes para mais contexto
                    # Expandir mais o contexto para capturar informações que podem estar em seções próximas
                    #start_page = max(0, pagina-2)  # 2 páginas antes
                    #end_page = min(len(texts), pagina+4)  # 4 páginas depois
                    #text_content = "\n\n".join(texts[start_page:end_page])
                    
                    # Se o texto for muito curto, expandir ainda mais
                    if len(text_content) < 2000:
                        start_page = max(0, pagina-3)
                        end_page = min(len(texts), pagina+6)
                        text_content = "\n\n".join(texts[start_page:end_page])
                    
                    print(f"\n📄 Processando {curso} (página {pagina})...")
                    detalhes = extract_course_details_improved(client, text_content)
                    
                    course_details[regiao][curso] = detalhes
                    
                    
                else:
                    course_details[regiao][curso] = {
                        "nome_curso": curso,
                        "regiao": regiao,
                        "coordenador": "Curso não encontrado no edital",
                        "tipo_curso": "Não encontrado",
                        "nivel": "Não encontrado",
                        "carga_horaria": "Não encontrado",
                        "duracao": "Não encontrado",
                        "modalidade": "Não encontrado",
                        "trabalho_conclusao": "Não encontrado",
                        "titulacao": "Não encontrado",
                        "horario": "Não encontrado",
                        "publico_alvo": "Não encontrado",
                        "objetivos": "Curso não encontrado no edital original",
                        "area_concentracao": "Não encontrado",
                        "diferenciais": "Não encontrado",
                        "requisitos": "Não encontrado",
                        "pagina_origem": "Não encontrado"
                    }
        
      

        df_bd_cursos = pd.DataFrame()

        for cidade in course_details.keys():
            print(cidade)
            for curso in course_details[cidade].keys():
                inicio = course_details[cidade][curso].find("{")
                fim = course_details[cidade][curso].find("}")
                string_json = course_details[cidade][curso][inicio:fim+1]
                json_curso = json.loads(string_json)
            # print(curso)
            # print(course_details[cidade][curso])
                print(json_curso)
                df_bd_cursos = df_bd_cursos.join(pd.Series(json_curso, name=f'{cidade}_{curso}'), how='outer')
                print('-'*100)


        df_bd_cursos.T.to_excel('bd_cursos.xlsx', index=True, engine='openpyxl')
        
    except Exception as e:
        print(f"❌ Erro ao processar: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()