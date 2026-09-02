"""Charge et indexe les catalogues de sources depuis sources/*.json."""
import json
from pathlib import Path

from config import SOURCES_DIR
from domain.models import SourceCatalog, SourceCatalogApi, SourceCatalogSite
from core.logging import log


def _parse_api(data: dict) -> SourceCatalogApi:
    return SourceCatalogApi(
        nom=data.get("nom", "API"),
        description=data.get("description", ""),
        url=data.get("url", ""),
        priorite=int(data.get("priorite", 5)),
        gratuit=bool(data.get("gratuit", True)),
        auth=data.get("auth"),
        format=data.get("format", "json"),
        indicateurs=data.get("indicateurs", []),
        params=data.get("params", {}),
    )


def _parse_site(data: dict) -> SourceCatalogSite:
    return SourceCatalogSite(
        nom=data.get("nom", "Site"),
        url=data.get("url", ""),
        priorite=int(data.get("priorite", 5)),
        langue=data.get("langue", "fr"),
        description=data.get("description", ""),
        fiabilite=float(data.get("fiabilite", 5.0)),
    )


def load_catalog(theme: str) -> SourceCatalog | None:
    """Charge un catalogue par theme."""
    path = Path(SOURCES_DIR) / f"{theme}.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return SourceCatalog(
            theme=data.get("theme", theme),
            keywords=data.get("keywords", []),
            apis=[_parse_api(a) for a in data.get("apis", [])],
            websites=[_parse_site(s) for s in data.get("websites", [])],
        )
    except Exception as e:
        log.error(f"chargement catalogue {theme}: {e}")
        return None


def load_all_catalogs() -> dict[str, SourceCatalog]:
    """Charge tous les catalogues du dossier sources/."""
    catalogs: dict[str, SourceCatalog] = {}
    for path in sorted(Path(SOURCES_DIR).glob("*.json")):
        cat = load_catalog(path.stem)
        if cat:
            catalogs[cat.theme] = cat
    return catalogs
