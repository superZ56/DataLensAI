"""Scoring de fiabilite des sources par domaine, porté du modele initial."""
from urllib.parse import urlparse

# Domaines officiels / reconnus classes par fiabilite (0-10)
_SCORES: dict[str, tuple[float, str, str]] = {
    "worldbank.org": (10, "organisation_internationale", "Banque Mondiale"),
    "api.worldbank.org": (10, "api_officielle", "Banque Mondiale API"),
    "imf.org": (10, "organisation_internationale", "FMI"),
    "oecd.org": (10, "organisation_internationale", "OCDE"),
    "un.org": (10, "organisation_internationale", "ONU"),
    "who.int": (10, "organisation_internationale", "OMS"),
    "unicef.org": (10, "organisation_internationale", "UNICEF"),
    "unesco.org": (10, "organisation_internationale", "UNESCO"),
    "fao.org": (10, "organisation_internationale", "FAO"),
    "ilo.org": (10, "organisation_internationale", "OIT"),
    "iea.org": (10, "organisation_internationale", "AIE"),
    "nasa.gov": (10, "agence_gouvernementale", "NASA"),
    "power.larc.nasa.gov": (10, "agence_gouvernementale", "NASA POWER"),
    "esa.int": (10, "agence_gouvernementale", "ESA"),
    "eia.gov": (10, "agence_gouvernementale", "EIA"),
    "cdc.gov": (10, "agence_gouvernementale", "CDC"),
    "ec.europa.eu": (10, "institution", "Commission Europeenne"),
    "europa.eu": (9, "institution", "Union Europeenne"),
    "insee.fr": (9, "institut_statistique", "INSEE"),
    "ons.gov.uk": (9, "institut_statistique", "ONS"),
    "census.gov": (9, "institut_statistique", "US Census Bureau"),
    "bls.gov": (9, "institut_statistique", "Bureau of Labor Statistics"),
    "data.gov": (9, "gouvernemental", "Data.gov"),
    "open-meteo.com": (8, "api_meteo", "Open-Meteo"),
    "archive-api.open-meteo.com": (8, "api_meteo", "Open-Meteo Archive"),
    "api.spacexdata.com": (8, "api_officielle", "SpaceX API"),
    "restcountries.com": (8, "api_officielle", "REST Countries API"),
    "api.github.com": (8, "api_officielle", "GitHub API"),
    "github.com": (7, "plateforme", "GitHub"),
    "api.coingecko.com": (7, "api_crypto", "CoinGecko API"),
    "coingecko.com": (7, "api_crypto", "CoinGecko"),
    "api.coincap.io": (7, "api_crypto", "CoinCap API"),
    "api.stackexchange.com": (7, "api_officielle", "Stack Exchange API"),
    "openlibrary.org": (7, "bibliotheque", "Open Library"),
    "wikimedia.org": (7, "api_officielle", "Wikimedia"),
    "api.frankfurter.app": (7, "api_finance", "Frankfurter API"),
    "api.ecb.europa.eu": (9, "api_finance", "ECB API"),
    "api.thesportsdb.com": (6, "api_sport", "TheSportsDB"),
    "www.thesportsdb.com": (6, "api_sport", "TheSportsDB"),
    "ourworldindata.org": (8, "base_reconnue", "Our World in Data"),
    "raw.githubusercontent.com": (8, "depot_donnees", "GitHub Raw (OWID)"),
    "reuters.com": (7, "agence_presse", "Reuters"),
    "unwto.org": (10, "organisation_internationale", "UNWTO"),
    "statista.com": (6, "base_donnees", "Statista"),
    "tradingeconomics.com": (6, "base_donnees", "Trading Economics"),
    "statcounter.com": (7, "plateforme", "StatCounter"),
    "gs.statcounter.com": (7, "plateforme", "StatCounter"),
    "builtwith.com": (6, "plateforme", "BuiltWith"),
    "worldometers.info": (7, "base_donnees", "Worldometers"),
    "lequipe.fr": (7, "media", "L'Equipe"),
    "espn.com": (7, "media", "ESPN"),
    "fifa.com": (10, "federation", "FIFA"),
    "meteofrance.com": (9, "institut_statistique", "Meteo-France"),
    "wikipedia.org": (5, "encyclopedie", "Wikipedia"),
    "fr.wikipedia.org": (5, "encyclopedie", "Wikipedia"),
}

_OFFICIAL_SUFFIXES = (".gov", ".edu")


def extraire_domaine(url: str) -> str:
    try:
        domain = urlparse(url).netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    except Exception:
        return ""


def scorer_source(url: str) -> tuple[float, str, str]:
    """Retourne (score, type, nom) pour une URL."""
    domain = extraire_domaine(url)
    if not domain:
        return 0, "inconnu", "URL invalide"
    if domain in _SCORES:
        return _SCORES[domain]
    for key, value in _SCORES.items():
        if domain.endswith("." + key):
            return value
    if domain.endswith(_OFFICIAL_SUFFIXES):
        return 7, "officiel", domain
    if domain.endswith(".org"):
        return 4, "organisation", domain
    return 1, "source_non_verifiee", domain


def score_minimum_ok(url: str, minimum: float = 5.0) -> bool:
    return scorer_source(url)[0] >= minimum
