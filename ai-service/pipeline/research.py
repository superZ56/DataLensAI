"""Recherche web par annee : valeur RELLE trouvee dans une page, jamais inventee.

Quand aucune API ne repond, on cherche pour chaque annee une page (ex: "Facebook
utilisateurs 2010"), on la telecharge et on extrait la valeur exacte presente dans
le texte (ex: "plus de 500 millions d'utilisateurs actifs" -> 500 millions).
L'agent d'extraction convertit les unites ('M'/'millions' = 1e6).
"""
import asyncio
import re
from datetime import date

from agents import extractor
from core.logging import log
from web.downloader import download
from web.search import web_search_multi

_MAX_YEARS = 8
_CONCURRENCY = 2


def detect_years(u: dict, question: str, max_years: int = _MAX_YEARS) -> list[int]:
    """Annee cibles : comprehension LLM, sinon regex sur la question, sinon 10 dernieres annees."""
    years = sorted({int(y) for y in (u.get("years") or []) if 1950 <= int(y) <= date.today().year + 1})
    if not years:
        found = sorted({int(m) for m in re.findall(r"\b(?:19|20)\d{2}\b", question)})
        years = [y for y in found if 1950 <= y <= date.today().year + 1]
    if not years:
        now = date.today().year
        years = list(range(now - 9, now + 1))
    if len(years) == 1:
        return years
    if max(years) - min(years) > 1:
        years = list(range(min(years), max(years) + 1))
    if len(years) > max_years:
        step = (len(years) - 1) / (max_years - 1)
        years = [years[round(i * step)] for i in range(max_years)]
    return years


def _keywords(u: dict, question: str) -> str:
    terms = " ".join(
        (u.get("categories") or []) + (u.get("indicators") or []) + (u.get("search_keywords") or [])
    ).strip()
    if not terms:
        terms = (u.get("intent") or question or "").strip()
    return re.sub(r"\s+", " ", terms)[:70]


def build_year_queries(u: dict, question: str, years: list[int]) -> list[tuple[int, str]]:
    """Une requete par annee : 'sujet annee' (ex: 'facebook utilisateurs 2010')."""
    terms = _keywords(u, question)
    if not terms:
        return []
    fr = (u.get("language") or "fr") == "fr"
    suffix = " stats chiffres" if fr else " statistics"
    return [(y, f"{terms} {y}{suffix}") for y in years]


async def research_years(year_queries: list[tuple[int, str]]) -> dict[int, list[dict]]:
    """Lance une recherche DuckDuckGo par annee, en parallele, avec cache."""
    if not year_queries:
        return {}
    tasks = [web_search_multi([q], max_results_per_query=5, max_total=5) for _, q in year_queries]
    batches = await asyncio.gather(*tasks, return_exceptions=True)
    out: dict[int, list[dict]] = {}
    for (year, _), batch in zip(year_queries, batches):
        if isinstance(batch, list) and batch:
            out[year] = batch
    return out


async def extract_years_points(
    u: dict, question: str, metric: str, year_results: dict[int, list[dict]]
) -> list[dict]:
    """Pour chaque annee : telecharge la page la plus fiable et extrait la valeur exacte."""
    semaphore = asyncio.Semaphore(_CONCURRENCY)

    async def _one(year: int, results: list[dict]) -> dict | None:
        async with semaphore:
            urls = [r.get("url") for r in results if r.get("url")][:2]
            texts, page_url = [], ""
            for url in urls:
                try:
                    doc = await download(url)
                except Exception as e:
                    log.warning(f"research {year} {url[:50]}: {e}")
                    continue
                text = (doc.get("text") or "")[:4000]
                if len(text) > 200:
                    texts.append(text)
                    if not page_url:
                        page_url = doc.get("url") or url
            if not texts:
                # Repli : extraire directement depuis les extraits (snippets) de recherche
                snippets = [r.get("body", "")[:500] for r in results if r.get("body")]
                if not snippets:
                    return None
                texts = snippets
                page_url = next((r.get("url", "") for r in results if r.get("url")), "")
            if not texts:
                return None
            data = await extractor.extract_from_text(
                f"{question} (valeur pour l'annee {year})",
                metric or "Valeur",
                f"ANNEE CIBLE : {year}\n\n" + "\n\n---\n".join(texts),
            )
            return _pick_value(data, year, page_url)

    results = await asyncio.gather(*[_one(y, r) for y, r in year_results.items()], return_exceptions=True)
    points = []
    for res in results:
        if not isinstance(res, dict):
            continue
        value, source_url = res["value"], res["source_url"]
        if source_url:
            points.append({
                "category": str(res["year"]),
                "value": value,
                "unit": "utilisateurs" if metric.lower() in ("", "valeur") else metric,
                "estimated": False,
                "source": {"name": source_url, "url": source_url, "type": "website",
                           "confidence": 0.5, "estimated": False},
            })
    return points


def _pick_value(data: list[dict], year: int, default_url: str) -> dict | None:
    """Retourne (value, source_url) la plus plausible : valeur reelle, pas un rang ni un %.

    L'agent convertit deja 'M'/'millions' en millions, 'B'/'milliards' en milliards.
    On ignore les valeurs < 1000 (rang, pourcentage, annee) et on garde la plus grande.
    """
    best: dict | None = None
    for item in data or []:
        try:
            value = float(item.get("value"))
        except (TypeError, ValueError):
            continue
        if value < 1000:
            continue
        url = item.get("source_url") or default_url
        if best is None or value > best["value"]:
            best = {"year": year, "value": value, "source_url": url}
    return best
