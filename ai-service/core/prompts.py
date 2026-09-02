"""Charge les prompts des agents depuis le dossier prompts/."""
from pathlib import Path

from config import PROMPTS_DIR
from core.logging import log

_cache: dict[str, str] = {}


def load_prompt(name: str) -> str:
    """Charge un prompt par nom de fichier (avec cache en memoire)."""
    if name in _cache:
        return _cache[name]
    path = Path(PROMPTS_DIR) / name
    if not path.exists():
        log.error(f"Prompt introuvable: {path}")
        return ""
    content = path.read_text(encoding="utf-8").strip()
    _cache[name] = content
    return content
