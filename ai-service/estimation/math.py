"""Estimation mathematique : combler les valeurs manquantes de facon honnete."""
from domain.models import DataPoint


def interpolate_series(points: list[DataPoint]) -> list[DataPoint]:
    """Interpolation lineaire des valeurs manquantes dans une serie temporelle."""
    known = [(p.category, p.value) for p in points if p.value is not None]
    if len(known) < 2:
        return points

    output: list[DataPoint] = []
    for p in points:
        if p.value is not None:
            output.append(p)
            continue
        estime = _linear(known, p.category)
        if estime is not None:
            p.value = round(estime, 2)
            p.estimated = True
            output.append(p)
    return output


def _linear(known: list[tuple[str, float]], target: str) -> float | None:
    """Interpolation entre les deux points connus encadrant target (si c'est numerique)."""
    try:
        target_num = float(target)
    except (TypeError, ValueError):
        return None
    below = [(t, v) for t, v in known if _num(t) is not None and _num(t) <= target_num]
    above = [(t, v) for t, v in known if _num(t) is not None and _num(t) >= target_num]
    if not below or not above:
        return None
    t0, v0 = max(below, key=lambda x: x[0])
    t1, v1 = min(above, key=lambda x: x[0])
    if t1 == t0:
        return v0
    return v0 + (v1 - v0) * (target_num - t0) / (t1 - t0)


def _num(text: str) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None
