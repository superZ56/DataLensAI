"""Correspondance entre la question comprise et le catalogue de sources."""
import re
from difflib import SequenceMatcher

from domain.models import SourceCatalog, Understanding

_THEMES_ALIAS = {
    "economie": "economy", "economique": "economy", "économie": "economy",
    "demographie": "population", "démographie": "population", "demographic": "population",
    "sante": "health", "santé": "health", "medical": "health",
    "tech": "technology", "informatique": "technology", "software": "technology",
    "meteo": "weather", "météo": "weather", "climatologie": "climate",
    "climat": "climate", "climate": "climate",
    "ecole": "education", "école": "education", "school": "education",
    "energie": "energy", "énergie": "energy", "power": "energy",
    "finance": "finance", "bourse": "finance", "argent": "finance",
    "tourisme": "tourism", "voyage": "tourism",
    "sport": "sports", "foot": "sports",
    "science": "science", "espace": "science", "nasa": "science",
}


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def select_theme(understanding: Understanding, catalogs: dict[str, SourceCatalog]) -> str:
    """Choisit le theme du catalogue le plus pertinent pour la question.

    Ordre : theme explicite du LLM -> alias francais -> score de similarite
    sur les indicateurs et mots-cles de recherche.
    """
    requested = (understanding.theme or "").strip().lower()
    requested = _THEMES_ALIAS.get(requested, requested)
    if requested and requested in catalogs:
        return requested

    texte = " ".join(understanding.indicators + understanding.search_keywords).lower()
    best_theme, best_score = "generic", 0.0
    for theme, cat in catalogs.items():
        if theme == "generic":
            continue
        score = 0.0
        for kw in cat.keywords:
            if kw and kw.lower() in texte:
                score += 1.0
        score += max((_similar(theme, t) for t in texte.split()), default=0.0)
        if score > best_score:
            best_theme, best_score = theme, score
    return best_theme if best_score > 0 else "generic"


def match_indicator(question_text: str, indicator: str) -> bool:
    """Vrai si l'indicateur (ou un alias proche) apparait dans le texte."""
    q = question_text.lower()
    ind = indicator.lower().strip()
    if not ind:
        return False
    if re.search(rf"\b{re.escape(ind)}\b", q):
        return True
    # Correspondance floue pour les fautes de frappe courtes
    if len(ind) >= 5 and any(_similar(ind, w) >= 0.8 for w in re.findall(r"[a-zà-ÿ]+", q)):
        return True
    return False
