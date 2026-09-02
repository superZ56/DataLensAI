"""Extraction depuis du JSON (API ou fichier)."""
import json


def extract_json(content: str, url: str = "") -> dict:
    data = json.loads(content)
    return _normalize(data)


def _normalize(data) -> dict:
    """Convertit une reponse JSON quelconque en {rows: [...], text: ""}."""
    rows: list[dict] = []
    if isinstance(data, list):
        rows = [d for d in data if isinstance(d, dict)]
    elif isinstance(data, dict):
        rows = _find_rows(data)
    return {"rows": rows, "text": ""}


def _find_rows(data: dict, depth: int = 0) -> list[dict]:
    """Cherche la liste d'objets la plus dense dans un JSON imbrique."""
    if depth > 4:
        return []
    candidates: list[list[dict]] = []
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list) and value and all(isinstance(v, dict) for v in value[:5]):
                candidates.append([v for v in value if isinstance(v, dict)])
            elif isinstance(value, (dict, list)):
                candidates.extend(_find_rows(value, depth + 1))
    best = max(candidates, key=len, default=[])
    return best[:200]
