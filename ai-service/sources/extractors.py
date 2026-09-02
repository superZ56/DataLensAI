"""Extracteurs de points de donnees pour les APIs du catalogue.

Chaque extracteur convertit la reponse JSON d'une API en liste de
{"category", "value", "unit"}. Meme principe d'extension que builders.py.
"""
import re
from typing import Any

from domain.models import Understanding
from sources.builders import veut_le_monde

# Codes ISO3 des 54 pays africains (ONU) : filtre deterministe, pas de LLM.
_AFRICA_ISO3 = {
    "DZA", "AGO", "BEN", "BWA", "BFA", "BDI", "CPV", "CMR", "CAF", "TCD",
    "COM", "COG", "COD", "CIV", "DJI", "EGY", "GNQ", "ERI", "SWZ", "ETH",
    "GAB", "GMB", "GHA", "GIN", "GNB", "KEN", "LSO", "LBR", "LBY", "MDG",
    "MWI", "MLI", "MRT", "MUS", "MAR", "MOZ", "NAM", "NER", "NGA", "RWA",
    "STP", "SEN", "SYC", "SLE", "SOM", "ZAF", "SSD", "SDN", "TZA", "TGO",
    "TUN", "UGA", "ZMB", "ZWE",
}

_WB_UNITS = {
    "AG.SRF.TOTL.K2": "km²", "SP.POP.TOTL": "habitants", "SP.DYN.LE00.IN": "années",
    "NY.GDP.MKTP.CD": "USD", "NY.GDP.PCAP.CD": "USD/hab", "FP.CPI.TOTL.ZG": "%",
    "EN.POP.DNST": "hab/km²", "SH.DYN.MORT": "‰",
    "SH.STA.MMRT": "/100 000", "SH.STA.DIAB.ZS": "%", "SH.STA.OBES.ZS": "%",
    "SI.POV.DDAY": "%", "ST.INT.ARVL": "arrivées",
    "EG.USE.ELEC.KH.PC": "kWh/hab", "EG.FEC.RNEW.ZS": "%", "EG.USE.PCAP.KG.OE": "kg éq. pétrole",
    "IT.CEL.SETS.P2": "/100 hab", "IT.NET.USER.ZS": "%",
}


def extract_points(base_url: str, data: Any, u: Understanding | None = None) -> list[dict] | None:
    """Retourne les points extraits d'une reponse API, ou None si inconnue."""
    try:
        if "api.worldbank.org" in base_url:
            return _wb_extract(data, u, base_url)
        if "covid.ourworldindata.org" in base_url:
            return _owid_covid_extract(data, u)
        if "api.github.com" in base_url:
            return _github_extract(data)
        if "api.coingecko.com" in base_url:
            return _coingecko_extract(data)
        if "api.coincap.io" in base_url:
            return _coincap_extract(data)
        if "air-quality-api.open-meteo.com" in base_url:
            return _airq_extract(data)
        if "open-meteo.com" in base_url:
            return _meteo_extract(data)
        if "api.spacexdata.com" in base_url:
            return _spacex_extract(data)
        if "openlibrary.org" in base_url:
            return _ol_extract(data)
        if "api.stackexchange.com" in base_url:
            return _stackexchange_extract(data)
        if "api.frankfurter.app" in base_url:
            return _frankfurter_extract(data)
        if "api.blockchain.info" in base_url:
            return _blockchain_extract(data, u)
        if "api.ecb.europa.eu" in base_url:
            return _ecb_extract(data)
        if "thesportsdb.com" in base_url:
            return _sports_extract(data)
        if "wikimedia.org" in base_url:
            return _wiki_extract(data)
        if "power.larc.nasa.gov" in base_url:
            return _nasa_power_extract(data)
        if "earthquake.usgs.gov" in base_url:
            return _usgs_extract(data)
        if "eurostat" in base_url:
            return _eurostat_extract(data)
        if "openfoodfacts.org" in base_url:
            return _off_extract(data)
        if "pokeapi.co" in base_url:
            return _poke_extract(data)
        if "dog.ceo" in base_url:
            return _dog_extract(data)
        if "thecatapi.com" in base_url:
            return _cat_extract(data)
        if "ip-api.com" in base_url:
            return _ip_extract(data)
    except Exception:
        return None
    return None


