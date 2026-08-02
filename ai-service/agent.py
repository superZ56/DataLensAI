import json
import re
import time
from datetime import datetime, timedelta
from config import load_environment, today
from prompts_loader import load_prompt
from utils import extract_json, validate_schema, request_correction, log
from web_tools import web_search, fetch_json, fetch_page, extract_table
from sources import verifier_coherence_donnees, filtrer_sources

client, MODEL_PARAMS = load_environment()
SYSTEM_PROMPT = load_prompt("datalens_system.txt")
CLARIFY_PROMPT = load_prompt("clarify_metric.txt")


def cls(question):
    prompt = CLARIFY_PROMPT.replace("{question}", question)
    try:
        r = client.chat.completions.create(model=MODEL_PARAMS["model"], messages=[{"role": "user", "content": prompt}], temperature=0.0, max_tokens=100)
        txt = r.choices[0].message.content.strip()
        return re.sub(r"<think>.*?</think>", "", txt, flags=re.DOTALL).strip()
    except Exception as e:
        log.error(f"clarify: {e}")
        return ""


# ─── API Registry ───────────────────────────────────────────────────────────
# Chaque API a:
#   name:        identifiant
#   keywords:    mots-clefs pour la detection
#   patterns:    regex supplementaires (optionnel)
#   priority:    ordre de priorite (plus bas = essaye en premier)
#   match_url:   detecte si une URL de resultat web correspond
#   build:       construit l URL de l API a partir de la question
#   extract:     convertit la reponse JSON en [{"category":..., "value":...}]

API_REGISTRY = [
    {
        "name": "worldbank",
        "keywords": ["population", "pays", "country", "pib", "gdp", "economy", "inflation", "croissance", "poverty", "pauvrete", "chomage", "unemployment", "export", "import", "trade", "commerce", "capitale", "capital", "superficie", "area", "density", "densite"],
        "patterns": [r"\b(gdp|pib|inflation|population|unemployment|chomage|growth|croissance)\b"],
        "priority": 1,
        "match_url": lambda u: "api.worldbank.org" in u,
        "build": lambda q, m: _wb_url(q, m),
        "extract": lambda d: _wb_extract(d)
    },
    {
        "name": "github",
        "keywords": ["github", "repo", "star", "code", "open source", "pull request", "commit", "contribution", "developer"],
        "patterns": [r"\b(github|repo|stars|depot)\b"],
        "priority": 2,
        "match_url": lambda u: "api.github.com" in u,
        "build": lambda q, m: "https://api.github.com/search/repositories?q=stars:>100&sort=stars&order=desc",
        "extract": lambda d: [{"category": i["full_name"], "value": i["stargazers_count"]} for i in d.get("items", [])[:15] if i.get("stargazers_count")]
    },
    {
        "name": "coingecko",
        "keywords": ["crypto", "bitcoin", "ethereum", "coin", "token", "blockchain", "cryptomonnaie", "altcoin", "defi", "nft"],
        "patterns": [r"\b(bitcoin|ethereum|crypto|blockchain)\b"],
        "priority": 4,
        "match_url": lambda u: "api.coingecko.com" in u,
        "build": lambda q, m: "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=15&page=1",
        "extract": lambda d: [{"category": i["name"], "value": i["market_cap"]} for i in (d if isinstance(d, list) else [])[:15] if i.get("market_cap")]
    },
    {
        "name": "coincap",
        "keywords": ["crypto", "bitcoin", "ethereum", "coin", "token", "cryptomonnaie"],
        "patterns": [r"\b(bitcoin|ethereum|altcoin)\b"],
        "priority": 5,
        "match_url": lambda u: "api.coincap.io" in u,
        "build": lambda q, m: "https://api.coincap.io/v2/assets?limit=15",
        "extract": lambda d: [{"category": i["name"], "value": float(i["marketCapUsd"])} for i in (d.get("data", []) if isinstance(d, dict) else [])[:15] if i.get("marketCapUsd")]
    },
    {
        "name": "wikipedia",
        "keywords": ["wikipedia", "article", "page", "views", "popularite", "consultation"],
        "patterns": [],
        "priority": 6,
        "match_url": lambda u: "wikimedia.org" in u,
        "build": lambda q, m: _wiki_url(q, m),
        "extract": lambda d: _wiki_extract(d)
    },
    {
        "name": "spacex",
        "keywords": ["spacex", "rocket", "fuse", "space", "launch", "lanc", "satellite", "astronaute", "nasa"],
        "patterns": [r"\b(spacex|rocket|launch|fusee)\b"],
        "priority": 7,
        "match_url": lambda u: "api.spacexdata.com" in u or "spacexdata.com" in u,
        "build": lambda q, m: "https://api.spacexdata.com/v5/launches/query",
        "extract": lambda d: _spacex_extract(d)
    },
    {
        "name": "openlibrary",
        "keywords": ["book", "livre", "author", "auteur", "bibliotheque", "library", "reading", "lecture"],
        "patterns": [r"\b(book|livre|author|auteur|bibliotheque)\b"],
        "priority": 8,
        "match_url": lambda u: "openlibrary.org" in u,
        "build": lambda q, m: "https://openlibrary.org/subjects/popular.json?limit=15",
        "extract": lambda d: _ol_extract(d)
    },
    {
        "name": "openmeteo",
        "keywords": ["weather", "meteo", "temperature", "climate", "pluie", "tempete", "precipitation", "vent", "wind", "humidite", "humidity"],
        "patterns": [r"\b(weather|meteo|temperature|climat|pluie)\b"],
        "priority": 9,
        "match_url": lambda u: "open-meteo.com" in u,
        "build": lambda q, m: _meteo_url(q, m),
        "extract": lambda d: _meteo_extract(d)
    },
]


