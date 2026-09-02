"""Constructeurs d'URL pour les APIs du catalogue.

Chaque API connue possede un builder (question -> URL). Une API inconnue
reutilise son URL de base telle quelle. C'est LE point d'extension :
ajouter une API = ajouter une entree de catalogue + un builder ici.
"""
import re
from urllib.parse import quote

from core.logging import log
from domain.models import Understanding

_CITIES = {
    "paris": (48.85, 2.35), "london": (51.51, -0.13), "new york": (40.71, -74.01),
    "tokyo": (35.68, 139.69), "berlin": (52.52, 13.41), "madrid": (40.42, -3.70),
    "rome": (41.90, 12.50), "moscou": (55.75, 37.61), "beijing": (39.90, 116.39),
    "pekin": (39.90, 116.39), "sydney": (-33.87, 151.21), "rio": (-22.91, -43.17),
    "dubai": (25.20, 55.27), "singapour": (1.35, 103.82), "mumbai": (19.08, 72.88),
    "toronto": (43.65, -79.38), "seoul": (37.57, 126.98), "istanbul": (41.01, 28.98),
    "cairo": (30.04, 31.24), "le caire": (30.04, 31.24), "mexico": (19.43, -99.13),
    "bangkok": (13.76, 100.50), "bruxelles": (50.85, 4.35), "geneve": (46.20, 6.14),
}

# Indicateur choisi depuis la QUESTION elle-meme (jamais les indicateurs du LLM).
# Les cles les plus specifiques (formules composees) doivent etre les plus longues
# pour gagner le tri par longueur : "densite de population" > "densite" > "population".
_WB_CODES = {
    "population": "SP.POP.TOTL", "pib": "NY.GDP.MKTP.CD", "gdp": "NY.GDP.MKTP.CD",
    "pib par habitant": "NY.GDP.PCAP.CD", "gdp per capita": "NY.GDP.PCAP.CD",
    "inflation": "FP.CPI.TOTL.ZG", "croissance": "NY.GDP.MKTP.KD.ZG", "growth": "NY.GDP.MKTP.KD.ZG",
    "chomage": "SL.UEM.TOTL.ZS", "unemployment": "SL.UEM.TOTL.ZS",
    "export": "NE.EXP.GNFS.CD", "import": "NE.IMP.GNFS.CD",
    "pauvrete": "SI.POV.DDAY", "poverty": "SI.POV.DDAY", "pauvre": "SI.POV.DDAY",
    "esperance de vie": "SP.DYN.LE00.IN", "life expectancy": "SP.DYN.LE00.IN",
    "natalite": "SP.DYN.CBRT.IN", "densite de population": "EN.POP.DNST",
    "densite": "EN.POP.DNST", "density": "EN.POP.DNST",
    "touriste": "ST.INT.ARVL", "arrivals": "ST.INT.ARVL", "arrivees": "ST.INT.ARVL",
    "scolarisation": "SE.SEC.ENRR", "enrollment": "SE.SEC.ENRR",
    "superficie": "AG.SRF.TOTL.K2", "area": "AG.SRF.TOTL.K2",
    "mortalite infantile": "SH.DYN.MORT", "infant mortality": "SH.DYN.MORT",
    "mortalite maternelle": "SH.STA.MMRT", "maternal mortality": "SH.STA.MMRT",
    "diabete": "SH.STA.DIAB.ZS", "diabetes": "SH.STA.DIAB.ZS",
    "obesite": "SH.STA.OBES.ZS", "obesity": "SH.STA.OBES.ZS",
    "electricite": "EG.USE.ELEC.KH.PC", "electricity": "EG.USE.ELEC.KH.PC",
    "energie renouvelable": "EG.FEC.RNEW.ZS", "renewable energy": "EG.FEC.RNEW.ZS",
    "energie": "EG.USE.PCAP.KG.OE", "energy": "EG.USE.PCAP.KG.OE",
    "telephone mobile": "IT.CEL.SETS.P2", "mobile phone": "IT.CEL.SETS.P2",
    "internet": "IT.NET.USER.ZS", "internet users": "IT.NET.USER.ZS",
    "tourisme": "ST.INT.ARVL", "visite": "ST.INT.ARVL", "visited": "ST.INT.ARVL",
    "riche": "NY.GDP.PCAP.CD", "richess": "NY.GDP.PCAP.CD",
    "peuple": "SP.POP.TOTL", "economie": "NY.GDP.MKTP.CD", "economies": "NY.GDP.MKTP.CD",
}


