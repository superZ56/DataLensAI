"""Chargement des regles de reponse par type de question (dossier rules/).

Les regles indiquent a chaque agent LLM comment repondre selon le type de
question detecte (evolution, ranking, comparison, distribution...).
"""
import json
from pathlib import Path

RULES_DIR = Path(__file__).resolve().parent
_QUESTION_TYPES: dict | None = None


def question_types() -> dict:
    """Retourne le contenu de rules/question_types.json (avec cache)."""
    global _QUESTION_TYPES
    if _QUESTION_TYPES is None:
        path = RULES_DIR / "question_types.json"
        _QUESTION_TYPES = json.loads(path.read_text(encoding="utf-8"))
    return _QUESTION_TYPES


def rule_for(question_type: str) -> dict:
    """Retourne la regle du type de question, ou la regle 'general'."""
    types = question_types()
    return types.get(question_type) or types.get("general", {})
