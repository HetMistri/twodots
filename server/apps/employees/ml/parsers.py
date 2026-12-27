"""CV parsers: PDF and DOCX -> structured fields (in-memory only)."""

import logging
import os
import re

logger = logging.getLogger("twodots.ml.parsers")


def _extract_text_pdf(file_path):
    import pdfplumber

    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_text_docx(file_path):
    from docx import Document

    doc = Document(file_path)
    parts = []
    for para in doc.paragraphs:
        if para.text:
            parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text:
                    parts.append(cell.text)
    return "\n".join(parts)


def _parse_common(text):
    """Extract structured fields from raw text. Text is never logged."""
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"(\+?\d[\d\s\-()]{7,}\d)", text)
    # crude skill extraction: words after 'skills' line
    skills = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    in_skills = False
    for ln in lines:
        low = ln.lower()
        if "skill" in low:
            in_skills = True
            # extract comma-separated tokens on same line
            after = ln.split(":", 1)[-1] if ":" in ln else ""
            if after:
                for tok in after.split(","):
                    tok = tok.strip()
                    if tok:
                        skills.append(tok)
            continue
        if in_skills:
            if len(ln) < 80 and "," in ln:
                for tok in ln.split(","):
                    tok = tok.strip()
                    if tok:
                        skills.append(tok)
            else:
                in_skills = False
    # name: first non-empty line heuristic
    name = ""
    for ln in lines[:5]:
        if len(ln.split()) in (2, 3) and "@" not in ln and not ln.isdigit():
            name = ln
            break
    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "skills": skills,
        "experience": [],
        "education": [],
        "_text": text,  # kept in memory only; callers must not log
    }


def parse_pdf(file_path):
    text = _extract_text_pdf(file_path)
    return _parse_common(text)


def parse_docx(file_path):
    text = _extract_text_docx(file_path)
    return _parse_common(text)


def parse_cv(file_path):
    """Dispatch by extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return parse_pdf(file_path)
    if ext == ".docx":
        return parse_docx(file_path)
    raise ValueError(f"Unsupported file type: {ext}")