# ─── Open-Meteo (ameliore avec geocoding) ───────────────────────────────────

_KNOWN_COUNTRIES = {"france":"FR","allemagne":"DE","royaume-uni":"GB","etats-unis":"US","chine":"CN","bresil":"BR","inde":"IN","australie":"AU","russie":"RU","mexique":"MX","italie":"IT","espagne":"ES","pays-bas":"NL","suisse":"CH","suede":"SE","norvege":"NO","belgique":"BE","japon":"JP","canada":"CA","coree":"KR","argentine":"AR","egypte":"EG","afrique du sud":"ZA","allemagne":"DE","autriche":"AT","portugal":"PT","pologne":"PL","grece":"GR","tcheque":"CZ","hongrie":"HU","roumanie":"RO","ukraine":"UA","turquie":"TR","israel":"IL","arabie":"SA","emirats":"AE","qatar":"QA","singapour":"SG","coree":"KR","thailande":"TH","vietnam":"VN","indonesie":"ID","malaisie":"MY","philippines":"PH","pakistan":"PK","bangladesh":"BD","egypte":"EG","nigeria":"NG","kenya":"KE","ghana":"GH","maroc":"MA","tunisie":"TN","algerie":"DZ","senegal":"SN","cameroun":"CM","cote d ivoire":"CI"}


# Alias supplementaires non couverts par _KNOWN_COUNTRIES (USA notamment)
_ALIASES_PAYS = {**_KNOWN_COUNTRIES,
                 "usa": "US", "us": "US", "united states": "US",
                 "etats unis": "US", "royaume uni": "GB", "pays bas": "NL"}


def _pays_dans_question(question):
    """Retourne la liste des codes ISO2 des pays mentionnes dans la question"""
    q = " " + question.lower().replace("-", " ").replace("_", " ") + " "
    codes = []
    for nom, code in _ALIASES_PAYS.items():
        nomn = " " + nom.replace("-", " ").replace("_", " ") + " "
        if nomn in q and code not in codes:
            codes.append(code)
    return codes


def _plage_annees(question):
    """Detecte une plage ou une annee dans la question, format World Bank (2000:2026)"""
    annees = [int(a) for a in re.findall(r"\b(19\d{2}|20\d{2})\b", question)]
    annees = sorted(set(a for a in annees if 1960 <= a <= 2035))
    if len(annees) >= 2:
        return f"{annees[0]}:{annees[-1]}"
    if annees:
        return str(annees[0])
    return None


