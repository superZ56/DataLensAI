"""Agent Chart Recommendation : choisit le graphique le plus adapte."""
import re

from agents.base import SYSTEM, agent_prompt
from core.llm import llm
from core.logging import log
from domain.models import ChartPlan

_TIME_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$|^\d{2}:\d{2}$|^\d{4}$")


def _data_shape(points: list[dict]) -> str:
    """Decrit la forme des donnees pour guider le choix du graphique."""
    n = len(points)
    multi_series = any(p.get("series") for p in points)
    time_like = all(bool(_TIME_RE.match(str(p.get("category", "")))) for p in points[:5]) if points else False
    if multi_series:
        return "plusieurs series sur un axe commun"
    if time_like and n >= 3:
        return "serie temporelle"
    return "comparaison de categories"


def _deterministic_chart(points: list[dict], question_type: str = "general") -> ChartPlan:
    """Choix de graphique SANS LLM, base sur la forme reelle des donnees.

    Utilise quand le LLM est indisponible (quota) : le choix est alors
    deterministe et garanti coherent avec les donnees.
    """
    n = len(points)
    multi_series = any(p.get("series") for p in points)
    time_like = all(bool(_TIME_RE.match(str(p.get("category", "")))) for p in points[:5]) if points else False

    if multi_series and time_like:
        chart = "line"
    elif time_like and n >= 3:
        chart = "line"
    elif question_type == "distribution" and n <= 12:
        chart = "pie"
    elif question_type == "correlation":
        chart = "scatter"
    elif n >= 10:
        chart = "horizontal_bar"
    else:
        chart = "bar"
    return ChartPlan(chart_type=chart, metric_display="Valeur",
                     reason="Choix deterministe (mode secours LLM)")


async def recommend_chart(question: str, intent: str, metric: str, points: list[dict], question_type: str = "general") -> ChartPlan:
    prompt = (
        agent_prompt("chart_recommendation.txt")
        .replace("{question}", question)
        .replace("{intent}", intent)
        .replace("{metric}", metric or "Valeur")
        .replace("{data_shape}", _data_shape(points))
        .replace("{question_type}", question_type)
    )
    try:
        data = await llm.chat_json(SYSTEM, prompt, max_tokens=256, temperature=0.0)
        return ChartPlan(
            chart_type=str(data.get("chart_type") or "bar"),
            reason=str(data.get("reason") or ""),
            metric_display=str(data.get("metric_display") or metric or "Valeur"),
            x_label=str(data.get("x_label") or ""),
            y_label=str(data.get("y_label") or ""),
            options=data.get("options") or {},
        )
    except Exception as e:
        log.warning(f"chart_recommendation: {e}, repli deterministe")
        return _deterministic_chart(points, question_type)
