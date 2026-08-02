import re
from urllib.parse import urlparse

# Domaines officiels classes par fiabilite
SOURCES_OFFICIELLES = {
    "worldbank.org": {"nom": "Banque Mondiale", "score": 10, "type": "organisation_internationale"},
    "api.worldbank.org": {"nom": "Banque Mondiale API", "score": 10, "type": "api_officielle"},
    "imf.org": {"nom": "FMI", "score": 10, "type": "organisation_internationale"},
    "oecd.org": {"nom": "OCDE", "score": 10, "type": "organisation_internationale"},
    "un.org": {"nom": "ONU", "score": 10, "type": "organisation_internationale"},
    "who.int": {"nom": "OMS", "score": 10, "type": "organisation_internationale"},
    "unicef.org": {"nom": "UNICEF", "score": 10, "type": "organisation_internationale"},
    "unesco.org": {"nom": "UNESCO", "score": 10, "type": "organisation_internationale"},
    "fao.org": {"nom": "FAO", "score": 10, "type": "organisation_internationale"},
    "ilo.org": {"nom": "OIT", "score": 10, "type": "organisation_internationale"},
    "iea.org": {"nom": "AIE", "score": 10, "type": "organisation_internationale"},
    "nasa.gov": {"nom": "NASA", "score": 10, "type": "agence_gouvernementale"},
    "esa.int": {"nom": "ESA", "score": 10, "type": "agence_gouvernementale"},
    "ec.europa.eu": {"nom": "Commission Europeenne", "score": 10, "type": "institution"},
    "europa.eu": {"nom": "Union Europeenne", "score": 9, "type": "institution"},
    "data.gov": {"nom": "Data.gov", "score": 9, "type": "gouvernemental"},
    "restcountries.com": {"nom": "REST Countries API", "score": 8, "type": "api_officielle"},
    "open-meteo.com": {"nom": "Open-Meteo", "score": 8, "type": "api_meteo"},
    "api.spacexdata.com": {"nom": "SpaceX API", "score": 8, "type": "api_officielle"},
    "coingecko.com": {"nom": "CoinGecko", "score": 7, "type": "api_crypto"},
    "api.coingecko.com": {"nom": "CoinGecko API", "score": 7, "type": "api_crypto"},
    "coincap.io": {"nom": "CoinCap", "score": 7, "type": "api_crypto"},
    "api.coincap.io": {"nom": "CoinCap API", "score": 7, "type": "api_crypto"},
    "openlibrary.org": {"nom": "Open Library", "score": 7, "type": "bibliotheque"},
    "wikimedia.org": {"nom": "Wikimedia", "score": 7, "type": "api_officielle"},
}