def _wb_url(question, metric):
    m = question.lower() + " " + (metric or "").lower()
    codes = {
        "population": "SP.POP.TOTL", "pib": "NY.GDP.MKTP.CD", "gdp": "NY.GDP.MKTP.CD",
        "inflation": "FP.CPI.TOTL.ZG", "croissance": "NY.GDP.MKTP.KD.ZG",
        "chomage": "SL.UEM.TOTL.ZS", "unemployment": "SL.UEM.TOTL.ZS",
        "export": "NE.EXP.GNFS.CD", "import": "NE.IMP.GNFS.CD",
        "poverty": "SI.POV.DDAY", "pauvrete": "SI.POV.DDAY"
    }
    for k, v in codes.items():
        if k in m:
            pays = _pays_dans_question(question)
            date = _plage_annees(question) or "2022"
            if pays:
                return f"https://api.worldbank.org/v2/country/{';'.join(pays)}/indicator/{v}?format=json&per_page=200&date={date}"
            return f"https://api.worldbank.org/v2/country/all/indicator/{v}?format=json&per_page=100&date={date}"
    return None


def _wb_extract(data):
    """Convertit la reponse World Bank en items.

    - Plusieurs annees par pays -> serie temporelle: {"category": annee, "Pays": valeur}
    - Une seule annee -> une valeur par pays: {"category": pays, "value": valeur}
    """
    if not isinstance(data, list) or len(data) < 2:
        return None
    entries = data[1] if isinstance(data[1], list) else []
    if not entries:
        return None

    par_pays = {}
    for e in entries:
        if not e.get("value"):
            continue
        cid = e.get("country", {}).get("id", "")
        if not re.match(r"^[A-Z]{2}$", cid):
            continue
        nom = e.get("country", {}).get("value", "")
        annee = str(e.get("date", ""))
        if nom and annee:
            par_pays.setdefault(nom, {})[annee] = e["value"]

    # Serie temporelle : une ligne par annee, chaque pays devient une colonne
    if any(len(v) > 1 for v in par_pays.values()):
        annees = sorted({a for v in par_pays.values() for a in v})
        items = [{"category": a, **{nom: serie[a] for nom, serie in par_pays.items() if a in serie}}
                 for a in annees]
        return items if len(items) >= 2 else None

    # Une seule annee : une valeur par pays
    items = [{"category": nom, "value": serie[next(iter(serie))]}
             for nom, serie in par_pays.items()]
    return items[:15] if items else None


# ─── Open-Meteo (ameliore avec geocoding) ───────────────────────────────────

_CITIES = {
    "paris": (48.85, 2.35), "london": (51.51, -0.13), "new york": (40.71, -74.01),
    "tokyo": (35.68, 139.69), "berlin": (52.52, 13.41), "moscow": (55.76, 37.62),
    "beijing": (39.90, 116.41), "sydney": (-33.87, 151.21), "rio": (-22.91, -43.17),
    "dubai": (25.20, 55.27), "singapore": (1.35, 103.82), "mumbai": (19.08, 72.88),
    "toronto": (43.65, -79.38), "seoul": (37.57, 126.98), "madrid": (40.42, -3.70),
    "rome": (41.90, 12.50), "istanbul": (41.01, 28.98), "cairo": (30.04, 31.24),
    "mexico": (19.43, -99.13), "bangkok": (13.76, 100.50)
}


def _meteo_url(question, metric):
    q = question.lower()
    for city, (lat, lon) in _CITIES.items():
        if city in q:
            return f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=temperature_2m,precipitation,wind_speed_10m&forecast_days=3"
    return f"https://api.open-meteo.com/v1/forecast?latitude=48.85&longitude=2.35&hourly=temperature_2m,precipitation,wind_speed_10m&forecast_days=3"


