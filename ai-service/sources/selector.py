"""Selection et classement des candidats (APIs puis sites) depuis le catalogue."""
from domain.models import SourceCatalog, SourceCatalogApi, SourceCatalogSite, Understanding
from sources.matcher import match_indicator


class SourceCandidate:
    """Candidat source (API ou site) pret pour l'appel ou le telechargement."""

    def __init__(self, kind: str, name: str, url: str, score: float, official: bool, format: str = "json", **extra):
        self.kind = kind
        self.name = name
        self.url = url
        self.score = score
        self.official = official
        self.format = format
        self.extra = extra

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "name": self.name,
            "url": self.url,
            "score": self.score,
            "official": self.official,
            "format": self.format,
            **self.extra,
        }


def select_candidates(catalog: SourceCatalog, understanding: Understanding) -> list[SourceCandidate]:
    """Retourne les candidats du catalogue tries : APIs d'abord, puis sites.

    Le score combine la priorite du catalogue et la pertinence des indicateurs.
    Le code decide : le LLM ne choisit jamais seul les sources.
    """
    texte = " ".join(understanding.indicators + understanding.search_keywords).lower()
    candidates: list[SourceCandidate] = []

    for api in catalog.apis:
        pertinence = _pertinence(api, texte)
        if pertinence <= 0 and api.indicateurs:
            continue  # API hors sujet
        score = max(1.0, 10.0 - api.priorite) * (0.5 + 0.5 * pertinence)
        candidates.append(SourceCandidate(
            kind="api",
            name=api.nom,
            url=api.url,
            score=score,
            official=True,
            format=api.format,
            auth=api.auth,
            params=api.params,
        ))

    for site in catalog.websites:
        pertinence = _pertinence_site(site, texte)
        if pertinence <= 0 and catalog.keywords:
            continue
        score = site.fiabilite * (0.5 + 0.5 * pertinence)
        candidates.append(SourceCandidate(
            kind="website",
            name=site.nom,
            url=site.url,
            score=score,
            official=site.fiabilite >= 8,
            format="html",
            langue=site.langue,
        ))

    # Les APIs passent avant les sites, puis par score decroissant
    return sorted(candidates, key=lambda c: (c.kind == "api", c.score), reverse=True)


def _pertinence(api: SourceCatalogApi, texte: str) -> float:
    if not api.indicateurs:
        return 1.0
    hits = sum(1 for ind in api.indicateurs if match_indicator(texte, ind))
    return hits / len(api.indicateurs)


def _pertinence_site(site: SourceCatalogSite, texte: str) -> float:
    return 1.0 if any(w in texte for w in site.nom.lower().split()) else 0.5
