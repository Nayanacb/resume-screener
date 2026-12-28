"""Safe text extraction from PDF and DOCX files."""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass


class ResumeParseError(Exception):
    """Raised with a user-facing message when a file cannot be processed."""


@dataclass
class ExtractedText:
    text: str
    page_count: int
    file_type: str


def detect_file_type(content: bytes, filename: str) -> str:
    """Validate by magic bytes (not just the extension). Returns 'pdf' or 'docx'."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in {"pdf", "docx"}:
        raise ResumeParseError("Unsupported file type. Please upload a PDF or DOCX file.")
    if not content:
        raise ResumeParseError("The uploaded file is empty.")
    if ext == "pdf":
        if not content.lstrip()[:5].startswith(b"%PDF"):
            raise ResumeParseError("This file has a .pdf extension but is not a valid PDF.")
        return "pdf"
    if not content.startswith(b"PK"):
        raise ResumeParseError("This file has a .docx extension but is not a valid Word document.")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            if "word/document.xml" not in z.namelist():
                raise ResumeParseError("This file is not a valid DOCX document.")
            if sum(i.file_size for i in z.infolist()) > 100 * 1024 * 1024:
                raise ResumeParseError("This DOCX file is too large when decompressed.")
    except zipfile.BadZipFile:
        raise ResumeParseError("This DOCX file is corrupted.")
    return "docx"


def _pdf_text(content: bytes) -> tuple[str, int]:
    try:
        import pymupdf as fitz  # PyMuPDF
        with fitz.open(stream=content, filetype="pdf") as doc:
            if doc.needs_pass:
                raise ResumeParseError("This PDF is password-protected. Please upload an unlocked copy.")
            pages = [p.get_text("text", sort=True) for p in doc]
            return "\n".join(pages), len(pages)
    except ResumeParseError:
        raise
    except Exception:
        pass
    try:  # fallback parser
        import pdfplumber
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            pages = [(p.extract_text() or "") for p in pdf.pages]
            return "\n".join(pages), len(pages)
    except Exception:
        raise ResumeParseError("The PDF could not be read. It may be corrupted.")


def _docx_text(content: bytes) -> tuple[str, int]:
    import docx
    try:
        d = docx.Document(io.BytesIO(content))
    except Exception:
        raise ResumeParseError("The DOCX file could not be read. It may be corrupted.")
    lines = [p.text for p in d.paragraphs]
    for table in d.tables:  # many resume templates use tables for layout
        for row in table.rows:
            seen = set()
            for cell in row.cells:
                if id(cell._tc) in seen:
                    continue
                seen.add(id(cell._tc))
                lines.extend(cell.text.split("\n"))
    for section in d.sections:
        try:
            lines = [p.text for p in section.header.paragraphs] + lines
        except Exception:
            pass
    return "\n".join(lines), 1


def extract_text(content: bytes, filename: str) -> ExtractedText:
    ftype = detect_file_type(content, filename)
    text, pages = _pdf_text(content) if ftype == "pdf" else _docx_text(content)
    stripped = "".join(text.split())
    if len(stripped) < 40:
        if ftype == "pdf" and pages > 0:
            raise ResumeParseError(
                "No selectable text was found in this PDF. It looks like a scanned or image-only document. "
                "OCR is not supported — please upload a text-based PDF or a DOCX version of your resume.")
        raise ResumeParseError("The document contains no readable text.")
    return ExtractedText(text=text, page_count=pages, file_type=ftype)
