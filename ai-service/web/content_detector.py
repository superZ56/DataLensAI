"""Detection automatique du type de contenu d'un document telecharge."""
import io
import mimetypes
from urllib.parse import urlparse

_EXT_KINDS = {
    ".html": "html", ".htm": "html", ".php": "html", ".asp": "html", ".aspx": "html",
    ".json": "json", ".csv": "csv", ".xml": "xml", ".pdf": "pdf",
    ".xlsx": "xlsx", ".xls": "xls", ".txt": "txt", ".md": "markdown",
    ".rss": "xml", ".atom": "xml", ".tsv": "csv",
}

_MIME_KINDS = {
    "text/html": "html", "application/xhtml+xml": "html",
    "application/json": "json", "text/json": "json",
    "text/csv": "csv", "application/csv": "csv",
    "application/xml": "xml", "text/xml": "xml",
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.ms-excel": "xls",
    "text/plain": "txt", "text/markdown": "markdown",
}


def detect_kind(url: str, content_type: str = "", content: bytes | None = None) -> str:
    """Detecte le type de document: html, json, csv, xml, pdf, xlsx, txt...

    Ordre de confiance : contenu (sniffing) > header HTTP > extension de l'URL.
    """
    kind = _from_content(content) or _from_mime(content_type) or _from_url(url) or "html"
    return kind


def _from_url(url: str) -> str | None:
    path = urlparse(url).path.lower()
    for ext, kind in _EXT_KINDS.items():
        if path.endswith(ext):
            return kind
    guessed, _ = mimetypes.guess_type(path)
    if guessed:
        return _from_mime(guessed)
    return None


def _from_mime(content_type: str) -> str | None:
    if not content_type:
        return None
    ctype = content_type.split(";")[0].strip().lower()
    return _MIME_KINDS.get(ctype)


def _from_content(content: bytes | None) -> str | None:
    """Sniffing rapide sur les premiers octets."""
    if not content:
        return None
    head = content[:512].lstrip()
    if head.startswith(b"%PDF"):
        return "pdf"
    if head[:2] == b"PK" and b"[Content_Types].xml" in content[:4096]:
        return "xlsx"
    if head[:1] in (b"{", b"["):
        return "json"
    lower = head[:200].lower()
    if lower.startswith(b"<?xml"):
        return "html" if b"<html" in lower else "xml"
    if lower.startswith(b"<!doctype") or b"<html" in lower or b"<head" in lower or b"<body" in lower:
        return "html"
    return None
