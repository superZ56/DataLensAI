"""Extraction depuis des fichiers Excel (xlsx/xls) via openpyxl."""
from io import BytesIO

from core.logging import log


def extract_xlsx(content: bytes, url: str = "") -> dict:
    try:
        import openpyxl
    except ImportError:
        log.warning("openpyxl absent : extraction Excel desactivee")
        return {"rows": [], "text": ""}

    try:
        wb = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)
        sheet = wb.active
        rows: list[dict] = []
        headers = None
        for i, row in enumerate(sheet.iter_rows(values_only=True)):
            cells = ["" if v is None else str(v) for v in row]
            if not any(cells):
                continue
            if i == 0:
                headers = [c or f"col{j+1}" for j, c in enumerate(cells)]
                continue
            if headers is None:
                continue
            cells += [""] * (len(headers) - len(cells))
            rows.append(dict(zip(headers, cells[: len(headers)])))
        wb.close()
        return {"rows": rows[:200], "text": ""}
    except Exception as e:
        log.warning(f"xlsx extraction: {e}")
        return {"rows": [], "text": ""}
