"""Agent JSON Builder : produit les metadonnees du JSON final (pas les donnees).

Les donnees sont assemblees par le code : le LLM ne fournit que titre,
description, metrique, analyse et options d'affichage.
"""
import json

from agents.base import SYSTEM, agent_prompt
from core.llm import llm
from core.logging import log
from domain.models import ChartPlan
from rules.loader import rule_for


def _data_summary(points: list[dict], max_items: int = 40) -> str:
    """Resume des donnees EXACTES transmis au LLM pour l'analyse."""
    lines = []
    for p in points[:max_items]:
        cat = p.get("category", "?")
        val = p.get("value")
        if val is not None:
            lines.append(f"  - {cat}: {val}")
        else:
            cols = ", ".join(f"{k}={v}" for k, v in p.get("series", {}).items())
            lines.append(f"  - {cat}: {cols}")
    return "\n".join(lines) or "(aucune valeur)"


async def build_metadata(question: str, intent: str, chart_plan: ChartPlan, points: list[dict], question_type: str = "general") -> dict:
    rule = rule_for(question_type)
    prompt = (
        agent_prompt("json_builder.txt")
        .replace("{question}", question)
        .replace("{intent}", intent)
        .replace("{chart_plan}", f"{chart_plan.chart_type} - {chart_plan.reason}")
        .replace("{data_summary}", _data_summary(points))
        .replace("{rule}", json.dumps(rule, ensure_ascii=False)[:900])
    )
    try:
        return await llm.chat_json(SYSTEM, prompt, max_tokens=1024, temperature=0.0)
    except Exception as e:
        log.warning(f"json_builder: {e}, metadonnees deterministes")
        return _deterministic_metadata(question, intent, points)


def _deterministic_metadata(question: str, intent: str, points: list[dict]) -> dict:
    """Metadonnees generees par le code (mode secours LLM) : coherentes et stables."""
    n = len(points)
    top = points[0] if points else {}
    top_label = str(top.get("category", ""))
    top_value = top.get("value")
    metric = "Valeur"
    analysis = f"{n} points de donnees."
    if n == 2 and all(p.get("value") is not None for p in points):
        a, b = points[0]["value"], points[1]["value"]
        analysis = (f"Comparaison : {points[0].get('category')} ({a}) contre "
                    f"{points[1].get('category')} ({b}).")
    elif n >= 3 and top_value is not None:
        if top_value:
            analysis = f"{top_label} arrive en tete avec {top_value}."
    elif any(p.get("series") for p in points):
        analysis = f"Evolution de {n} categories sur plusieurs annees."
    return {
        "title": (intent or question)[:120],
        "description": f"Repartition basee sur {n} donnees provenant de sources reelles.",
        "metric": metric,
        "analysis": analysis,
        "options": {},
    }
