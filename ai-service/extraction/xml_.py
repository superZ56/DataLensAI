"""Extraction depuis du XML (dont RSS/Atom)."""
import xml.etree.ElementTree as ET


def extract_xml(content: str, url: str = "") -> dict:
    try:
        root = ET.fromstring(content)
    except ET.ParseError:
        return {"rows": [], "text": ""}
    rows = []
    for item in root.iter():
        if item.tag.endswith("item") or item.tag.endswith("entry"):
            rows.append({child.tag.rsplit("}", 1)[-1]: (child.text or "") for child in item})
    return {"rows": rows[:200], "text": ""}
