"""Modeles Pydantic du domaine DataLensAI.

Chaque valeur transportee porte ses metadonnees de source et de confiance :
c est le "Source Confidence Score" demandé.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class Understanding(BaseModel):
    """Sortie structuree de l agent de comprehension de la question."""
    intent: str
    question_type: str = "general"
    indicators: list[str] = Field(default_factory=list)
    theme: str = ""
    countries: list[str] = Field(default_factory=list)
    years: list[int] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    filters: list[str] = Field(default_factory=list)
    units: list[str] = Field(default_factory=list)
    search_keywords: list[str] = Field(default_factory=list)
    language: str = "fr"


class Task(BaseModel):
    """Une tache du plan d execution."""
    id: str
    name: str
    description: str = ""


class Plan(BaseModel):
    """Plan d execution genere par le planner."""
    tasks: list[Task] = Field(default_factory=list)


class SourceCatalogApi(BaseModel):
    """Une API du catalogue (fichiers sources/*.json)."""
    nom: str
    description: str = ""
    url: str
    priorite: int = 5
    gratuit: bool = True
    auth: str | None = None
    format: str = "json"
    indicateurs: list[str] = Field(default_factory=list)
    params: dict[str, Any] = Field(default_factory=dict)


class SourceCatalogSite(BaseModel):
    """Un site du catalogue (fichiers sources/*.json)."""
    nom: str
    url: str
    priorite: int = 5
    langue: str = "fr"
    description: str = ""
    fiabilite: float = 5.0


class SourceCatalog(BaseModel):
    """Contenu complet d'un fichier sources/<theme>.json."""
    theme: str
    keywords: list[str] = Field(default_factory=list)
    apis: list[SourceCatalogApi] = Field(default_factory=list)
    websites: list[SourceCatalogSite] = Field(default_factory=list)


class SourceRef(BaseModel):
    """Reference de source rattachee a chaque valeur."""
    name: str
    url: str
    type: Literal["api", "website", "estimation", "web"]
    official: bool = False
    confidence: float = 0.5
    retrieved_at: str = ""


class DataPoint(BaseModel):
    """Une valeur extraite, avec sa provenance et son statut."""
    category: str
    value: float | None = None
    unit: str | None = None
    estimated: bool = False
    source: SourceRef | None = None
    series: dict[str, float] = Field(default_factory=dict)
    extra: dict[str, Any] = Field(default_factory=dict)


class ExtractedDocument(BaseModel):
    """Document telecharge puis parse, avant normalisation."""
    url: str
    title: str = ""
    content_type: str = "html"
    kind: str = "html"
    text: str = ""
    tables: list[dict] = Field(default_factory=list)
    lists: list[list[str]] = Field(default_factory=list)
    rows: list[dict] = Field(default_factory=list)
    raw: Any = None
    retrieved_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class ChartPlan(BaseModel):
    """Recommandation de graphique + metadonnees d affichage."""
    chart_type: str = "bar"
    reason: str = ""
    metric_display: str = ""
    x_label: str = ""
    y_label: str = ""
    options: dict[str, Any] = Field(default_factory=dict)


class RapportSources(BaseModel):
    """Resume qualitatif des sources utilisees."""
    score_global: float = 0.0
    sources_valides: int = 0
    sources_rejetees: int = 0
    details: list[dict[str, Any]] = Field(default_factory=list)


class FinalResponse(BaseModel):
    """Contrat JSON envoye au frontend (enrichi + retro-compatible)."""
    title: str
    description: str = ""
    metric: str = ""
    chart_type: str = "bar"
    estimated: bool = False
    warning: str = ""
    sources: list[str] = Field(default_factory=list)
    rapport_sources: RapportSources = Field(default_factory=RapportSources)
    data: list[dict[str, Any]] = Field(default_factory=list)
    analysis: str = ""
    options: dict[str, Any] = Field(default_factory=dict)
