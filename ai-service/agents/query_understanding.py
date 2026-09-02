"""Agent Query Understanding : transforme la question en structure exploitable."""
from agents.base import SYSTEM, agent_prompt
from config import settings
from core.llm import LLMError, llm
from core.logging import log
from domain.models import Understanding


def _to_str_list(value, default=None) -> list[str]:
    if not value:
        return default or []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


_THEMES = [
    ("finance", ["bitcoin", "crypto", "cryptomonnaie", "bourse", "action", "marche", "devise", "change", "or", "capitalisation"]),
    ("weather", ["meteo", "pluie", "temperature", "tempete", "prevision", "ensoleille", "neige", "vent", "celsius", "degres"]),
    ("health", ["sante", "sante", "maladie", "diabete", "obesite", "vaccin", "mortalite", "nutrition", "aliment", "medecin", "sperance de vie"]),
    ("population", ["population", "habitants", "peuple", "demographie", "natalite", "densite", "ville", "urbanisation", "migration"]),
    ("economy", ["pib", "gdp", "economie", "chomage", "inflation", "exportation", "import", "richesse", "pauvrete", "croissance", "salaire", "pouvoir d'achat", "endettement", "dette", "puissance"]),
    ("education", ["ecole", "scolarisation", "etudiant", "universite", "alphabetisation", "education"]),
    ("energy", ["energie", "petrole", "electricite", "renouvelable", "gaz", "charbon", "solaire", "nucleaire", "nucl"]),
    ("climate", ["climat", "co2", "carbone", "rechauffement", "emission", "niveau de la mer", "secheresse"]),
    ("technology", ["technologie", "framework", "langage", "programmation", "github", "logiciel", "app", "jeu video", "gaming", "intelligence artificielle", "startup"]),
    ("sports", ["football", "tennis", "olympique", "championnat", "but", "coupe du monde", "medaille", "club", "joueur", "buteur"]),
    ("science", ["science", "planete", "espace", "decouverte", "nasa", "physique", "recherche"]),
    ("tourism", ["tourisme", "touriste", "visite", "vacances", "voyage", "hotel"]),
]

_TYPE_HINTS = [
    ("evolution", ["evolution", "depuis", "de 19", "de 20", "entre", "historique", "augmente", "baisse", "tendance"]),
    ("comparison", ["comparaison", "comparer", "versus", "vs", "et ", "contre"]),
    ("distribution", ["repartition", "part", "proportion", "pourcentage", "%", "partage"]),
    ("correlation", ["correlation", "lien entre", "relation entre"]),
    ("single_value", ["aujourd", "demain", "actuel", "maintenant", "prix du", "temperature a"]),
    ("ranking", ["classement", "les plus", "les meilleurs", "top", "rang", "plus grand", "plus peupl", "plus riche", "plus puissant"]),
]


def _fallback_understanding(question: str) -> Understanding:
    """Comprehension DETERMINISTE par mots-cles (secours sans LLM)."""
    q = question.lower()
    theme = "generic"
    for t, kws in _THEMES:
        if any(k in q for k in kws):
            theme = t
            break
    qtype = "general"
    for t, kws in _TYPE_HINTS:
        if any(k in q for k in kws):
            qtype = t
            break
    years = [int(m) for m in __import__("re").findall(r"\b(19|20)\d{2}\b", q)]
    return Understanding(
        intent=question,
        question_type=qtype,
        theme=theme,
        years=years,
        search_keywords=[q],
        language="fr",
    )


async def understand(question: str) -> Understanding:
    prompt = agent_prompt("query_understanding.txt").replace("{question}", question)
    try:
        data = await llm.chat_json(
            SYSTEM, prompt,
            max_tokens=settings.llm.comprehension_max_tokens,
            temperature=0.0,
        )
        years = []
        for y in _to_str_list(data.get("years")):
            if y.isdigit():
                years.append(int(y))
        u = Understanding(
            intent=str(data.get("intent") or question),
            question_type=str(data.get("question_type") or "general").strip().lower(),
            indicators=_to_str_list(data.get("indicators")),
            theme=str(data.get("theme") or "generic").strip().lower(),
            countries=_to_str_list(data.get("countries")),
            years=years,
            categories=_to_str_list(data.get("categories")),
            filters=_to_str_list(data.get("filters")),
            units=_to_str_list(data.get("units")),
            search_keywords=_to_str_list(data.get("search_keywords")),
            language=str(data.get("language") or "fr"),
        )
        log.info(f"Comprehension: theme={u.theme} | indicateurs={u.indicators[:4]} | pays={u.countries}")
        return u
    except (LLMError, Exception) as e:
        log.warning(f"comprendre: {e}, repli par mots-cles")
        return _fallback_understanding(question)
