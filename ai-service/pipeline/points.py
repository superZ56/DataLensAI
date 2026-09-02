"""Conversion de lignes/tableaux en points de donnees normalises."""
import re

_LABEL_KEYS = {"name", "nom", "country", "pays", "region", "category", "categorie",
               "label", "etiquet", "ville", "city", "language", "langue", "framework",
               "tag", "ligue", "league", "article", "title", "titre", "currency", "devise",
               "company", "app", "application", "marque", "brand", "produit", "product"}
_VALUE_HINTS = {"value", "valeur", "count", "total", "population", "pib", "gdp", "stars",
                "etoiles", "market_cap", "marketcap", "views", "edition_count", "number", "nombre"}


def _to_float(value) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        s = value.strip().lower()
        # Rangs ordinaux : "1st", "2nd", "3rd", "4th", "1er", "2e", "2eme"
        m = re.match(r"^([\d.,]+)\s*(st|nd|rd|th|er|e|eme|iem|e)?\b", s)
        if not m:
            return None
        num = re.sub(r"[^\d.,]", "", m.group(1)).replace(",", ".")
        try:
            return float(num)
        except ValueError:
            return None
    return None


def _is_year(value) -> bool:
    num = _to_float(value)
    return num is not None and 1900 <= num <= 2100


def rows_to_points(rows: list[dict]) -> list[dict]:
    """Convertit des lignes {colonne: valeur} en points {category, value} ou {category, series}.

    Priorites :
    1. Colonne annee + colonne numerique -> serie temporelle.
    2. Colonne texte (nom) + une colonne numerique -> classement.
    3. Colonne texte + plusieurs colonnes numeriques -> series multiples.
    """
    if not rows:
        return []
    keys = list(rows[0].keys())
    numeric_cols = [k for k in keys if _column_numeric(rows, k)]
    year_cols = [k for k in keys if _column_is_year(rows, k)]
    if not numeric_cols:
        return []

    def _is_index_col(k: str) -> bool:
        """Colonne qui n'est qu'un numero de ligne (1, 2, 3...) : les tableaux
        HTML numerotes ont une colonne d'index sans valeur de mesure."""
        vals = [_to_float(r.get(k)) for r in rows if _cell_is_number(r.get(k))]
        nn = [v for v in vals if v is not None]
        if len(nn) < max(3, len(rows) // 2):
            return False
        if any(v != int(v) for v in nn):
            return False
        return nn == [float(i) for i in range(1, len(nn) + 1)]

    # S'il existe plusieurs colonnes numeriques, on retire les index :
    # la vraie metrique est dans une autre colonne.
    if len(numeric_cols) >= 2:
        sans_index = [k for k in numeric_cols if not _is_index_col(k)]
        if sans_index:
            numeric_cols = sans_index

    text_cols = [k for k in keys if k not in numeric_cols and any(rows[i].get(k) not in (None, "") for i in range(min(3, len(rows))))]
    # Une colonne de libelle doit contenir du TEXTE : on ecarte les colonnes
    # majoritairement numeriques (index "#", "col1"...).
    def _mostly_numeric(k: str) -> bool:
        vals = [r.get(k) for r in rows[:8] if r.get(k) not in (None, "")]
        if not vals:
            return False
        return sum(1 for v in vals if _cell_is_number(v)) >= len(vals) * 0.7
    text_cols_sains = [k for k in text_cols if not _mostly_numeric(k)]
    label_key = _pick_label(text_cols_sains or text_cols) if text_cols else None

    # Liste enumeree sans vraie donnee ("1. Produit", "2. Produit"... avec
    # uniquement la colonne 1,2,3 comme chiffres) : rien a extraire.
    if label_key and len(numeric_cols) == 1 and _is_index_col(numeric_cols[0]):
        prefixes = sum(
            1 for r in rows[:5]
            if re.match(r"^\s*\d{1,3}\s*[\.\)\-:]", str(r.get(label_key) or ""))
        )
        if prefixes >= 3:
            return []

    # 1) Serie temporelle : une annee en abscisse
    if year_cols and numeric_cols:
        year_key = year_cols[0]
        value_keys = [k for k in numeric_cols if k != year_key]
        if not value_keys:
            return []
        value_key = value_keys[0]
        points = []
        for row in rows:
            y = row.get(year_key)
            v = _to_float(row.get(value_key))
            if y is not None and v is not None:
                points.append({"category": str(y), "value": v})
        return points

    # 2/3) Une colonne texte + colonnes numeriques
    if label_key:
        points = []
        for row in rows:
            # "1. Renault 5" -> "Renault 5" : on retire la numerotation du libelle.
            label = re.sub(r"^\s*\d{1,3}\s*[\.\)\-:]\s*", "", str(row.get(label_key) or "")).strip()
            if not label:
                continue
            values = {k: _to_float(row.get(k)) for k in numeric_cols}
            # La colonne Rang (1er, 2e...) ne porte pas d'information si on trie
            # deja par valeur : on l'ignore pour ne garder que la vraie metrique.
            rank_cols = [k for k in values if re.search(r"rank|rang|position|place|classement", k, re.I)]
            if rank_cols and len(values) > 1:
                values = {k: v for k, v in values.items() if k not in rank_cols}
            values = {k: v for k, v in values.items() if v is not None}
            if not values:
                continue
            if len(values) == 1:
                points.append({"category": label, "value": next(iter(values.values()))})
            else:
                points.append({"category": label, "series": values})
        return points

    # 4) Sans colonne texte : categories = valeurs de la premiere colonne
    first_key = keys[0]
    points = []
    for row in rows:
        v = _to_float(row.get(first_key))
        if v is not None:
            points.append({"category": str(row.get(first_key)), "value": v})
    return points


def _cell_is_number(value) -> bool:
    """Vrai si la cellule EST un nombre ("10.3", "1.", "2nd", "1 200,5").

    Contrairement a _to_float, on refuse les chaines qui COMMENCENT par un
    nombre mais continuent avec du texte ("1. Renault 5") : ce sont des
    libelles numerotes, pas des valeurs."""
    if isinstance(value, (int, float)):
        return True
    if not isinstance(value, str):
        return False
    s = value.strip().lower()
    return bool(re.fullmatch(r"[0-9\s.,]+[.]?\s*(st|nd|rd|th|er|e|eme|iem)?[.]?", s))


def _column_numeric(rows: list[dict], key: str) -> bool:
    numerics = sum(1 for r in rows if _cell_is_number(r.get(key)))
    return len(rows) > 0 and numerics >= max(1, len(rows) // 2)


def _column_is_year(rows: list[dict], key: str) -> bool:
    values = [r.get(key) for r in rows[:10]]
    nums = [_to_float(v) for v in values if _to_float(v) is not None]
    return bool(nums) and all(_is_year(v) for v in nums)


def _pick_label(text_cols: list[str]) -> str | None:
    for key in text_cols:
        if key.lower() in _LABEL_KEYS:
            return key
    for key in text_cols:
        if key.lower() in _VALUE_HINTS:
            continue
        return key
    return text_cols[0] if text_cols else None


def tables_to_points(tables: list[dict]) -> list[dict]:
    """Parcourt les tableaux et retourne les points du premier tableau exploitable."""
    for table in tables:
        entetes = table.get("entetes", [])
        data = table.get("data", [])
        if not entetes or not data:
            continue
        rows = []
        for row in data:
            if isinstance(row, dict):
                rows.append(row)
            elif isinstance(row, (list, tuple)):
                rows.append({entetes[i]: v for i, v in enumerate(row) if i < len(entetes)})
        points = rows_to_points(rows)
        if len(points) >= 2:
            return points
    return []


def _point_matches(p: dict, terms: set[str]) -> bool:
    """Vrai si la categorie du point partage un terme significatif avec la question."""
    if not terms:
        return True
    cat = str(p.get("category", "")).lower()
    return any(t in cat for t in terms)


def best_table_points(tables: list[dict], terms: set[str], has_year_intent: bool = True) -> list[dict]:
    """Retourne les points du tableau le PLUS pertinent avec la question.

    La pertinence se mesure sur les ENTETES du tableau (ex: colonne "Gold" pour
    une question sur l'or) ET sur les categories des points (noms de pays, etc.).
    Si aucun tableau ne partage de termes, on garde le premier tableau exploitable.
    """
    best: list[dict] = []
    best_score = 0
    first: list[dict] = []
    for table in tables:
        entetes = table.get("entetes", [])
        data = table.get("data", [])
        if not entetes or not data:
            continue
        rows = []
        for row in data:
            if isinstance(row, dict):
                rows.append(row)
            elif isinstance(row, (list, tuple)):
                rows.append({entetes[i]: v for i, v in enumerate(row) if i < len(entetes)})
        points = rows_to_points(rows)
        points = clean_points(points, has_year_intent)
        if len(points) < 2:
            continue
        if not first:
            first = points
        # Score = entetes pertinentes (3x) + categories de points pertinentes (1x)
        header_hits = sum(1 for h in entetes if _point_matches({"category": h}, terms))
        point_hits = sum(1 for p in points if _point_matches(p, terms))
        score = header_hits * 3 + point_hits
        if score > best_score:
            best, best_score = points, score
    return best or first


def clean_points(points: list[dict], has_year_intent: bool = True) -> list[dict]:
    """Elimine les artefacts de tableau parasites :
    categories 'annee' (ex: 'GBD 1990') associees a des valeurs 'annee' (ex: 1993.1996),
    quand la question ne porte pas sur le temps."""
    kept = []
    for p in points:
        cat = str(p.get("category") or "").strip()
        if not cat:
            continue
        val = p.get("value")
        cat_has_year = bool(re.search(r"(?:19|20)\d{2}", cat))
        val_is_year = isinstance(val, (int, float)) and 1900 <= val <= 2100
        if not has_year_intent and cat_has_year and val_is_year:
            continue
        kept.append(p)
    return kept


def merge_points(points: list[dict], max_items: int = 30) -> list[dict]:
    """Supprime les doublons par categorie et limite le nombre de points."""
    seen, out = set(), []
    for p in points:
        cat = str(p.get("category", ""))
        if not cat or cat in seen:
            continue
        seen.add(cat)
        out.append(p)
        if len(out) >= max_items:
            break
    return out
