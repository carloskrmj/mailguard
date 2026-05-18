import os
import glob
import re
import docx
from openai import OpenAI

# Initialize OpenAI Client (it picks up OPENAI_API_KEY from env, or we can read from file)
try:
    with open("Chave_openAI.txt", "r") as f:
        api_key = f.read().strip()
    client = OpenAI(api_key=api_key)
except:
    client = OpenAI()

# HTML files - finalize sua vaga replacement
html_files = glob.glob('N3_MOMENTO2/EMAIL/**/*.html', recursive=True)
count_html_replacements = 0
for filepath in html_files:
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        if "corpo-docente" in filepath:
            new_content = content.replace("finalize sua vaga", "garanta sua vaga")
        else:
            new_content = content.replace("finalize sua vaga", "finalize sua inscrição")
            
        if new_content != content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
            count_html_replacements += 1
            
    except Exception as e:
        print(f"Error processing HTML {filepath}: {e}")

print(f"Replaced 'finalize sua vaga' in {count_html_replacements} HTML files.")

# DOCX Files - sem comprometer a carreira replacement
docx_files = glob.glob('N3_MOMENTO2/WHATSAPP/**/*flex*.docx', recursive=True)
count_docx_replacements = 0
for filepath in docx_files:
    try:
        doc = docx.Document(filepath)
        changed = False
        for paragraph in doc.paragraphs:
            if "sem comprometer" in paragraph.text:
                paragraph.text = re.sub(r'sem comprometer\s+[a|o]*\s*carreira', 'conciliando estudos e rotina', paragraph.text)
                changed = True
        if changed:
            doc.save(filepath)
            count_docx_replacements += 1
    except Exception as e:
        print(f"Error processing DOCX {filepath}: {e}")

print(f"Replaced negative phrases in {count_docx_replacements} DOCX files.")

# Corpo Docente HTML bullet text sorting using OpenAI
count_bullets_fixed = 0
corpo_docente_files = [f for f in html_files if "corpo-docente" in f]

for filepath in corpo_docente_files:
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extract the 4 bullet points. We know they are wrapped in <table...><p>{label}:</p><p>{text}</p>
        # Let's extract the texts specifically mapping them.
        pattern = r"(<td valign=\"top\"><p[^>]*>([^<]+):</p><p[^>]*>)([^<]+)(</p></td>)"
        matches = re.findall(pattern, content)
        
        if len(matches) != 4:
            continue
            
        # matches structure: [(prefix, label, text, suffix), ...]
        texts = [m[2] for m in matches]
        labels = [m[1] for m in matches]
        
        # Call OpenAI to sort texts according to the labels
        system_prompt = "Você é um assistente encarregado de classificar 4 frases sobre professores para encaixar em 4 categorias.\nVocê deve retornar EXATAMENTE um array JSON de inteiros [i, j, k, l] mostrando o índice (0 a 3) das frases passadas correspondentes às 4 categorias dadas na respectiva ordem."
        user_prompt = f"Categorias (NA ORDEM):\n1. {labels[0]}\n2. {labels[1]}\n3. {labels[2]}\n4. {labels[3]}\n\nFrases (com seus índices):\n0: {texts[0]}\n1: {texts[1]}\n2: {texts[2]}\n3: {texts[3]}\n\nRetorne apenas o array JSON tipo [1, 0, 3, 2]."
        
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.0
        )
        
        import json
        mapping = json.loads(resp.choices[0].message.content.strip(" \n`"))
        
        sorted_texts = [texts[mapping[i]] for i in range(4)]
        
        # Replace the HTML content iteratively
        new_content = content
        for i, match in enumerate(matches):
            original_match_str = match[0] + match[2] + match[3]
            new_match_str = match[0] + sorted_texts[i] + match[3]
            new_content = new_content.replace(original_match_str, new_match_str)
            
        if new_content != content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
            count_bullets_fixed += 1
            
    except Exception as e:
        print(f"Error sorting Corpo Docente {filepath}: {e}")

print(f"Fixed Corpo Docente bullet ordering in {count_bullets_fixed} HTML files.")