# La question cible-t-elle le monde entier ? Formes accentuees et non accentuees.
_WORLD_RE = re.compile(r"\b(monde|mondiale?|mondiaux|world|global|planete|planète|humanite|humanité)\b", re.IGNORECASE)


def veut_le_monde(u: Understanding) -> bool:
    """Vrai si la question parle du monde entier plutot que d'un pays ou d'une region."""
    texte = " ".join([u.intent] + list(u.indicators) + list(u.filters))
    return bool(_WORLD_RE.search(texte))


def build_url(base_url: str, u: Understanding) -> str | None:
    """Construit l'URL effective de l'API a partir de la comprehension."""
    try:
        if "api.worldbank.org" in base_url:
            return _wb_url(u)
        if "covid.ourworldindata.org" in base_url:
            return "https://covid.ourworldindata.org/data/owid-covid-data.json"
        if "api.github.com" in base_url:
            return _github_url(u)
        if "api.coingecko.com" in base_url:
            return "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=15&page=1"
        if "api.coincap.io" in base_url:
            return "https://api.coincap.io/v2/assets?limit=15"
        if "archive-api.open-meteo.com" in base_url:
            return _meteo_url(u, archive=True)
        if "air-quality-api.open-meteo.com" in base_url:
            return _airq_url(u)
        if "open-meteo.com" in base_url:
            return _meteo_url(u)
        if "api.spacexdata.com" in base_url:
            return "https://api.spacexdata.com/v5/launches/query"
        if "openlibrary.org" in base_url:
            return "https://openlibrary.org/subjects/popular.json?limit=15"
        if "api.stackexchange.com" in base_url:
            return "https://api.stackexchange.com/2.3/tags?order=desc&sort=popular&site=stackoverflow&pagesize=15"
        if "api.frankfurter.app" in base_url:
            return "https://api.frankfurter.app/latest?from=EUR"
        if "api.blockchain.info" in base_url:
            return _blockchain_url(u)
        if "api.ecb.europa.eu" in base_url:
            return "https://api.ecb.europa.eu/v1/exchange-rates?currency=EUR&format=jsondata"
        if "thesportsdb.com" in base_url:
            return "https://www.thesportsdb.com/api/v1/json/3/leagues.php"
        if "wikimedia.org" in base_url:
            return _wiki_url(u)
        if "power.larc.nasa.gov" in base_url:
            return _nasa_power_url(u)
        if "earthquake.usgs.gov" in base_url:
            return "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&limit=15&orderby=magnitude"
        if "eurostat" in base_url:
            return _eurostat_url(u)
        if "openfoodfacts.org" in base_url:
            return _off_url(u)
        if "pokeapi.co" in base_url:
            return "https://pokeapi.co/api/v2/pokemon?limit=15"
        if "dog.ceo" in base_url:
            return "https://dog.ceo/api/breeds/list/all"
        if "thecatapi.com" in base_url:
            return "https://api.thecatapi.com/v1/breeds"
        if "ip-api.com" in base_url:
            return "http://ip-api.com/json/8.8.8.8"
        return base_url
    except Exception as e:
        log.warning(f"build_url: {e}")
        return base_url


def _wb_url(u: Understanding) -> str | None:
    # On part de la QUESTION (u.intent), pas des "indicators" du LLM qui peuvent
    # contenir des metriques hors sujet (ex: "population" pour une question sur
    # la puissance). Pas de mot-cle en rapport -> la World Bank n'est pas utilisee.
    texte = u.intent.lower()
    # Les indicateurs les plus specifiques ('densite de population') avant les generiques ('population')
    code = next((v for k, v in sorted(_WB_CODES.items(), key=lambda kv: len(kv[0]), reverse=True) if k in texte), None)
    if not code:
        return None
    if u.countries:
        pays = ";".join(u.countries)
    elif veut_le_monde(u):
        # Question mondiale sans pays : l'agregat WLD est la donnee correcte.
        # country/all renverrait des centaines d'entites tronquees a per_page.
        pays = "WLD"
    else:
        pays = "all"
    date = _plage_annees(u) or "2022"
    return f"https://api.worldbank.org/v2/country/{pays}/indicator/{code}?format=json&per_page=200&date={date}"


