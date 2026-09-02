"""Usine d'extraction : choisit le parseur selon le type de document detecte."""
from domain.models import ExtractedDocument
from extraction import csv_, html, json_, pdf, xlsx, xml_
from core.logging import log


def extract_document(doc: dict) -> ExtractedDocument:
    """Parse un document telecharge selon son type, retourne un ExtractedDocument."""
    kind = doc.get("kind", "html")
    url = doc.get("url", "")
    content = doc.get("content", b"")
    text = doc.get("text", "")

    try:
        if kind == "json":
            result = json_.extract_json(text, url)
        elif kind == "csv":
            result = csv_.extract_csv(text, url)
        elif kind == "xml":
            result = xml_.extract_xml(text, url)
        elif kind == "pdf":
            result = pdf.extract_pdf(content, url)
        elif kind in ("xlsx", "xls"):
            result = xlsx.extract_xlsx(content, url)
        else:
            result = html.extract_html(text, url)
    except Exception as e:
        log.warning(f"extraction {kind} {url[:80]}: {e}")
        result = {"text": "", "tables": [], "rows": []}

    return ExtractedDocument(
        url=url,
        title=result.get("title", ""),
        content_type=kind,
        kind=kind,
        text=result.get("text", ""),
        tables=result.get("tables", []),
        lists=result.get("lists", []),
        rows=result.get("rows", []),
        raw=result.get("jsonld", []),
    )
