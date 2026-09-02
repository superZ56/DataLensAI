"""Validation de coherence des donnees extraites."""
from domain.models import DataPoint

_MAX_VALUE = 1e15
_ALLOWED_NEGATIVE = {"croissance", "inflation", "growth", "variation", "change", "temperature"}


def is_rank_sequence(values: list[float]) -> bool:
    """Vrai si les valeurs ressemblent a un simple rang (1,2,3...) ou suite inventee."""
    if len(values) < 3:
        return False
    rangs_asc = list(range(1, len(values) + 1))
    rangs_desc = list(range(len(values), 0, -1))
    if values == rangs_asc or values == rangs_desc:
        return True
    # Suite geometrique /10 (signature d'hallucination)
    paire = sum(1 for a, b in zip(values, values[1:]) if a > 1000 and b > 0 and abs(b - a / 10) <= 1)
    return paire >= 2


def validate_points(points: list[DataPoint], min_items: int = 2) -> tuple[bool, list[str]]:
    """Verifie la coherence des points : types, bornes, doublons, rangs suspects."""
    problems: list[str] = []
    if not points:
        return False, ["Aucun point de donnees"]

    valeurs = [p.value for p in points if p.value is not None]
    series_vals = [v for p in points for v in p.series.values() if isinstance(v, (int, float))]

    if not valeurs and not series_vals:
        return False, ["Aucune valeur numerique exploitable"]

    if len(valeurs) + len(series_vals) < min_items:
        return False, [f"Trop peu de valeurs (minimum {min_items})"]

    for p in points:
        cat = p.category.strip()
        if not cat or len(cat) < 2:
            problems.append(f"Categorie invalide ou trop courte: '{p.category}'")
        if p.value is not None:
            if p.value > _MAX_VALUE:
                problems.append(f"Valeur anormalement elevee: {p.value}")
            if p.value < 0 and not any(k in cat.lower() for k in _ALLOWED_NEGATIVE):
                problems.append(f"Valeur negative suspecte: {p.value} pour '{cat}'")
        for v in p.series.values():
            if not isinstance(v, (int, float)):
                problems.append(f"Valeur de serie non numerique: {v}")
            elif v > _MAX_VALUE:
                problems.append(f"Valeur de serie anormalement elevee: {v}")

    if valeurs and is_rank_sequence(valeurs):
        problems.append("Valeurs suspectes: suite parfaite (rang ou serie inventee)")

    # Valeurs identiques sur toutes les lignes : suspect
    if len(set(valeurs)) == 1 and len(valeurs) > 1:
        problems.append("Valeurs identiques partout, donnees probablement inexploitables")

    return len(problems) == 0, problems
