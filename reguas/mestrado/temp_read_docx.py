import sys
import docx

doc_path = r"C:\Users\PTK\Documents\FGV\PROJETOS\HTML\N2_MOMENTO2\EMAIL\relatorio_revisao_2026-03-30_14-12.docx"
doc = docx.Document(doc_path)

with open("output_docx.txt", "w", encoding="utf-8") as f:
    f.write("PARAGRAPHS:\n")
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip():
            f.write(p.text + "\n")

    f.write("\nTABLES:\n")
    for i, table in enumerate(doc.tables):
        f.write(f"--- Table {i} ---\n")
        for j, row in enumerate(table.rows):
            cells = [cell.text.replace("\n", " | ").strip() for cell in row.cells]
            f.write(f"Row {j}: {cells}\n")
