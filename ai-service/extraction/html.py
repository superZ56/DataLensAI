"""Extraction depuis du HTML : texte, tableaux, listes, JSON-LD."""
import json
import re

from bs4 import BeautifulSoup

from core.logging import log


def _clean(text: str) -> str:
    text = re.sub(r"\[[^\]]*\]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_html(content: str, url: str = "") -> dict:
    """Parse une page HTML et retourne texte, tableaux, listes et JSON-LD."""
    soup = BeautifulSoup(content, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        if tag.name != "script" or tag.get("type") != "application/ld+json":
            tag.decompose()

    title = _clean(soup.title.get_text()) if soup.title else ""

    # Texte principal : lignes significatives
    raw_text = soup.get_text(separator="\n", strip=True)
    text = "\n".join(l for l in raw_text.split("\n") if len(l) > 30)[:20000]

    # Tableaux
    tables = []
    for table in soup.find_all("table"):
        parsed = _parse_table(table)
        if parsed:
            tables.append(parsed)
    tables.sort(key=lambda t: sum(1 for row in t["data"] for v in row.values() if re.search(r"\d", v)), reverse=True)

    # Listes
    lists = []
    for ul in soup.find_all(["ul", "ol"])[:10]:
        items = [_clean(li.get_text()) for li in ul.find_all("li") if _clean(li.get_text())]
        if len(items) >= 2:
            lists.append(items[:20])

    # JSON-LD
    jsonld = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            jsonld.append(data)
        except (json.JSONDecodeError, TypeError):
            continue

    return {"title": title, "text": text, "tables": tables, "lists": lists, "jsonld": jsonld}


def _parse_table(table) -> dict | None:
    rows = table.find_all("tr")
    if not rows:
        return None
    header_row = rows[0]
    for r in rows[:3]:
        if r.find("th"):
            header_row = r
            break
    headers = [_clean(c.get_text()) or f"col{i+1}" for i, c in enumerate(header_row.find_all(["th", "td"]))]
    if len(headers) < 2:
        return None
    data = []
    for row in rows[1:]:
        cells = [_clean(c.get_text()) for c in row.find_all(["td", "th"])]
        if not any(cells):
            continue
        if len(cells) < len(headers):
            cells += [""] * (len(headers) - len(cells))
        else:
            cells = cells[: len(headers)]
        data.append(dict(zip(headers, cells)))
    if len(data) >= 2:
        return {"entetes": headers, "data": data[:30]}
    return None