def _wb_extract(data: Any, u: Understanding | None = None, url: str = "") -> list[dict] | None:
    if not isinstance(data, list) or len(data) < 2 or not isinstance(data[1], list):
        return None
    entries = data[1]
    # L'unite se lit dans la reponse elle-meme (l'URL passee ici est celle du
    # catalogue, sans le code d'indicateur).
    code = next(((e.get("indicator") or {}).get("id") or "" for e in entries[:1]), "")
    unit = next((v for k, v in _WB_UNITS.items() if k in code), None)
    # Question mondiale : l'agregat World EST la donnee demandee. On produit des
    # points plats {annee, total} au lieu du filtre anti-agregats ci-dessous.
    if u is not None and not u.countries and veut_le_monde(u):
        points = [{"category": str(e.get("date", "")), "value": float(e["value"]), "unit": unit}
                  for e in entries if e.get("value")]
        points.sort(key=lambda p: p["category"])
        return points or None
    par_pays: dict[str, dict[str, float]] = {}
    for e in entries:
        if not e.get("value"):
            continue
        # Les agregats WB (World, IDA, groupes de revenus, regions) ne sont pas
        # des pays : on ne les affiche jamais dans un classement de pays.
        if (e.get("region") or {}).get("value") == "Aggregates":
            continue
        nom = e.get("country", {}).get("value", "")
        annee = str(e.get("date", ""))
        if nom and annee:
            par_pays.setdefault(nom, {})[annee] = float(e["value"])
    if not par_pays:
        return None
    # Plusieurs annees par pays -> serie temporelle multi-pays
    if any(len(v) > 1 for v in par_pays.values()):
        annees = sorted({a for v in par_pays.values() for a in v})
        return [{"category": a, "series": {nom: serie[a] for nom, serie in par_pays.items() if a in serie}}
                for a in annees]
    # Mode classement : filtre Afrique si demandee, tri decroissant
    items = [{"category": nom, "value": serie[next(iter(serie))], "unit": unit}
             for nom, serie in par_pays.items()]
    if u and _veut_afrique(u):
        code_par_nom = {e["country"]["value"]: e["countryiso3code"]
                        for e in entries if e.get("country", {}).get("value")}
        items = [it for it in items if code_par_nom.get(it["category"]) in _AFRICA_ISO3]
    if not items:
        return None
    items.sort(key=lambda x: x["value"], reverse=True)
    return items[:15]


def _veut_afrique(u: Understanding) -> bool:
    texte = (u.intent + " " + " ".join(u.filters)).lower()
    return "afrique" in texte or "africa" in texte


