"""Recherche web via DuckDuckGo (synchrone, deleguee en thread)."""
import asyncio
import re
from urllib.parse import urlparse

from config import settings
from core.cache import cache_get, cache_set
from core.logging import log
from domain.models import Understanding

_STOP = {
    "les", "des", "de", "la", "le", "du", "et", "en", "un", "une", "que", "qui",
    "est", "sont", "pour", "dans", "par", "sur", "avec", "plus", "the", "and",
    "of", "to", "in", "is", "are", "for", "with", "on", "a", "an", "or", "as",
}

# Domaines officiels / institutionnels : confiance maximale.
_TRUSTED_DOMAINS = ("who.int", "worldbank", "oecd", "imf", "europa", "insee",
                    "un.org", "nasa.gov", "data.gov", "unece", "bls.gov")

# Sites specialises en statistiques grand public : sources web de reference
# pour les questions sans equivalent dans les catalogues d'API.
_STATS_DOMAINS = ("businessofapps.com", "appfigures.com", "sensortower.com",
                  "similarweb.com", "statista.com", "newzoo.com", "datareportal.com",
                  "gs.statcounter.com", "ourworldindata.org", "pewresearch.org",
                  "gartner.com", "idc.com", "canalys.com", "oberlo.com",
                  "explodingtopics.com", "weforum.org", "demandcurve.com")

# Reseaux sociaux et pages sans donnees extractibles : a deprioriser.
_JUNK_DOMAINS = ("pinterest.", "facebook.com", "instagram.com", "tiktok.com",
                 "twitter.com", "x.com", "youtube.com", "linkedin.com", "quora.com")


def _terms(text: str) -> set[str]:
    return {m for m in re.findall(r"[a-z0-9à-ÿ]{3,}", (text or "").lower()) if m not in _STOP}

_THEMED_QUERIES = {
    "economy": "official GDP inflation statistics",
    "population": "population by country official statistics",
    "health": "official health statistics who",
    "weather": "city temperature forecast statistics",
    "education": "education statistics enrolment by country",
    "energy": "energy production consumption statistics",
    "finance": "market cap exchange rate statistics",
    "tourism": "international tourism arrivals statistics",
    "sports": "league standings statistics",
    "climate": "climate temperature co2 emissions data",
    "science": "scientific data statistics",
}


def build_search_queries(u: Understanding, question: str) -> list[str]:
    """Construit plusieurs requetes web depuis la comprehension de la question."""
    queries = []
    en = " ".join(u.search_keywords[:4])
    if en:
        queries.append(en)
    # Requete thematique figee : simple filet de secours si la comprehension
    # n'a produit presque rien, pour ne pas polluer les bonnes requetes.
    themed = _THEMED_QUERIES.get(u.theme)
    if themed and len(queries) < 3:
        queries.append(themed)
    if u.countries:
        queries.append(f"statistics {' '.join(u.countries[:3])} data")
    queries.append(question)
    queries.append(f"{u.intent} data table statistics")
    return list(dict.fromkeys(q for q in queries if q and len(q) > 3))[:6]


def _search_sync(query: str, max_results: int) -> list[dict]:
    from ddgs import DDGS
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=max_results))
    return [
        {"title": r.get("title", ""), "body": r.get("body", ""), "url": r.get("href", "")}
        for r in results
        if r.get("href")
    ]


async def web_search(query: str, max_results: int = 8) -> list[dict]:
    """Recherche une requete sur DuckDuckGo, avec cache, timeout et repli."""
    key = f"search:{query}"
    cached = cache_get(key)
    if cached:
        return cached
    try:
        results = await asyncio.wait_for(
            asyncio.to_thread(_search_sync, query, max_results),
            timeout=settings.http_timeout,
        )
        cache_set(key, results, expire=60 * 60)
        return results
    except Exception as e:
        log.warning(f"web_search '{query[:60]}': {e}")
        return []


async def web_search_multi(queries: list[str], max_results_per_query: int = 6, max_total: int = 12) -> list[dict]:
    """Recherche plusieurs requetes en parallele, deduplique et trie par domaine."""
    tasks = [web_search(q, max_results_per_query) for q in queries if q]
    batches = await asyncio.gather(*tasks, return_exceptions=True)
    termes = set().union(*[_terms(q) for q in queries]) if queries else set()

    seen_urls, results = set(), []
    for batch in batches:
        if not isinstance(batch, list):
            continue
        for r in batch:
            url = r.get("url", "")
            if not url or url in seen_urls or "captcha" in url:
                continue
            seen_urls.add(url)
            results.append(r)
        if len(results) >= max_total:
            break

    # Trie : pertinence par rapport a la requete D'ABORD, puis domaine fiable
    def _poids(r: dict) -> tuple[int, int]:
        host = (urlparse(r.get("url", "")).netloc or "").lower()
        overlap = len(_terms((r.get("title") or "") + " " + (r.get("body") or "")[:200]) & termes)
        # -overlap pour trier les plus pertinents en premier ; 0 = aucun lien
        score = -min(overlap, 20)
        # Reseaux sociaux / pages sans donnees extractibles : a eviter.
        if any(d in host for d in _JUNK_DOMAINS):
            bonus = 10
        elif any(d in host for d in _TRUSTED_DOMAINS) or host.endswith(".gov"):
            bonus = 0
        # Sites specialises en statistiques grand public : quasi aussi fiables.
        elif any(d in host for d in _STATS_DOMAINS) or host.endswith(".edu"):
            bonus = 1
        elif host.endswith(".org"):
            bonus = 2
        else:
            bonus = 3
        return score, bonus

    results.sort(key=_poids)
    return results[:max_total]