SOURCES_MOYENNES = {
    "statista.com": {"nom": "Statista", "score": 6, "type": "base_donnees"},
    "kaggle.com": {"nom": "Kaggle", "score": 6, "type": "base_donnees"},
    "github.com": {"nom": "GitHub", "score": 7, "type": "plateforme"},
    "api.github.com": {"nom": "GitHub API", "score": 7, "type": "api_officielle"},
    "stackoverflow.com": {"nom": "Stack Overflow", "score": 7, "type": "plateforme"},
    "wikipedia.org": {"nom": "Wikipedia", "score": 5, "type": "encyclopedie"},
    "britannica.com": {"nom": "Britannica", "score": 6, "type": "encyclopedie"},
    "reuters.com": {"nom": "Reuters", "score": 7, "type": "agence_presse"},
    "bloomberg.com": {"nom": "Bloomberg", "score": 7, "type": "media_financier"},
    "ft.com": {"nom": "Financial Times", "score": 7, "type": "media_financier"},
    "economist.com": {"nom": "The Economist", "score": 7, "type": "media"},
    "nber.org": {"nom": "NBER", "score": 8, "type": "institut_recherche"},
    "pnas.org": {"nom": "PNAS", "score": 8, "type": "journal_scientifique"},
    "nature.com": {"nom": "Nature", "score": 8, "type": "journal_scientifique"},
    "science.org": {"nom": "Science", "score": 8, "type": "journal_scientifique"},
    "ourworldindata.org": {"nom": "Our World in Data", "score": 8, "type": "base_reconnue"},
    "insee.fr": {"nom": "INSEE", "score": 9, "type": "institut_statistique"},
    "ons.gov.uk": {"nom": "ONS", "score": 9, "type": "institut_statistique"},
    "census.gov": {"nom": "US Census Bureau", "score": 9, "type": "institut_statistique"},
    "bls.gov": {"nom": "Bureau of Labor Statistics", "score": 9, "type": "institut_statistique"},
    "jsonplaceholder.typicode.com": {"nom": "JSONPlaceholder", "score": 5, "type": "api_test"},
    "youtube.com": {"nom": "YouTube", "score": 7, "type": "plateforme"},
    "spotify.com": {"nom": "Spotify", "score": 7, "type": "plateforme"},
    "play.google.com": {"nom": "Google Play", "score": 7, "type": "plateforme"},
    "apps.apple.com": {"nom": "App Store", "score": 7, "type": "plateforme"},
    "chartmasters.org": {"nom": "ChartMasters", "score": 5, "type": "base_donnees"},
    "kworb.net": {"nom": "Kworb", "score": 5, "type": "base_donnees"},
}

SOURCES = {**SOURCES_OFFICIELLES, **SOURCES_MOYENNES}


def extraire_domaine(url):
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    except Exception:
        return ""


def evaluer_source(url):
    domaine = extraire_domaine(url)
    if not domaine:
        return 0, "inconnu", "URL invalide"

    # Match exact puis suffixe
    if domaine in SOURCES:
        info = SOURCES[domaine]
        return info["score"], info["type"], info["nom"]

    for key, info in SOURCES.items():
        if domaine.endswith("." + key):
            return info["score"], info["type"], info["nom"]

    if domaine.endswith(".gov"):
        return 7, "gouvernemental", domaine
    if domaine.endswith(".edu"):
        return 7, "academique", domaine
    if domaine.endswith(".org"):
        return 4, "organisation", domaine

    return 1, "source_non_verifiee", domaine


def filtrer_sources(sources, score_minimum=5):
    valides = []
    rejetees = []
    for src in sources:
        if isinstance(src, str):
            url = src
        elif isinstance(src, dict):
            url = src.get("url", src.get("name", ""))
        else:
            rejetees.append(str(src))
            continue
        score, stype, snom = evaluer_source(url)
        if score >= score_minimum:
            valides.append({"url": url, "score": score, "type": stype, "nom": snom})
        else:
            rejetees.append({"url": url, "score": score, "raison": f"Score {score}/10 trop faible"})
    return valides, rejetees


def verifier_coherence_donnees(data):
    if not isinstance(data, list):
        return True, None
    for item in data:
        if isinstance(item, dict) and "value" in item:
            val = item["value"]
            if not isinstance(val, (int, float)):
                continue
            if val < 0 and item.get("category", "") not in ["croissance", "inflation"]:
                return False, f"Valeur negative suspecte: {val}"
            if val > 1e15:
                return False, f"Valeur anormalement elevee: {val}"
    return True, None


def formatter_rapport(rapport):
    valides_str = "\n".join(
        f"  + {s['nom']} ({s['url']}) - Score: {s['score']}/10"
        for s in rapport["sources_valides"]
    ) if rapport["sources_valides"] else "  (aucune)"

    rejetees_str = "\n".join(
        f"  - {s['url']} - {s.get('raison', 'Rejetee')}"
        for s in rapport["sources_rejetees"]
    ) if rapport["sources_rejetees"] else "  (aucune)"

    return f"""Rapport qualite des sources :
- Score global : {rapport['score_global']}/10
- Sources valides : {rapport['nb_valides']}
- Sources rejetees : {rapport['nb_rejetees']}

Sources valides :
{valides_str}

Sources rejetees :
{rejetees_str}
"""
