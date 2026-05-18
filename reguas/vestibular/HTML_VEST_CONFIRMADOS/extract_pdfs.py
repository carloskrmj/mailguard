import pypdf
import sys

def extract_text(pdf_path, output_path):
    try:
        reader = pypdf.PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Extracted text from {pdf_path} to {output_path}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    extract_text("Edital-EPGE_2026.2 (1).pdf", "EPGE_text.txt")
    extract_text("Edital-UNIFICADO_2026.2 (1).pdf", "UNIFICADO_text.txt")