def _meteo_extract(data):
    if not isinstance(data, dict):
        return None
    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    temps = hourly.get("temperature_2m", [])
    if times and temps:
        items = []
        for t, v in zip(times, temps):
            day = t.split("T")[0]
            hour = t.split("T")[1][:5]
            items.append({"category": f"{day} {hour}", "value": v})
        step = max(1, len(items) // 12)
        return items[::step][:15]
    return None


# ─── Wikipedia Pageviews ────────────────────────────────────────────────────

def _dernier_mois():
    """Retourne (annee, mois) du mois precedent, donnees Wikipedia toujours completes"""
    premier = datetime.now().replace(day=1) - timedelta(days=1)
    return premier.year, premier.month


def _wiki_url(question, metric):
    m = (question + " " + (metric or "")).lower()
    if not any(k in m for k in ["wikipedia", "article", "page", "populaire"]):
        return None
    langue = "fr" if any(w in m for w in [" les ", " des ", " la ", " plus "]) else "en"
    annee, mois = _dernier_mois()
    return f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/{langue}.wikipedia.org/all-access/{annee}/{mois:02d}/all-days"


def _wiki_extract(data):
    if not isinstance(data, dict) or not data.get("items"):
        return None
    articles = data["items"][0].get("articles", [])
    items = []
    for a in articles[:15]:
        titre = a.get("article", "").replace("_", " ")
        vues = a.get("views", 0)
        if titre and vues:
            items.append({"category": titre, "value": vues})
    return items if items else None


# ─── SpaceX ─────────────────────────────────────────────────────────────────

def _spacex_extract(data):
    docs = data.get("docs", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
    items = []
    for l in docs[:15]:
        name = l.get("name", "?")
        items.append({"category": name, "value": 1})
    return items if items else None


# ─── OpenLibrary ────────────────────────────────────────────────────────────

def _ol_extract(data):
    works = data.get("works", []) if isinstance(data, dict) else []
    items = []
    for w in works[:15]:
        title = w.get("title", "?")
        count = w.get("edition_count", 0)
        items.append({"category": title, "value": count})
    return items if items else None


# ─── Detection par scoring ──────────────────────────────────────────────────

def _score_api(api, question, metric, results_urls):
    texte = (question + " " + (metric or "")).lower()
    score = 0

    for u in results_urls:
        if api["match_url"](u):
            score += 50

    for kw in api["keywords"]:
        # Frontieres de mot: "vent" ne doit pas matcher "vente", "crypto" ni "cryptomonnaie"
        if re.search(rf"\b{re.escape(kw)}\b", texte):
            score += 10

    if "patterns" in api:
        for p in api["patterns"]:
            if re.search(p, texte):
                score += 5

    if score > 0:
        score -= api.get("priority", 10)

    return score


def _detect_api(question, metric, results):
    texte = (question + " " + (metric or "")).lower()
    urls = {r["url"] for r in (results or []) if r.get("url") and "captcha" not in r.get("url", "")}

    best_api = None
    best_url = None
    best_score = -1

    for api in API_REGISTRY:
        score = _score_api(api, question, metric, urls)
        if score > best_score:
            best_score = score
            best_api = api
            best_url = next((u for u in urls if api["match_url"](u)), None)
            if not best_url:
                best_url = api["build"](question, metric)

    if best_api and best_score > 0:
        return best_api, best_url

    if results and any(r.get("url") for r in results[:3]):
        return {"name": "generic", "priority": 99, "keywords": [], "patterns": [], "match_url": lambda u: False, "build": lambda q, m: None, "extract": lambda d: d if isinstance(d, list) else None}, None

    return None, None


# ─── Collecte ───────────────────────────────────────────────────────────────

def _fetch_deep(results, max_pages=3, priorite=None):
    """Charge le texte et les tableaux des pages les plus prometteuses"""
    urls_a_charger = []
    if priorite:
        urls_a_charger.append(priorite)
    for r in (results or []):
        url = r.get("url", "")
        if url and url not in urls_a_charger and "captcha" not in url:
            urls_a_charger.append(url)
        if len(urls_a_charger) >= max_pages:
            break

    extraits = []
    for url in urls_a_charger:
        titre = url
        for r in (results or []):
            if r.get("url") == url:
                titre = r.get("title", url)
                break
        try:
            texte = fetch_page(url)
            if isinstance(texte, str) and texte and not texte.startswith("Erreur"):
                extraits.append({"url": url, "title": titre, "text": texte})
        except Exception as e:
            log.warning(f"fetch_page: {e}")
        if "wikipedia.org" in url:
            try:
                tables = extract_table(url)
                if isinstance(tables, list) and tables:
                    extraits.append({"url": url, "title": titre, "tables": tables})
            except Exception as e:
                log.warning(f"extract_table: {e}")
    return extraits


def collect_data(question, metric):
    contexte = f"{question} {metric}"[:200]
    log.info("Recherche web...")
    try:
        results = web_search(query=contexte)
    except Exception as e:
        log.warning(f"web_search: {e}")
        results = []

    results = (results or [])[:5] if isinstance(results, list) else []
    sources = [r["url"] for r in results if r.get("url") and "captcha" not in r.get("url", "")]
    api_info, api_url = _detect_api(question, metric, results)

    api_data = None
    if api_info and api_url:
        sources.insert(0, api_url)
        log.info(f"API detectee: {api_info['name']} -> {api_url[:100]}")
        # Plusieurs tentatives : les timeouts reseau sont frequents et transitoires
        for tentative in range(3):
            try:
                raw = fetch_json(api_url)
                api_data = api_info["extract"](raw)
                if api_data:
                    log.info(f"API OK: {len(api_data)} items")
                    break
            except Exception as e:
                log.warning(f"API error (tentative {tentative + 1}/3): {e}")
            if tentative < 2:
                time.sleep(3 * (tentative + 1))

    uniques, vus = [], set()
    for u in sources:
        if u not in vus:
            vus.add(u)
            uniques.append(u)
    sources = uniques

    web_content = []
    if not api_data:
        log.info("Lecture des pages...")
        web_content = _fetch_deep(results, priorite=api_url)

    return api_data, sources, web_content, api_url


def _resumer_texte(texte, max_chars=1500):
    """Garde en priorite les lignes contenant des chiffres (donnees utiles)"""
    lignes = texte.split("\n")
    numeriques = [l for l in lignes if re.search(r"\d", l)]
    autres = [l for l in lignes if not re.search(r"\d", l)]
    resultat, taille = [], 0
    for l in numeriques + autres:
        if taille + len(l) + 1 > max_chars:
            break
        resultat.append(l)
        taille += len(l) + 1
    return "\n".join(resultat)


def _valeurs_suspectes(valeurs):
    """Vrai si les valeurs semblent inventees: suite geometrique /10 ou rangs parfaits"""
    if len(valeurs) < 3:
        return False
    paire_geometrique = 0
    for a, b in zip(valeurs, valeurs[1:]):
        if a > 1000 and b > 0 and abs(b - a / 10) <= 1:
            paire_geometrique += 1
    if paire_geometrique >= 2:
        return True
    rangs_asc = list(range(1, len(valeurs) + 1))
    rangs_desc = list(range(len(valeurs), 0, -1))
    return valeurs == rangs_asc or valeurs == rangs_desc


def build_data_context(api_data, sources, web_content):
    if api_data and isinstance(api_data, list):
        lignes = []
        for i in api_data[:10]:
            if "value" in i:
                lignes.append(f"  - {i.get('category', '?')}: {i.get('value')}")
            else:
                colonnes = ", ".join(f"{k}={v}" for k, v in i.items() if k != "category")
                lignes.append(f"  - {i.get('category', '?')}: {colonnes}")
        return "Donnees API exactes (estimated=false, utilise-les telles quelles):\n" + "\n".join(lignes)

    if web_content:
        parties = []
        for page in web_content:
            parties.append(f"### Source: {page['title']} ({page['url']})")
            if page.get("text"):
                parties.append(_resumer_texte(page["text"], 800))
            for table in page.get("tables", []):
                parties.append("TABLEAU [" + " | ".join(table.get("entetes", [])) + "]")
                for row in table.get("data", [])[:5]:
                    cellules = [f"{k}={str(v)[:40]}" for k, v in list(row.items())[:6]]
                    parties.append("  " + " ; ".join(cellules)[:300])
        contenu = "\n".join(parties)[:3000]
        conseil = ("Attention aux unites: 'M'/'millions' = 1000000, 'B'/'Md'/'milliards' = 1000000000. "
                   "Une colonne de classement (1er, 2e...) n'est PAS une valeur de metrique.")
        return "Contenu web reel (extrais UNIQUEMENT les valeurs EXACTES presentes, en priorite depuis les TABLEAUX):\n" + conseil + "\n" + contenu

    return "ESTIMATION : aucune source fiable. Genere des valeurs vraisemblables. estimated=true."


def _valider_estimation(donnees):
    """Verifie que le JSON d'estimation est exploitable par le frontend"""
    valide, raison = validate_schema(donnees, min_items=2)
    if not valide:
        return False, raison
    if not donnees.get("data"):
        return False, "Le champ 'data' est vide"
    return True, None


def _generer_estimation(question, metric, history, sources):
    """Repli honnete : extraction impossible, on estime en le signalant clairement"""
    log.warning("Repli sur estimation")
    data_context = "ESTIMATION : aucune donnee verifiable. Genere des valeurs vraisemblables, mets estimated=true."
    messages = [{"role": "system", "content": f"{SYSTEM_PROMPT}\n\nDate du jour : {today()}"}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": f"Question: {question}\n\n{data_context}\n\nSources: {json.dumps(sources[:8], ensure_ascii=False)}\n\nGenere le JSON."})
    try:
        r = client.chat.completions.create(model=MODEL_PARAMS["model"], messages=messages, temperature=MODEL_PARAMS["temperature"], max_tokens=MODEL_PARAMS["max_tokens"])
        donnees = extract_json(r.choices[0].message.content)
        valide, _ = _valider_estimation(donnees) if donnees else (False, None)
        if not valide:
            return {"error": "Impossible de generer des donnees pour ce sujet."}
        donnees["estimated"] = True
        donnees["warning"] = "Donnees non verifiables : aucune source fiable trouvee. Valeurs estimees."
        log.info("OK (estimation honnete)")
        return donnees
    except Exception as e:
        return {"error": f"Erreur API: {str(e)}"}


def _construire_reponse_api(metric, api_url, api_data, sources, llm=None):
    """Reponse API deterministe, enrichie par le titre/description du LLM si dispo.

    Le chemin API doit toujours reussir : les donnees viennent de l API,
    le LLM ne fournit qu'un titre plus agreable.
    """
    llm = llm or {}
    serie = bool(api_data) and any("value" not in i for i in api_data)
    donnees = {
        "title": llm.get("title") or f"{metric or 'Donnees'} - source officielle",
        "description": llm.get("description") or "Donnees issues d'une API officielle.",
        "metric": llm.get("metric") or metric or "Valeur",
        "chart_type": "line" if serie else (llm.get("chart_type") or "bar"),
        "sources": llm.get("sources") or [api_url],
        "estimated": False,
        "data": api_data,
    }
    valides, rejetees = filtrer_sources(donnees["sources"])
    note = round(sum(s["score"] for s in valides) / len(valides), 1) if valides else 0
    donnees["rapport_sources"] = {"score_global": note, "sources_valides": len(valides), "sources_rejetees": len(rejetees)}
    log.info(f"OK (API, {len(api_data)} items, {note}/10)")
    return donnees


# ─── Point d entree ─────────────────────────────────────────────────────────

def ask_datalens(question, history=None):
    metric = cls(question)
    log.info(f"Metrique: {metric}")

    api_data, sources, web_content, api_url = collect_data(question, metric)
    has_api = bool(api_data and isinstance(api_data, list) and len(api_data) > 0)
    has_web = bool(web_content)
    estimation_mode = not has_api and not has_web

    data_context = build_data_context(api_data, sources, web_content)

    messages = [{"role": "system", "content": f"{SYSTEM_PROMPT}\n\nDate du jour : {today()}"}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": f"Question: {question}\n\n{data_context}\n\nSources: {json.dumps(sources[:8], ensure_ascii=False)}\n\nGenere le JSON."})

    for iteration in range(3):
        log.info(f"LLM iteration {iteration + 1}/3")
        try:
            r = client.chat.completions.create(model=MODEL_PARAMS["model"], messages=messages, temperature=MODEL_PARAMS["temperature"], max_tokens=MODEL_PARAMS["max_tokens"])
        except Exception as e:
            log.error(f"LLM: {e}")
            return {"error": f"Erreur API: {str(e)}"}

        donnees = extract_json(r.choices[0].message.content)
        if not donnees:
            # Le chemin API ne retente pas : reponse deterministe directe
            if has_api:
                return _construire_reponse_api(metric, api_url, api_data, sources)
            if estimation_mode:
                if iteration < 2:
                    messages.append(request_correction("Reponds UNIQUEMENT avec le JSON."))
                    continue
                return {"error": "Impossible de generer des donnees pour ce sujet."}
            messages.append(request_correction("Reponds UNIQUEMENT avec le JSON."))
            continue

        if estimation_mode:
            valide, raison = _valider_estimation(donnees)
            if not valide:
                log.warning(f"Estimation invalide: {raison}")
                if iteration < 2:
                    messages.append(request_correction(raison))
                    continue
                return {"error": "Impossible de generer des donnees valides pour ce sujet."}
            donnees["estimated"] = True
            donnees["warning"] = "Donnees non verifiables : aucune source fiable trouvee. Valeurs estimees."
            log.info("OK (estimation)")
            return donnees

        if has_api:
            return _construire_reponse_api(metric, api_url, api_data, sources, donnees)

        if has_web and (not donnees.get("data") or donnees.get("estimated") is True):
            log.info("Rien d'extractible, repli estimation")
            return _generer_estimation(question, metric, history, sources)

        if has_web:
            valeurs = [i.get("value") for i in donnees.get("data", [])]
            if len(valeurs) > 1 and len(set(valeurs)) == 1:
                log.warning("Valeurs identiques suspectes, repli estimation")
                return _generer_estimation(question, metric, history, sources)
            if _valeurs_suspectes(valeurs):
                log.warning("Valeurs suspectes (rang ou suite inventee), repli estimation")
                return _generer_estimation(question, metric, history, sources)

        valide, raison = validate_schema(donnees, min_items=2 if has_web else 5)
        if not valide:
            log.warning(f"Schema: {raison}")
            messages.append(request_correction(raison))
            continue

        coh, rc = verifier_coherence_donnees(donnees.get("data", []))
        if not coh:
            log.warning(f"Coherence: {rc}")
            messages.append(request_correction(rc))
            continue

        if has_web:
            donnees["data"] = donnees["data"][:10]
            urls_lues = [p["url"] for p in web_content]
            for u in urls_lues:
                if u not in donnees.get("sources", []):
                    donnees["sources"] = list(donnees.get("sources", [])) + [u]
            valides, rejetees = filtrer_sources(donnees.get("sources", []))
            note = round(sum(s["score"] for s in valides) / len(valides), 1) if valides else 0
            donnees["rapport_sources"] = {"score_global": note, "sources_valides": len(valides), "sources_rejetees": len(rejetees)}
            log.info(f"OK (extraction web, {note}/10, {len(donnees.get('sources', []))} sources)")
            return donnees

        if donnees.get("sources"):
            valides, rejetees = filtrer_sources(donnees["sources"])
            if valides:
                note = round(sum(s["score"] for s in valides) / len(valides), 1)
                donnees["rapport_sources"] = {"score_global": note, "sources_valides": len(valides)}
                log.info(f"OK ({note}/10, {len(valides)} sources)")
                return donnees

        log.warning("Aucune source fiable")
        messages.append(request_correction("Ajoute une source officielle."))

    if has_web:
        return _generer_estimation(question, metric, history, sources)
    return {"error": "Echec apres 3 iterations"}
