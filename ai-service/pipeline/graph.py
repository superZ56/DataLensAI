"""Graphe LangGraph : orchestration du pipeline DataLensAI.

Flux :
  comprendre -> sources -> api
  api : si >= 2 points reels (et cohérents avec la temporalite) -> chart (rapide)
        sinon -> recherche_web -> extraction_web
  extraction_web : si >= 2 points -> chart, sinon recherche_annee (temporal)
                   ou estimation (reponse honnete)
  recherche_annee : si points -> chart, sinon estimation
  estimation -> chart -> metadata -> assemblage -> validation_finale

Les donnees sont toujours assemblees par le code ; le LLM ne recommande que le
graphique et les metadonnees. L estimation n est qu un dernier recours honnete.
"""
import asyncio
import re
from typing import Any

from langgraph.graph import StateGraph

from agents import chart_recommendation, estimator, extractor, json_builder, query_understanding, validator
from config import settings
from core.logging import log
from domain.models import Understanding
from extraction.factory import extract_document
from pipeline import research
from pipeline.assemble import assemble_final
from pipeline.points import best_table_points, clean_points, merge_points, rows_to_points, tables_to_points
from pipeline.state import DatalensState
from sources.loader import load_all_catalogs, load_catalog
from sources.matcher import select_theme
from sources.selector import select_candidates
from sources import builders as url_builders
from sources import extractors as source_extractors
from web.api_client import fetch_json
from web.downloader import download
from web.search import build_search_queries, web_search_multi

_HINTS = {
    "economy": "Economie", "population": "Population", "health": "Sante", "technology": "Technologie",
    "weather": "Meteo", "education": "Education", "energy": "Energie", "finance": "Finance",
    "tourism": "Tourisme", "sports": "Sport", "climate": "Climat", "science": "Science",
}


def _metric(u: dict, plan: dict) -> str:
    units = u.get("units") or []
    if units:
        return units[0]
    return plan.get("metric") or plan.get("metric_display") or "Valeur"


def _source_ref(url: str, kind: str) -> dict:
    confidence = 0.8 if kind == "api" else 0.6
    return {"name": url, "url": url, "type": kind, "confidence": confidence, "estimated": False}


def _attach_sources(points: list[dict], url: str, kind: str) -> list[dict]:
    ref = _source_ref(url, kind)
    return [{**p, "source": ref} for p in points]


def _has_year_intent(u: dict, question: str) -> bool:
    """La question porte-t-elle sur une periode temporelle (evolution) ?

    Un annee unique ("en 2022") est un FILTRE (classement pour cette annee),
    pas une evolution. Une evolution est signalee par le type "evolution",
    plusieurs annees ("de 1960 a 2023"), ou des formulations comme
    "depuis 2010", "entre 2000 et 2010", "a partir de 1990".
    """
    if (u.get("question_type") or "").lower() == "evolution":
        return True
    if len(u.get("years") or []) >= 2:
        return True
    return bool(re.search(
        r"\b(depuis|a partir de|entre|evolution|historique)\b|"
        r"\bde\s+(?:19|20)\d{2}\s+(?:a|jusqu.a?)\s+(?:19|20)?\d{2}",
        question, re.IGNORECASE))


def _data_is_temporal(points: list[dict]) -> bool:
    """Vrai si les categories ressemblent a des annees ou des dates (serie temporelle)."""
    return any(re.search(r"^(19|20)\d{2}(-\d{2}(-\d{2})?)?$", str(p.get("category", ""))) for p in points[:10])


