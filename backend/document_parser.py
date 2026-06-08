import os
from PyPDF2 import PdfReader
from docx import Document as DocxDocument


def parse_pdf(path: str) -> str:
    text = []
    reader = PdfReader(path)
    for page in reader.pages:
        page_text = page.extract_text() or ""
        text.append(page_text)
    return "\n".join(text).strip()


def parse_docx(path: str) -> str:
    doc = DocxDocument(path)
    return "\n".join(p.text for p in doc.paragraphs).strip()


def parse_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read().strip()


def extract_text(path: str) -> str:
    extension = os.path.splitext(path)[1].lower()
    if extension == ".pdf":
        return parse_pdf(path)
    if extension == ".docx":
        return parse_docx(path)
    if extension == ".txt":
        return parse_txt(path)
    return ""
