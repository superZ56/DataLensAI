"""Client HTTP vers les APIs (JSON) : reutilise le telechargeur avec retries."""
import json
from typing import Any

from core.logging import log
from web.downloader import download


async def fetch_json(url: str) -> Any:
    """Telecharge une URL et retourne son contenu JSON, ou None."""
    try:
        doc = await download(url)
    except Exception as e:
        log.warning(f"fetch_json {url[:80]}: {e}")
        return None
    kind = doc.get("kind")
    text = doc.get("text") or ""
    if kind == "json":
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            log.warning(f"JSON invalide: {url[:80]}")
            return None
    # Certaines API repondent avec un content-type inattendu mais du JSON
    if text.strip().startswith(("{", "[")):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None
    log.warning(f"Reponse non JSON ({kind}): {url[:80]}")
    return None
