import os

from docx import Document as DocxDocument
from pypdf import PdfReader

TEXT_EXTENSIONS = {'.txt', '.md', '.csv', '.log', '.json', '.xml'}
ALLOWED_UPLOAD_EXTENSIONS = {
    '.pdf',
    '.docx',
    '.txt',
    '.md',
    '.csv',
    '.png',
    '.jpg',
    '.jpeg',
}


def extract_text_from_document(file_field) -> str:
    """Extract readable text content from PDF, DOCX, or plain text uploads."""
    if not file_field:
        return ''

    _, ext = os.path.splitext(file_field.name)
    ext = ext.lower()

    try:
        file_field.open('rb')
        if ext == '.pdf':
            reader = PdfReader(file_field)
            pages = []
            for idx, page in enumerate(reader.pages[:30], start=1):
                txt = (page.extract_text() or '').strip()
                if txt:
                    pages.append(f'--- Page {idx} ---\n{txt}')
            return '\n\n'.join(pages).strip()

        if ext == '.docx':
            doc = DocxDocument(file_field)
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            return '\n'.join(paragraphs).strip()

        if ext in TEXT_EXTENSIONS:
            raw = file_field.read()
            if isinstance(raw, bytes):
                return raw.decode('utf-8', errors='replace').strip()
            return str(raw).strip()
    except Exception:
        return ''
    finally:
        try:
            file_field.close()
        except Exception:
            pass

    return ''