def _owid_covid_extract(data: Any, u: Understanding | None = None) -> list[dict] | None:
    """OWID COVID : serie temporelle journaliere (morts/cas) pour le monde ou un pays.

    Le JSON est un dict {ISO3: {"location": nom, "data": [{"date", "total_deaths",
    "total_cases", ...}]}}. On choisit le pays demande (sinon le monde) et la
    metrique depuis la question (morts/cas), puis on echantillonne a <=60 points.
    """
    if not isinstance(data, dict) or not data:
        return None
    # Garde-fou general : l'API OWID COVID ne repond QUE si la question parle
    # reellement de covid/epidemie, sinon elle detournerait des questions health
    # voisines (ex: mortalite infantile) vers des morts covid.
    texte_question = " ".join([(u.intent if u else ""), *(u.indicators if u else []), *(u.search_keywords if u else [])]).lower()
    if not re.search(r"covid|corona|pandemie|pandemic|epidemie|epidemic|virus", texte_question):
        return None
    # Pays demande : on matche le champ "location" (nom), sinon monde (OWID_WRL)
    entry = None
    if u and u.countries:
        lower = {str(v.get("location", "")).strip().lower(): k for k, v in data.items()}
        for c in u.countries:
            if c.strip().lower() in lower:
                entry = data[lower[c.strip().lower()]]
                break
    if entry is None:
        entry = data.get("OWID_WRL") or next(iter(data.values()))
    rows = (entry or {}).get("data") or []
    if not rows:
        return None
    intent = ((u.intent if u else "") + " " + " ".join(u.indicators if u else [])).lower()
    if re.search(r"mort|deces|death|dead", intent):
        metric, unit = "total_deaths", "morts"
    elif re.search(r"cas|case|infect", intent):
        metric, unit = "total_cases", "cas"
    else:
        metric, unit = "total_cases", "cas"
    points = [{"category": r.get("date", ""), "value": float(r[metric]), "unit": unit}
              for r in rows if r.get(metric) is not None and r.get("date")]
    if len(points) < 2:
        return None
    step = max(1, len(points) // 60)
    return points[::step]


def _github_extract(data: Any) -> list[dict] | None:
    items = data.get("items", []) if isinstance(data, dict) else []
    return [{"category": i["full_name"], "value": i["stargazers_count"]}
            for i in items[:15] if i.get("stargazers_count")] or None


def _coingecko_extract(data: Any) -> list[dict] | None:
    if not isinstance(data, list):
        return None
    return [{"category": i["name"], "value": i.get("market_cap")} for i in data[:15] if i.get("market_cap")] or None


def _coincap_extract(data: Any) -> list[dict] | None:
    items = data.get("data", []) if isinstance(data, dict) else []
    return [{"category": i["name"], "value": float(i["marketCapUsd"])} for i in items[:15] if i.get("marketCapUsd")] or None


def _meteo_extract(data: Any) -> list[dict] | None:
    if not isinstance(data, dict):
        return None
    daily = data.get("daily", {})
    if daily.get("time"):
        times = daily["time"]
        series_keys = [k for k in daily if k != "time"]
        if not series_keys:
            return None
        key = series_keys[0]
        return [{"category": t, "value": v, "unit": _meteo_unit(key)}
                for t, v in zip(times, daily[key]) if v is not None][:31]
    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    temps = hourly.get("temperature_2m", [])
    if times and temps:
        step = max(1, len(times) // 12)
        return [{"category": t.split("T")[1][:5] if "T" in t else t, "value": v, "unit": "°C"}
                for t, v in zip(times, temps)][::step][:15]
    return None


def _meteo_unit(key: str) -> str:
    return "°C" if "temperature" in key else ("mm" if "precipitation" in key else "")


def _spacex_extract(data: Any) -> list[dict] | None:
    docs = data.get("docs", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
    return [{"category": l.get("name", "?"), "value": 1} for l in docs[:15]] or None


def _ol_extract(data: Any) -> list[dict] | None:
    works = data.get("works", []) if isinstance(data, dict) else []
    return [{"category": w.get("title", "?"), "value": w.get("edition_count", 0)} for w in works[:15]] or None


def _stackexchange_extract(data: Any) -> list[dict] | None:
    items = data.get("items", []) if isinstance(data, dict) else []
    return [{"category": i.get("tag_name", "?"), "value": i.get("count", 0)} for i in items[:15]] or None


def _frankfurter_extract(data: Any) -> list[dict] | None:
    rates = data.get("rates", {}) if isinstance(data, dict) else {}
    return [{"category": cur, "value": rate, "unit": "par EUR"} for cur, rate in rates.items()] or None


def _blockchain_extract(data: Any, u: Understanding | None = None) -> list[dict] | None:
    """Blockchain.com : serie quotidienne du prix du bitcoin. x = timestamp, y = prix USD."""
    if not isinstance(data, dict) or not isinstance(data.get("values"), list):
        return None
    from datetime import datetime, timezone

    out = []
    for v in data["values"]:
        if not isinstance(v, dict) or v.get("y") is None:
            continue
        try:
            date = datetime.fromtimestamp(v["x"], tz=timezone.utc).strftime("%Y-%m-%d")
        except (TypeError, ValueError, OSError):
            continue
        out.append({"category": date, "value": float(v["y"]), "unit": "USD"})
    if not out:
        return None
    # Sans annees demandees : les valeurs recentes (fin de serie) pour "aujourd hui".
    if not (u and u.years):
        out = out[::-1]
    return out[:100] or None


def _ecb_extract(data: Any) -> list[dict] | None:
    series = None
    if isinstance(data, dict):
        for ds in data.get("dataSets", []):
            for key, obs in (ds.get("series", {}) or {}).items():
                observations = obs.get("observations", {})
                if observations:
                    series = {k: v[0] for k, v in observations.items()}
                    break
            if series:
                break
        dims = (data.get("structure", {}).get("dimensions", {}).get("series", [{}])[0] or {}).get("values", [])
    if not series:
        return None
    # Reperer la colonne devise via les dimensions
    devises = [d.get("id") for d in (dims or []) if d.get("id")]
    out = []
    for key, val in series.items():
        nom = devises[int(key)] if key.isdigit() and int(key) < len(devises) else key
        out.append({"category": nom, "value": val, "unit": "par EUR"})
    return out[:20] or None


def _sports_extract(data: Any) -> list[dict] | None:
    leagues = data.get("leagues", []) if isinstance(data, dict) else []
    return [{"category": l.get("strLeague", "?"), "value": 1} for l in leagues[:15]] or None


def _wiki_extract(data: Any) -> list[dict] | None:
    items = data.get("items", []) if isinstance(data, dict) else []
    if not items:
        return None
    articles = items[0].get("articles", [])
    out = [{"category": a.get("article", "?").replace("_", " "), "value": a.get("views", 0)}
           for a in articles[:15] if a.get("views")]
    return out or None


def _nasa_power_extract(data: Any) -> list[dict] | None:
    """NASA POWER : series temporelles T2M (°C) et PRECTOTCORR (mm), -999.0 = jour manquant."""
    if not isinstance(data, dict):
        return None
    params = (data.get("properties") or {}).get("parameter") or {}
    param = next((p for p in ("T2M", "PRECTOTCORR") if isinstance(params.get(p), dict) and params[p]), None)
    if not param:
        return None
    series = params[param]
    unit = "°C" if param == "T2M" else "mm"
    dates = sorted(series.keys())
    out = []
    for d in dates:
        v = series[d]
        if v is None or v == -999.0:
            continue
        out.append({"category": d, "value": float(v), "unit": unit})
    return out[:31] or None


def _airq_extract(data: Any) -> list[dict] | None:
    """Open-Meteo Air Quality : concentration pm10 / pm2.5 par heure."""
    if not isinstance(data, dict):
        return None
    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    key = "pm2_5" if hourly.get("pm2_5") else "pm10"
    values = hourly.get(key, [])
    if not times or not values:
        return None
    step = max(1, len(times) // 12)
    return [{"category": t.split("T")[1][:5], "value": float(v), "unit": "µg/m³"}
            for t, v in zip(times, values) if v is not None][::step][:15]


def _usgs_extract(data: Any) -> list[dict] | None:
    """USGS : plus forts seismes recents (magnitude)."""
    feats = data.get("features", []) if isinstance(data, dict) else []
    out = []
    for f in feats:
        p = f.get("properties", {})
        mag = p.get("mag")
        if mag is not None:
            out.append({"category": p.get("place", "?"), "value": float(mag), "unit": "Mw"})
    return out[:15] or None


def _eurostat_extract(data: Any) -> list[dict] | None:
    """Eurostat : population par pays (SDMX-JSON, age=TOTAL/sex=T -> une valeur par pays)."""
    if not isinstance(data, dict):
        return None
    obs = data.get("value") or {}
    geo = (data.get("dimension") or {}).get("geo") or {}
    cat = geo.get("category") or {}
    idx = cat.get("index") or {}
    labels = cat.get("label") or {}
    if not obs or not idx or not labels:
        return None
    code_of = {pos: code for code, pos in idx.items()}
    out = []
    for key, val in obs.items():
        code = code_of.get(int(key))
        if code:
            out.append({"category": labels.get(code, code), "value": float(val), "unit": "habitants"})
    return sorted(out, key=lambda x: x["value"], reverse=True)[:15] or None


def _off_extract(data: Any) -> list[dict] | None:
    """Open Food Facts : produits et note nutriscore (a=5 ... e=1)."""
    prods = data.get("products", []) if isinstance(data, dict) else []
    grades = {"a": 5, "b": 4, "c": 3, "d": 2, "e": 1}
    out = []
    for p in prods:
        nom = p.get("product_name") or p.get("generic_name") or "?"
        score = grades.get((p.get("nutrition_grades") or "").lower())
        if nom and score:
            out.append({"category": nom, "value": float(score), "unit": "nutriscore", "extra": {"grade": p.get("nutrition_grades")}})
    return out[:15] or None


def _poke_extract(data: Any) -> list[dict] | None:
    """PokeAPI : liste des pokemons (index de popularite via id)."""
    res = data.get("results", []) if isinstance(data, dict) else []
    return [{"category": r.get("name", "?"), "value": i + 1, "unit": "id"}
            for i, r in enumerate(res[:15])] or None


def _dog_extract(data: Any) -> list[dict] | None:
    """Dog API : races de chiens (nombre de sous-races par race)."""
    races = data.get("message", {}) if isinstance(data, dict) else {}
    return [{"category": r, "value": len(sub), "unit": "sous-races"}
            for r, sub in races.items()][:15] or None


def _cat_extract(data: Any) -> list[dict] | None:
    """Cat API : races de chats (esperance de vie moyenne en annees)."""
    if not isinstance(data, list):
        return None
    out = []
    for c in data:
        if not isinstance(c, dict) or not c.get("name"):
            continue
        vies = c.get("life_span", "")
        try:
            annees = sum(float(x.strip()) for x in vies.split("-")) / 2
        except (TypeError, ValueError):
            continue
        out.append({"category": c["name"], "value": annees, "unit": "années"})
    return out[:15] or None


def _ip_extract(data: Any) -> list[dict] | None:
    """ip-api : geolocalisation d'une adresse IP."""
    if not isinstance(data, dict) or data.get("status") != "success":
        return None
    fields = {"pays": "country", "region": "regionName", "ville": "city",
              "code postal": "zip", "latitude": "lat", "longitude": "lon", "FAI": "isp"}
    return [{"category": fr, "value": str(data.get(en, "")), "unit": ""}
            for fr, en in fields.items() if data.get(en)]
