"""Etat du graphe LangGraph : TypedDict partage entre tous les noeuds."""
from typing import Any, TypedDict


class DatalensState(TypedDict, total=False):
    question: str
    history: list[dict[str, Any]]
    understanding: dict[str, Any]
    plan: dict[str, Any]
    theme: str
    candidates: list[dict[str, Any]]
    data_points: list[dict[str, Any]]
    used_sources: list[dict[str, Any]]
    web_results: list[dict[str, Any]]
    web_context: str
    year_results: dict[int, list[dict[str, Any]]]
    estimation_mode: bool
    estimation_warning: str
    metadata: dict[str, Any]
    chart_plan: dict[str, Any]
    final_json: dict[str, Any]
    error: str | None
