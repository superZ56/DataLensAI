"""Assemblage du JSON final envoye au frontend (enrichi + retro-compatible)."""
from config import settings
from domain.models import FinalResponse, RapportSources
from validation.source_scorer import scorer_source

_ALLOWED_CHARTS = {
    "line", "bar", "horizontal_bar", "stacked_bar", "pie", "scatter",
    "heatmap", "gauge", "treemap", "radar",
}


def _serialize_point(p: dict, estimation_mode: bool = False) -> dict:
    item = {"category": p.get("category", "")}
    if p.get("series"):
        # Objet `series` (pour les nouveaux clients) + colonnes aplaties (retro-compatible)
        item["series"] = dict(p["series"])
        for k, v in p["series"].items():
            item[k] = v
    if p.get("value") is not None:
        item["value"] = p["value"]
    if p.get("unit"):
        item["unit"] = p["unit"]
    if p.get("estimated") or estimation_mode:
        item["estimated"] = True
    if p.get("source"):
        item["source"] = p["source"]
    return item


def _rapport(urls: list[str]) -> dict:
    valides = 0
    details = []
    for url in urls:
        score, stype, snom = scorer_source(url)
        details.append({"url": url, "nom": snom, "type": stype, "score": score})
        if score >= 5:
            valides += 1
    score_global = round(sum(d["score"] for d in details) / len(details), 1) if details else 0
    return {"score_global": score_global, "sources_valides": valides, "sources_rejetees": len(details) - valides, "details": details}


def assemble_final(
    *,
    question: str,
    intent: str,
    points: list[dict],
    sources: list[dict],
    chart_plan: dict,
    metadata: dict,
    estimation_mode: bool,
    estimation_warning: str,
) -> dict:
    """Construit la reponse finale de facon deterministe depuis les points."""
    urls = list(dict.fromkeys(s.get("url") for s in sources if s.get("url")))
    chart_type = chart_plan.get("chart_type", "bar")
    if chart_type not in _ALLOWED_CHARTS:
        chart_type = "bar"

    data = [_serialize_point(p, estimation_mode=estimation_mode) for p in points][: settings.max_data_points]

    options = dict(chart_plan.get("options") or {})
    options.update(metadata.get("options") or {})

    response = FinalResponse(
        title=str(metadata.get("title") or intent or question)[:120],
        description=str(metadata.get("description") or ""),
        metric=str(metadata.get("metric") or chart_plan.get("metric_display") or "Valeur"),
        chart_type=chart_type,
        estimated=estimation_mode,
        warning=estimation_warning if estimation_mode else "",
        sources=urls,
        rapport_sources=RapportSources(**_rapport(urls)),
        data=data,
        analysis=str(metadata.get("analysis") or ""),
        options=options,
    )
    return response.model_dump()