def _coerce_value(value) -> float | None:
    """Convertit une valeur (int, float, str '1,5 milliard') en float."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        s = value.strip().lower().replace(" ", "").replace("\u202f", "").replace("\xa0", "")
        mult = 1.0
        for suffix, factor in (("milliards", 1e9), ("billion", 1e9), ("md", 1e9),
                               ("millions", 1e6), ("million", 1e6), ("m", 1e6)):
            if s.endswith(suffix):
                s = s[: -len(suffix)]
                mult = factor
                break
        s = s.replace(",", ".")
        m = re.search(r"-?\d+(\.\d+)?", s)
        if not m:
            return None
        try:
            return float(m.group(0)) * mult
        except ValueError:
            return None
    return None


_STOPWORDS = {
    "les", "des", "de", "la", "le", "du", "et", "en", "un", "une", "que", "qui",
    "est", "sont", "pour", "dans", "par", "sur", "avec", "plus", "quelle", "quel",
    "quels", "quelles", "monde", "mondial", "top", "liste", "classement", "combien",
    "the", "and", "of", "to", "in", "is", "are", "for", "with", "on", "what", "world",
}


def _question_terms(u: dict, question: str) -> set[str]:
    """Termes significatifs de la question + comprehension, pour mesurer la pertinence."""
    texte = " ".join(
        [question, u.get("intent") or "", " ".join(u.get("indicators") or []),
         " ".join(u.get("search_keywords") or []), " ".join(u.get("categories") or [])]
    ).lower()
    mots = re.findall(r"[a-zà-ÿ]{3,}", texte)
    return {m for m in mots if m not in _STOPWORDS}


def _points_pertinents(points: list[dict], terms: set[str], has_year_intent: bool) -> list[dict]:
    """Garde les points dont la categorie a un lien avec la question (ou une annee/date)."""
    out = []
    for p in points:
        cat = str(p.get("category", "")).lower()
        temporal = bool(re.search(r"^(19|20)\d{2}(-\d{2}(-\d{2})?)?$", cat)) or bool(
            re.search(r"^\d{2}:\d{2}$", cat))
        if not terms or temporal or any(t in cat for t in terms):
            out.append(p)
    return out


def _extract_web_points(ed, has_year_intent: bool = True, terms: set[str] | None = None,
                        strict: bool = False) -> list[dict]:
    """Convertit un document extrait en points, en privilegiant le tableau pertinent.

    strict=True (page d'accueil du catalogue) : ne garder que les points dont la
    categorie a un lien avec la question, pour eviter les tableaux hors sujet
    (ex: rendements de cereales sur une page sur la puissance des pays).
    """
    terms = terms or set()
    points = best_table_points(ed.tables, terms, has_year_intent)
    if not points and ed.rows:
        points = rows_to_points(ed.rows)
        points = clean_points(points, has_year_intent)
    if strict:
        points = _points_pertinents(points, terms, has_year_intent)
    return points


async def _n1(state: DatalensState) -> dict[str, Any]:
    u = await query_understanding.understand(state["question"])
    return {"understanding": u.model_dump(), "theme": u.theme}


async def _n3(state: DatalensState) -> dict[str, Any]:
    u = Understanding(**state["understanding"])
    catalogs = load_all_catalogs()
    theme = select_theme(u, catalogs)
    cat = load_catalog(theme) or catalogs.get("generic")
    candidates = select_candidates(cat, u) if cat else []
    return {"theme": theme, "candidates": [c.to_dict() for c in candidates]}


async def _n4(state: DatalensState) -> dict[str, Any]:
    """Appel des APIs du catalogue en PARALLELE : une seule source coherente.

    Le code construit l'URL (jamais le LLM). On retient la premiere API par
    ordre de pertinence du catalogue qui renvoie au moins 2 points, pour eviter
    de melanger des metriques incoherentes (PIB + population, etc.).
    """
    u = Understanding(**state["understanding"])
    apis = [c for c in (state.get("candidates") or []) if c.get("kind") == "api"][:4]
    u_dict = state["understanding"]

    async def _try_api(cand: dict) -> dict | None:
        url = url_builders.build_url(cand.get("url", ""), u)
        if not url:
            return None
        data = await fetch_json(url)
        if data is None:
            return None
        found = source_extractors.extract_points(cand.get("url", ""), data, u)
        if not found:
            return None
        return {"name": cand.get("name", url), "url": url, "found": found}

    results = await asyncio.gather(*[_try_api(c) for c in apis], return_exceptions=True)
    temporal_intent = _has_year_intent(u_dict, state["question"])

    def _pick(res) -> tuple[list[dict], dict] | None:
        if not isinstance(res, dict) or not res.get("found"):
            return None
        points = merge_points(_attach_sources(res["found"], res["url"], "api"), settings.max_data_points)
        if len(points) < 2:
            return None
        return points, res

    # 1er passage : sources coherentes avec la temporalite de la question
    if temporal_intent:
        for res in results:
            picked = _pick(res)
            if picked and _data_is_temporal(picked[0]):
                return _n4_ok(picked[0], picked[1])
    # 2eme passage : toute source avec >= 2 points
    for res in results:
        picked = _pick(res)
        if picked:
            return _n4_ok(picked[0], picked[1])
    return {"data_points": [], "used_sources": [],
            "estimation_mode": True, "estimation_warning": "Estimation"}


def _n4_ok(points: list[dict], res: dict) -> dict[str, Any]:
    used = [{"name": res["name"], "url": res["url"], "type": "api",
             "official": True, "confidence": 0.8}]
    return {"data_points": points, "used_sources": used,
            "estimation_mode": False, "estimation_warning": ""}


async def _n5(state: DatalensState) -> dict[str, Any]:
    """Recherche web : alimente l'extraction des pages en secours."""
    u = Understanding(**state["understanding"])
    queries = build_search_queries(u, state["question"])
    results = await web_search_multi(queries)
    return {"web_results": results}


async def _n6(state: DatalensState) -> dict[str, Any]:
    """Extraction web en PARALLELE : resultats de recherche cibles, puis sites du catalogue.

    Priorite aux pages issues de la recherche (requetes construites depuis la
    question). On ne retient que LA page qui donne le plus de points pertinents
    (jamais un melange de metriques incoherentes d'origine differente).
    """
    u = state.get("understanding") or {}
    metric = _metric(u, state.get("plan") or {})
    has_year_intent = _has_year_intent(u, state["question"])
    terms = _question_terms(u, state["question"])
    llm_extracts = 0
    semaphore = asyncio.Semaphore(3)

    async def _extract_one(url: str, name: str, official: bool, snippet: str = "") -> dict:
        nonlocal llm_extracts
        strict = not snippet  # page d'accueil du catalogue = filtrage strict
        async with semaphore:
            ed = None
            try:
                doc = await download(url)
                ed = extract_document(doc)
            except Exception as e:
                log.warning(f"extraction web {url[:60]}: {e}")
            text = ed.text if ed else snippet
            if not text:
                return {}
            found = _extract_web_points(ed, has_year_intent, terms, strict=strict) if ed else []
            # Extraction LLM : seulement si la page n'a pas de tableau exploitable.
            # Les statistiques vivent souvent au milieu d'articles longs : budget
            # de texte et nombre d'extractions larges enough pour les attraper.
            if not found and llm_extracts < 4 and len(text) > 200:
                llm_extracts += 1
                data = await extractor.extract_from_text(state["question"], metric, text[:10000])
                found = [{"category": str(d.get("category", "")).strip(), "value": _coerce_value(d.get("value"))}
                         for d in (data or []) if d.get("category")]
                found = [f for f in found if f["value"] is not None]
                if strict:
                    found = _points_pertinents(found, terms, has_year_intent)
                if len(found) < 2:
                    found = []
            return {"found": found, "url": url, "name": name, "official": official,
                    "context": text[:6000]}

    seen_urls = {s.get("url") for s in (state.get("used_sources") or [])}
    urls: list[tuple[str, str, bool, str]] = []
    # 1) Resultats de recherche (requetes construites depuis la question = les plus cibles)
    for r in (state.get("web_results") or [])[:8]:
        url = r.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            urls.append((url, url, False, r.get("body") or ""))
    # 2) Pages d'accueil du catalogue, uniquement si rien de mieux
    for cand in [c for c in (state.get("candidates") or []) if c.get("kind") == "website"][:2]:
        url = cand.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            urls.append((url, cand.get("name") or url, bool(cand.get("official")), ""))

    results = await asyncio.gather(*[_extract_one(url, name, official, snippet)
                                    for url, name, official, snippet in urls], return_exceptions=True)
    results = [r for r in results if isinstance(r, dict) and r.get("found")]

    # La page avec LE PLUS de points pertinents : une seule source coherente.
    # Les points pertinents peseNt 100x plus que le total : une page avec
    # 5 points pertinents bat une page avec 100 points hors sujet (ex: GitHub).
    def _score(res: dict) -> int:
        pts = res["found"]
        relevant = sum(1 for p in pts if _point_relevant(p, terms, has_year_intent))
        return relevant * 100 + len(pts)

    if not results:
        return {"data_points": state.get("data_points") or [], "used_sources": state.get("used_sources") or [],
                "web_context": "", "estimation_mode": state.get("estimation_mode") or False,
                "estimation_warning": state.get("estimation_warning") or ""}

    best = max(results, key=_score)
    points = _attach_sources(best["found"], best["url"], "website")
    used = [{"name": best["name"], "url": best["url"], "type": "website",
             "official": best["official"], "confidence": 0.6}]
    final_points = merge_points(points, settings.max_data_points)
    found_real = len(final_points) >= 2
    return {"data_points": final_points, "used_sources": used,
            "web_context": best["context"],
            "estimation_mode": False if found_real else (state.get("estimation_mode") or False),
            "estimation_warning": "" if found_real else (state.get("estimation_warning") or "")}


def _point_relevant(p: dict, terms: set[str], has_year_intent: bool) -> bool:
    cat = str(p.get("category", "")).lower()
    if has_year_intent and re.search(r"^(19|20)\d{2}(-\d{2}(-\d{2})?)?$|^\d{2}:\d{2}$", cat):
        return True
    return bool(terms) and any(t in cat for t in terms)


async def _n7(state: DatalensState) -> dict[str, Any]:
    """Recherche web PAR ANNEE quand aucune API ne repond (questions temporelles).

    Aucune donnee reelle trouvee -> reponse honnete, jamais de statistiques inventees.
    """
    u = state["understanding"]
    metric = _metric(u, state.get("plan") or {})
    if state.get("estimation_mode") and _has_year_intent(u, state["question"]):
        years = research.detect_years(u, state["question"])
        queries = research.build_year_queries(u, state["question"], years)
        year_results = await research.research_years(queries)
        year_points = await research.extract_years_points(u, state["question"], metric, year_results)
        if year_points:
            points = merge_points(year_points, settings.max_data_points)
            used = state.get("used_sources") or []
            for p in points:
                ref = p.get("source") or {}
                url = ref.get("url", "")
                if url and url not in {s.get("url") for s in used}:
                    used.append({"name": url, "url": url, "type": "website", "official": False,
                                 "confidence": ref.get("confidence", 0.5)})
            return {"data_points": points, "estimation_mode": False, "estimation_warning": "",
                    "used_sources": used, "year_results": year_results}
    return {"data_points": [], "estimation_mode": True,
            "estimation_warning": "Aucune donnee pertinente trouvee dans les sources officielles pour cette question.",
            "used_sources": state.get("used_sources") or []}


async def _n8(state: DatalensState) -> dict[str, Any]:
    """Estimation HONNETE en dernier recours : jamais de statistiques inventees.

    Moins de 2 points reels = donnees non fiables, on les ecarte puis on demande
    a l'agent d'estimation une reponse honnete. S'il n'a aucune base concrete,
    il renvoie data: [] et la reponse finale sera vide avec un avertissement.
    """
    if len(state.get("data_points") or []) >= 2:
        return {"estimation_mode": False, "estimation_warning": ""}
    u = state["understanding"]
    metric = _metric(u, state.get("plan") or {})
    context = state.get("web_context") or ""
    if not context:
        snippets = [r.get("body", "")[:400] for r in (state.get("web_results") or []) if r.get("body")]
        context = "\n".join(snippets)[:3000]
    # Si le contexte n'a AUCUN lien avec la question (ex: page GitHub pour une
    # question jeux video), on le retire : ne rien donner vaut mieux que laisser
    # l'agent inventer a partir de contenu hors sujet.
    terms = _question_terms(u, state["question"])
    if context and terms:
        lower = context.lower()
        if not any(t in lower for t in terms):
            log.info("estimation: contexte hors sujet, ignore")
            context = ""
    data = await estimator.estimate(state["question"], metric, context, u.get("question_type") or "general")

    points = []
    for d in data.get("data") or []:
        v = _coerce_value(d.get("value"))
        cat = str(d.get("category", "")).strip()
        if v is None or not cat:
            continue
        points.append({
            "category": cat[:80],
            "value": v,
            "unit": str(d.get("unit") or "") or metric,
            "estimated": True,
            "source": {"name": "Estimation", "url": "", "type": "estimation",
                       "confidence": 0.3, "estimated": True},
        })
    # Garde-fou : contexte vide = aucun ancrage, une categorie estimee sans
    # AUCUN lien avec la question est du bruit invente (ex: repos GitHub pour
    # "jeux video"). On la rejette. Avec un contexte pertinent, les categories
    # semantiques (React, Fruits...) sont conservees meme sans chevauchement.
    if points and not context:
        terms = _question_terms(u, state["question"])
        kept = _points_pertinents(points, terms, _has_year_intent(u, state["question"]))
        if len(kept) < len(points):
            log.info(f"estimation: {len(points) - len(kept)} categorie(s) hors sujet ecartee(s)")
        points = kept
    # Garde-fou de vraisemblance : une estimation doit rester ANCOREE dans le
    # contexte. On mesure l'ordre de grandeur des nombres du contexte (hors
    # annees) et on rejette toute valeur qui l'exploite (ex: "384600 millions"
    # invente alors que le contexte ne mentionne rien de tel).
    ctx_nums = []
    for token in re.findall(r"\d[\d\s.,]{0,15}", context or ""):
        t = token.strip().rstrip(".,")
        if re.fullmatch(r"(19|20)\d{2}", t):
            continue  # une annee n'est pas un ordre de grandeur
        v = _coerce_value(t)
        if v and v > 100:
            ctx_nums.append(v)
    ctx_max = max(ctx_nums) if ctx_nums else None
    seuil = max(1e9, 50 * ctx_max) if ctx_max else 1e9
    avant = len(points)
    points = [p for p in points if abs(p["value"]) <= seuil]
    if len(points) < avant:
        log.info(f"estimation: {avant - len(points)} valeur(s) non ancree(s) dans le contexte ecartee(s)")
    points = merge_points(points, settings.max_data_points)
    method = str(data.get("method") or "").strip()
    base_warning = str(data.get("warning") or "").strip()
    warning = f"{method} ({base_warning})" if method and base_warning else (method or base_warning or "Donnees estimees.")
    warning = warning[:300]
    if not points:
        return {"data_points": [], "estimation_mode": True,
                "estimation_warning": "Aucune donnee reellement disponible pour cette question."}
    return {"data_points": points, "estimation_mode": True, "estimation_warning": warning}


async def _n9(state: DatalensState) -> dict[str, Any]:
    """Recommandation du graphique : d'abord le LLM, repli deterministe sinon."""
    u = state["understanding"]
    plan = state.get("plan") or {}
    cp = await chart_recommendation.recommend_chart(
        state["question"], u.get("intent") or "", _metric(u, plan),
        state.get("data_points") or [], u.get("question_type") or "general",
    )
    # Garde deterministe : des categories temporelles = un line chart
    if _data_is_temporal(state.get("data_points") or []) and cp.chart_type != "line":
        cp.chart_type = "line"
    return {"chart_plan": cp.model_dump()}


async def _n10(state: DatalensState) -> dict[str, Any]:
    """Metadonnees du JSON (titre, description, analyse) par le LLM, pas les donnees."""
    u = state["understanding"]
    plan = state.get("plan") or {}
    cp = ChartPlanProxy(state.get("chart_plan") or {})
    meta = await json_builder.build_metadata(
        state["question"], u.get("intent") or "", cp, state.get("data_points") or [],
        u.get("question_type") or "general",
    )
    return {"metadata": _normalize_metadata(meta, u, plan, state["question"])}


class ChartPlanProxy:
    """Ajuste un dict ChartPlan vers le type attendu par json_builder."""

    def __init__(self, data: dict):
        self.chart_type = data.get("chart_type", "bar")
        self.reason = data.get("reason", "")
        self.metric_display = data.get("metric_display", "")
        self.options = data.get("options", {})


def _options_sains(options: dict) -> dict:
    """Ne garde que les paires cle/valeur scalaires : une fonction JS ou un objet
    imbrique dans les options casserait le JSON servi au frontend."""
    if not isinstance(options, dict):
        return {}
    return {k: v for k, v in options.items() if isinstance(v, (bool, int, float, str))}


def _normalize_metadata(meta: dict, u: dict, plan: dict, question: str) -> dict:
    hint = _HINTS.get(u.get("theme", ""), u.get("theme", ""))
    title = meta.get("title") or (f"{hint} - {question[:60]}" if hint else question[:120])
    return {
        "title": str(title)[:120],
        "description": str(meta.get("description") or ""),
        "metric": str(meta.get("metric") or _metric(u, plan)),
        "analysis": str(meta.get("analysis") or ""),
        "options": _options_sains(meta.get("options") or {}),
    }


async def _n11(state: DatalensState) -> dict[str, Any]:
    """Assemblage final : deterministe, depuis les points exacts."""
    u = state["understanding"]
    meta = state.get("metadata") or {}
    if (state.get("estimation_mode") or False) and not (state.get("data_points") or []):
        # Rien de reel ni d'estimable : reponse honnete, jamais de donnees inventees.
        final = _empty_response(
            state["question"],
            state.get("estimation_warning") or "Aucune donnee pertinente trouvee pour cette question.",
        )
    else:
        final = assemble_final(
            question=state["question"],
            intent=u.get("intent") or "",
            points=state.get("data_points") or [],
            sources=state.get("used_sources") or [],
            chart_plan=state.get("chart_plan") or {},
            metadata=meta,
            estimation_mode=bool(state.get("estimation_mode")),
            estimation_warning=state.get("estimation_warning") or "",
        )
    return {"final_json": final}


async def _n12(state: DatalensState) -> dict[str, Any]:
    """Validation finale par le LLM : signale, mais ne degrade jamais des donnees reelles."""
    final = state.get("final_json")
    if not final:
        return {"error": "Assemblage echoue", "estimation_mode": True}
    # Reponse honnete sans donnee : deja terminale, pas besoin de validation IA.
    if not (final.get("data") or []) and not (final.get("sources") or []):
        return {"final_json": final}
    # En mode estimation, l'absence de sources officielles est NORMALE : on
    # valide la coherence question/donnees, pas l'existence de vraies sources.
    est_mode = bool(state.get("estimation_mode"))
    ok, problems = await validator.validate_final(state["question"], final, estimation=est_mode)
    if ok:
        return {"final_json": final}
    log.warning(f"validation finale refusee: {problems[:2]}")
    detail = "; ".join(problems[:3])
    # Refus du validateur = donnee hors sujet ou incoherente : on ne la sert JAMAIS.
    # Une donnee refusee est pire qu'une reponse honnete vide (ex: compagnies
    # "Audio Tech" pour une question sur les marques tech les plus connues).
    return {"final_json": _empty_response(
        state["question"], f"Validation IA non concluante : {detail}")}


def _route_after_api(state: DatalensState) -> str:
    """Aiguillage : donnees API suffisantes et coherentes -> chart, sinon recherche web."""
    points = state.get("data_points") or []
    u = state.get("understanding") or {}
    if len(points) >= 2 and not (_has_year_intent(u, state["question"]) and not _data_is_temporal(points)):
        return "chart"
    return "recherche_web"


def _route_after_extraction(state: DatalensState) -> str:
    """Aiguillage : assez de donnees -> chart ; temporal -> par annee ; sinon estimation."""
    points = state.get("data_points") or []
    u = state.get("understanding") or {}
    if len(points) >= 2 and not (_has_year_intent(u, state["question"]) and not _data_is_temporal(points)):
        return "chart"
    if _has_year_intent(u, state["question"]):
        return "recherche_annee"
    return "estimation"


def _route_after_year(state: DatalensState) -> str:
    """Aiguillage : donnees par annee trouvees -> chart, sinon estimation."""
    return "chart" if len(state.get("data_points") or []) >= 2 else "estimation"


def build_graph():
    """Construit le graphe LangGraph : noeuds, arretes, branches conditionnelles."""
    builder = StateGraph(DatalensState)

    builder.add_node("comprendre", _n1)
    builder.add_node("sources", _n3)
    builder.add_node("api", _n4)
    builder.add_node("recherche_web", _n5)
    builder.add_node("extraction_web", _n6)
    builder.add_node("recherche_annee", _n7)
    builder.add_node("estimation", _n8)
    builder.add_node("chart", _n9)
    builder.add_node("metadata", _n10)
    builder.add_node("assemblage", _n11)
    builder.add_node("validation_finale", _n12)

    builder.set_entry_point("comprendre")
    builder.add_edge("comprendre", "sources")
    builder.add_edge("sources", "api")
    # Assez de donnees API -> chart direct (rapide), sinon recherche web
    builder.add_conditional_edges("api", _route_after_api,
                                  {"chart": "chart", "recherche_web": "recherche_web"})
    builder.add_edge("recherche_web", "extraction_web")
    builder.add_conditional_edges("extraction_web", _route_after_extraction,
                                  {"chart": "chart", "recherche_annee": "recherche_annee",
                                   "estimation": "estimation"})
    builder.add_conditional_edges("recherche_annee", _route_after_year,
                                  {"chart": "chart", "estimation": "estimation"})
    builder.add_edge("estimation", "chart")
    builder.add_edge("chart", "metadata")
    builder.add_edge("metadata", "assemblage")
    builder.add_edge("assemblage", "validation_finale")
    builder.add_edge("validation_finale", "__end__")

    return builder.compile()


def make_initial_state(question: str, history: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "question": question,
        "history": history or [],
        "understanding": {},
        "plan": {},
        "theme": "generic",
        "candidates": [],
        "data_points": [],
        "used_sources": [],
        "web_results": [],
        "web_context": "",
        "estimation_mode": False,
        "estimation_warning": "",
        "metadata": {},
        "chart_plan": {},
        "final_json": None,
        "error": None,
    }


def _empty_response(question: str, warning: str) -> dict:
    return {
        "title": question[:120],
        "description": "",
        "metric": "Valeur",
        "chart_type": "bar",
        "estimated": True,
        "warning": warning,
        "sources": [],
        "rapport_sources": {"score_global": 0, "sources_valides": 0, "sources_rejetees": 0, "details": []},
        "data": [],
        "analysis": "",
        "options": {},
    }


_graph_instance = None


def get_graph():
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = build_graph()
    return _graph_instance


async def ask(question: str, history: list[dict[str, Any]] | None = None) -> dict:
    """Point d'entree du pipeline : lance le graphe et retourne le JSON final."""
    graph = get_graph()
    try:
        result = await graph.ainvoke(make_initial_state(question, history))
        final = result.get("final_json")
        return final if final is not None else _empty_response(question, result.get("error") or "Aucune donnee exploitable.")
    except Exception as e:
        log.error(f"pipeline: {e}")
        return _empty_response(question, f"Erreur pipeline : {e}")
