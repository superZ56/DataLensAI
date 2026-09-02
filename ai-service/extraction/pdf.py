"""Extraction depuis du PDF (texte + tableaux) via pdfplumber."""
from io import BytesIO

from core.logging import log


def extract_pdf(content: bytes, url: str = "") -> dict:
    try:
        import pdfplumber
    except ImportError:
        log.warning("pdfplumber absent : extraction PDF desactivee")
        return {"text": "", "tables": [], "rows": []}

    try:
        with pdfplumber.open(BytesIO(content)) as pdf:
            pages_text, tables = [], []
            for page in pdf.pages[:10]:
                text = page.extract_text() or ""
                if text:
                    pages_text.append(text)
                for table in (page.extract_tables() or []):
                    parsed = _tables_to_dict(table)
                    if parsed:
                        tables.append(parsed)
            text = "\n".join(pages_text)[:20000]
        return {"text": text, "tables": tables, "rows": []}
    except Exception as e:
        log.warning(f"pdf extraction: {e}")
        return {"text": "", "tables": [], "rows": []}


def _tables_to_dict(table: list[list[str | None]]) -> dict | None:
    if not table or len(table) < 2:
        return None
    headers = [(c or "").strip() or f"col{i+1}" for i, c in enumerate(table[0])]
    data = []
    for row in table[1:]:
        cells = [(c or "").strip() for c in row]
        cells += [""] * (len(headers) - len(cells))
        data.append(dict(zip(headers, cells[: len(headers)])))
    if len(data) >= 2:
        return {"entetes": headers, "data": data[:30]}
    return None