def _plage_annees(u: Understanding) -> str | None:
    annees = sorted(set(u.years))
    if len(annees) >= 2:
        return f"{annees[0]}:{annees[-1]}"
    if annees:
        # Une seule annee + formulation temporelle ("depuis 2010") -> etendre
        # la plage jusqu'aux dernieres donnees disponibles.
        intent = (u.intent + " " + " ".join(u.indicators)).lower()
        if re.search(r"\b(depuis|a partir de|entre|evolution|historique)\b", intent):
            from datetime import datetime
            return f"{annees[0]}:{datetime.now().year - 1}"
        return str(annees[0])
    return None


def _blockchain_url(u: Understanding) -> str:
    """Blockchain.com : prix du bitcoin. Plage de dates si des annees sont connues."""
    from datetime import datetime, timezone

    if u.years:
        debut = datetime(min(u.years), 1, 1, tzinfo=timezone.utc)
        fin = datetime(max(u.years) + 1, 1, 1, tzinfo=timezone.utc)
        start, end = int(debut.timestamp()), int(fin.timestamp())
        return f"https://api.blockchain.info/charts/market-price?start={start}&end={end}&format=json"
    # Pas d'annee : derniers 30 jours (recent et rapide), ordre chronologique
    return "https://api.blockchain.info/charts/market-price?timespan=30days&format=json"


def _github_url(u: Understanding) -> str:
    termes = " ".join(u.search_keywords[:4]).strip()
    if termes:
        q = quote(f'"{termes}" in:name,description,topics')
    else:
        q = "stars:>100"
    return f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=15"


def _meteo_url(u: Understanding, archive: bool = False) -> str:
    lat, lon = _find_city(u)
    host = "https://archive-api.open-meteo.com/v1/archive" if archive else "https://api.open-meteo.com/v1/forecast"
    params = "daily=temperature_2m_max,temperature_2m_min,precipitation_sum" if archive else "hourly=temperature_2m,precipitation,wind_speed_10m&forecast_days=3"
    return f"{host}?latitude={lat}&longitude={lon}&{params}&timezone=auto"


def _wiki_url(u: Understanding) -> str:
    from datetime import datetime, timedelta

    premier = datetime.now().replace(day=1) - timedelta(days=1)
    langue = "fr" if u.language == "fr" else "en"
    return f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/{langue}.wikipedia.org/all-access/{premier.year}/{premier.month:02d}/all-days"


def _find_city(u: Understanding) -> tuple[float, float]:
    texte = (u.intent + " " + " ".join(u.categories)).lower()
    for ville, (lat, lon) in _CITIES.items():
        if ville in texte:
            return lat, lon
    return 48.85, 2.35  # Paris par defaut


def _nasa_power_url(u: Understanding) -> str:
    """NASA POWER : temperature et precipitations d'une ville sur les 10 derniers jours."""
    from datetime import datetime, timedelta
    lat, lon = _find_city(u)
    fin = datetime.now() - timedelta(days=1)
    debut = fin - timedelta(days=10)
    return (f"https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,PRECTOTCORR"
            f"&community=RE&longitude={lon}&latitude={lat}"
            f"&start={debut:%Y%m%d}&end={fin:%Y%m%d}&format=JSON")


def _airq_url(u: Understanding) -> str:
    """Open-Meteo Air Quality : polluants horaires d'une ville (dernieres 48h)."""
    lat, lon = _find_city(u)
    return (f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}"
            f"&longitude={lon}&hourly=pm10,pm2_5&forecast_days=2")


def _eurostat_url(u: Understanding) -> str:
    """Eurostat : population par pays EU (demo_pjan, age total), derniere annee disponible."""
    from datetime import datetime
    annee = max(u.years) if u.years else datetime.now().year - 1
    return (f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan"
            f"?format=JSON&lang=fr&time={annee}&age=TOTAL&sex=T")


def _off_url(u: Understanding) -> str:
    """Open Food Facts : produits correspondant a un aliment."""
    terme = quote(" ".join(u.search_keywords[:2]).strip() or "nutella")
    return f"https://world.openfoodfacts.org/cgi/search.pl?search_terms={terme}&json=1&page_size=15"
