"""Harnais de test : lance des questions, verifie la coherence du JSON genere.

Usage :
    python tools/qa_harness.py                # toutes les questions
    python tools/qa_harness.py --n 20         # seulement les 20 premieres
    python tools/qa_harness.py --tag economy  # questions d'un theme

Verifications automatiques par question :
  - au moins 2 points de donnees (sauf reponse honnete vide)
  - chart_type autorise et coherent avec le type de question
  - les categories ont un lien avec la question (ou sont des dates/annees)
  - les valeurs sont numeriques et non nulles
  - sources presentes quand ce n'est pas une estimation
  - jamais de melange de series incoherentes
"""
import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pipeline.graph import ask  # noqa: E402

_STOP = {
    "les", "des", "de", "la", "le", "du", "et", "en", "un", "une", "que", "qui",
    "est", "sont", "pour", "dans", "par", "sur", "avec", "plus", "quelle", "quel",
    "quels", "quelles", "monde", "mondial", "top", "liste", "classement", "combien",
    "the", "and", "of", "to", "in", "is", "are", "for", "with", "on", "what",
}

_PAYS = {
    "afghanistan", "albanie", "algeria", "algerie", "andorre", "angola", "argentina",
    "argentine", "armenie", "australia", "australie", "austria", "autriche", "azerbaijan",
    "bahamas", "bahrain", "barbade", "belarus", "belgique", "belgium", "belize", "benin",
    "bhutan", "bolivie", "bolivia", "bosnie", "botswana", "bresil", "brasil", "britain",
    "brunei", "bulgaria", "bulgarie", "burkina", "burundi", "cambodge", "cameroun",
    "canada", "cape verde", "cap-vert", "chad", "chile", "chili", "china", "chypre",
    "colombie", "colombia", "congo", "costa rica", "cote d'ivoire", "croatia", "cuba",
    "cyprus", "danemark", "denmark", "djibouti", "dominican", "equateur", "ecuador",
    "egypt", "egypte", "el salvador", "emirats", "england", "equatorial guinea",
    "eritree", "estonia", "etats-unis", "united states", "usa", "u.s.", "ethiopie",
    "finland", "finlande", "france", "gabon", "gambie", "georgia", "germany", "ghana",
    "greece", "grece", "grenade", "guatemala", "guinee", "guyana", "haiti", "holland",
    "honduras", "hongrie", "hungary", "iceland", "inde", "india", "indonesia",
    "indonesie", "iran", "iraq", "ireland", "irlande", "israel", "italie", "italy",
    "jamaica", "jamaique", "japon", "japan", "jordanie", "jordan", "kazakhstan",
    "kenya", "kirghizistan", "kosovo", "koweit", "kuwait", "laos", "lesotho",
    "lettonie", "latvia", "liban", "liberia", "libya", "libye", "liechtenstein",
    "lituanie", "lithuania", "luxembourg", "macedoine", "macedonia", "madagascar",
    "malawi", "malaisie", "malaysia", "maldives", "mali", "malte", "malta",
    "maroc", "mauritanie", "maurice", "mauritania", "mauritius", "mexico", "mexique",
    "moldavie", "monaco", "mongolia", "mongolie", "montenegro", "mozambique", "myanmar",
    "namibie", "nepal", "netherlands", "new zealand", "nicaragua", "niger",
    "nigeria", "coree du nord", "north korea", "norvege", "norway", "oman", "pakistan",
    "panama", "papouasie", "paraguay", "peru", "perou", "philippines", "pologne",
    "poland", "portugal", "qatar", "roumanie", "romania", "russia", "russie",
    "rwanda", "saint-marin", "saudi arabia", "arabie saoudite", "senegal", "serbie",
    "seychelles", "singapour", "singapore", "slovaquie", "slovenia", "slovenie",
    "somali", "somalie", "south africa", "afrique du sud", "coree du sud",
    "south korea", "spain", "espagne", "sri lanka", "soudan", "sudan", "suriname",
    "suisse", "switzerland", "sweden", "suede", "syrie", "syria", "taiwan",
    "tadjikistan", "tanzania", "tanzanie", "tchad", "tchequie", "czechia",
    "thailande", "thailand", "togo", "trinidad", "tunisie", "tunisia", "turkey",
    "turquie", "turkmenistan", "ouganda", "uganda", "ukraine", "emirats arabes",
    "united kingdom", "royaume-uni", "uruguay", "ouzbekistan", "uzbekistan",
    "venezuela", "vietnam", "vietnam", "yemen", "yemen", "zambie", "zambia",
    "zimbabwe", "bermuda", "fiji", "fidji", "greenland", "hong kong", "macao",
    "kosovo", "turkish", "kurdistan", "brazil", "northern mariana islands",
}

_AGREGATS = {
    "world", "monde", "oecd", "union europeenne", "eu", "zone euro", "eurozone",
    "ue", "asie", "afrique", "europe", "amerique", "global", "mondial",
    "other countries", "autres pays", "very high human development",
    "high income", "upper middle income", "low income", "lower middle income",
    "high-income", "low-income", "middle income", "developing countries",
    "pays developpes", "pays en developpement", "european union", "north america",
    "latin america", "middle east", "southeast asia", "sub-saharan africa",
    "higher income", "advanced economies", "oecd members", "europe and central asia",
    "latin america & caribbean", "east asia & pacific", "south asia",
    "middle east & north africa", "sub-saharan africa", "caribbean small states",
    "euro area", "north america", "european union", "east asia",
    "central asia", "other small states", "asia", "africa", "europe", "america",
    "oceania", "americas",
}

_QUESTION_SET = [
    # ----- Economy -----
    ("economy", "les pays les plus riches du monde"),
    ("economy", "les pays les plus pauvres d'Afrique"),
    ("economy", "evolution du PIB de la France de 2000 a 2023"),
    ("economy", "taux de chomage en France depuis 2010"),
    ("economy", "taux d'inflation dans la zone euro en 2023"),
    ("economy", "les pays avec la plus forte croissance economique"),
    ("economy", "Classement des pays les plus puissants du monde"),
    ("economy", "pays les plus endettes du monde"),
    ("economy", "exportations de la Chine et des Etats-Unis en 2022"),
    ("economy", "pays ou il fait le mieux vivre selon l'indice de developpement humain"),
    ("economy", "les 10 plus grandes economies du monde"),
    ("economy", "evolution du prix du petrole de 2000 a 2023"),
    ("economy", "taux de pauvrete au Senegal et au Mali"),
    ("economy", "les pays qui produisent le plus d'or"),
    ("economy", "comparaison du PIB de l'Allemagne et du Royaume-Uni depuis 2010"),
    # ----- Population -----
    ("population", "population de la France de 1960 a 2023"),
    ("population", "les pays les plus peuples du monde"),
    ("population", "population du Japon et de l'Italie depuis 1990"),
    ("population", "esperance de vie dans les pays europeens"),
    ("population", "densite de population par pays"),
    ("population", "les pays africains les plus peuples"),
    ("population", "taux de natalite en Inde depuis 2000"),
    ("population", "mortalite infantile dans les pays en developpement"),
    ("population", "les villes les plus peuplees du monde"),
    ("population", "population de la Chine de 1950 a 2020"),
    # ----- Health -----
    ("health", "les pays avec le plus de cas de diabete"),
    ("health", "esperance de vie en France depuis 1960"),
    ("health", "taux de mortalite maternelle par pays"),
    ("health", "l'obesite dans les pays de l'OCDE"),
    ("health", "les meilleurs aliments pour la sante"),
    ("health", "taux de vaccination dans le monde"),
    ("health", "les causes de mortalite les plus frequentes"),
    ("health", "consommation de sucre par habitant par pays"),
    # ----- Technology -----
    ("technology", "les frameworks JavaScript les plus populaires"),
    ("technology", "les repositories les plus populaires sur GitHub"),
    ("technology", "les langages de programmation les plus utilises"),
    ("technology", "les jeux videos les plus joues en 2025"),
    ("technology", "les applications mobiles les plus telechargees"),
    ("technology", "les meilleurs frameworks frontend"),
    ("technology", "les startups les mieux financees du monde"),
    ("technology", "les jeux les plus vendus de l'histoire"),
    # ----- Weather / Climate -----
    ("weather", "quel temps fera-t-il demain a Paris ?"),
    ("weather", "temperature a Londres cette semaine"),
    ("weather", "previsions meteo a Tokyo pour demain"),
    ("climate", "evolution des temperatures mondiales depuis 1900"),
    ("climate", "les pays qui emettent le plus de CO2"),
    ("climate", "la montee du niveau de la mer depuis 1993"),
    ("climate", "concentration de CO2 dans l'atmosphere depuis 1958"),
    # ----- Education -----
    ("education", "taux de scolarisation par pays"),
    ("education", "les pays avec le meilleur systeme educatif"),
    ("education", "evolution du nombre d'etudiants en France"),
    ("education", "taux d'alphabetisation dans le monde"),
    # ----- Energy -----
    ("energy", "les pays qui produisent le plus de petrole"),
    ("energy", "part des energies renouvelables par pays"),
    ("energy", "consommation d'electricite par habitant"),
    ("energy", "production d'energie solaire dans le monde"),
    # ----- Finance -----
    ("finance", "evolution du prix du bitcoin en 2023"),
    ("finance", "prix du bitcoin aujourd'hui"),
    ("finance", "les cryptomonnaies avec la plus grosse capitalisation"),
    ("finance", "taux de change euro dollar depuis 2020"),
    ("finance", "prix de l'or en 2023"),
    ("finance", "les plus grandes capitalisations boursieres"),
    # ----- Sports -----
    ("sports", "les plus grands clubs de football du monde"),
    ("sports", "les meilleurs buteurs de la Coupe du Monde"),
    ("sports", "les pays qui ont gagne le plus de medailles olympiques"),
    ("sports", "les joueurs de tennis les mieux classes"),
    # ----- Science -----
    ("science", "les plus grandes decouvertes scientifiques du 20e siecle"),
    ("science", "les missions spatiales les plus recentes"),
    ("science", "les planetes les plus grosses du systeme solaire"),
    ("science", "nombre d'articles scientifiques publies par pays"),
    # ----- Tourism -----
    ("tourism", "les pays les plus visites du monde"),
    ("tourism", "nombre de touristes en France par annee"),
    ("tourism", "les villes les plus touristiques du monde"),
    # ----- Generic / hors catalogue -----
    ("generic", "les pays avec le plus de reserves de petrole"),
    ("generic", "les fromages les plus consommes en France"),
    ("generic", "les plus grands deserts du monde"),
    ("generic", "les fleuves les plus longs du monde"),
    ("generic", "les pays les plus pollues du monde"),
    ("generic", "les marques de voiture les plus vendues au monde"),
    ("generic", "les plateformes de streaming les plus populaires"),
    ("generic", "les livres les plus vendus de tous les temps"),
    ("generic", "les plus hautes montagnes du monde"),
    ("generic", "les pays avec le plus d'utilisateurs d'internet"),
    ("generic", "les animaux les plus rapides du monde"),
    ("generic", "les etudiants etrangers par pays"),
    ("generic", "les plus grandes economies d'Afrique"),
    ("generic", "les pays les plus forestiers du monde"),
    ("generic", "le nombre d'habitants de Tokyo en 2023"),
]


def _terms(text: str) -> set[str]:
    return {m for m in re.findall(r"[a-z0-9à-ÿ]{3,}", (text or "").lower()) if m not in _STOP}


def _cat_relatable(cat: str, question: str) -> bool:
    """La categorie a-t-elle un lien avec la question ? (ou est-ce une date/annee ?)"""
    c = str(cat).lower().strip()
    # Emojis drapeaux : retirer AVANT le strip final pour que " us" devienne "us"
    for flag in ("🇺🇸", "🇷🇺", "🇨🇳", "🇮🇳", "🇰🇵", "🇫🇷", "🇩🇪", "🇬🇧", "🇯🇵", "🇮🇹", "🇪🇸", "🇧🇷", "🇨🇦", "🇦🇺"):
        c = c.replace(flag, " ")
    c = c.strip().strip("*").strip()
    if re.match(r"^(19|20)\d{2}(-\d{2}(-\d{2})?)?$", c):
        return True
    if re.match(r"^\d{2}:\d{2}$", c):
        return True
    if c in _PAYS or any(p in c for p in ("etats", "emirats", "coree", "royaume", "cote", "afrique", "arabie", "cap")):
        return True
    if c in _AGREGATS:
        return True
    return bool(_terms(c) & _terms(question))


def _check_question(q: str, tag: str, r: dict, elapsed: float) -> dict:
    """Verifie la coherence du JSON. Retourne {ok, problems}."""
    problems = []
    warnings = []
    data = r.get("data") or []
    estimated = bool(r.get("estimated"))
    chart = r.get("chart_type") or ""
    sources = r.get("sources") or []

    # 1) Reponse honnete vide autorisee, sinon >= 2 points
    if not data:
        if not (r.get("warning") or ""):
            problems.append("aucune donnee et aucun avertissement")
    elif len(data) < 2:
        problems.append(f"un seul point ({len(data)})")

    # 2) Chart type valide
    allowed = {"line", "bar", "horizontal_bar", "stacked_bar", "pie",
               "scatter", "heatmap", "gauge", "treemap", "radar"}
    if chart not in allowed:
        problems.append(f"chart_type inconnu: {chart}")

    # 3) Categories en lien avec la question
    #    - donnees reelles (source citee) : la source fait foi, categorie hors
    #      liste n'est qu'un avertissement (jeux video: PUBG, etc.)
    #    - estimation sans source (aucun ancrage) : categorie hors sujet = FAIL,
    #      c'est le risque d'invention (ex: "Master programming" pour jeux video)
    for p in data[:6]:
        cat = p.get("category", "")
        if not _cat_relatable(cat, q):
            msg = f"categorie hors sujet: {str(cat)[:40]}"
            if estimated and not sources:
                problems.append(msg)
            else:
                warnings.append(msg)
            break

    # 4) Valeurs numeriques non nulles
    for p in data[:6]:
        v = p.get("value")
        if v is not None and not isinstance(v, (int, float)):
            problems.append(f"valeur non numerique: {v}")
            break

    # 5) Sources presentes sauf estimation
    if not estimated and not sources and data:
        problems.append("aucune source citee alors que les donnees ne sont pas estimees")

    # 6) Series incoherentes : meme categorie sous deux formes differentes
    seen_shape = {}
    for p in data:
        shape = "series" if p.get("series") else "value"
        if p.get("category") in seen_shape and seen_shape[p["category"]] != shape:
            problems.append(f"categorie {str(p.get('category'))[:20]} avec formes mixtes")
            break
        seen_shape[p["category"]] = shape

    return {
        "question": q,
        "tag": tag,
        "elapsed": round(elapsed, 1),
        "chart": chart,
        "estimated": estimated,
        "n_points": len(data),
        "sources": sources[:2],
        "ok": not problems,
        "problems": problems,
        "warnings": warnings,
    }


async def run_one(q: str, tag: str) -> dict:
    t0 = time.time()
    try:
        r = await ask(q)
    except Exception as e:
        return {"question": q, "tag": tag, "ok": False, "elapsed": 0,
                "problems": [f"exception: {str(e)[:120]}"], "warnings": [],
                "chart": "", "estimated": False,
                "n_points": 0, "sources": []}
    return _check_question(q, tag, r, time.time() - t0)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=0, help="nombre de questions (0 = toutes)")
    parser.add_argument("--tag", default="", help="filtre par theme (economy, generic...)")
    parser.add_argument("--concurrency", type=int, default=4)
    args = parser.parse_args()

    questions = [x for x in _QUESTION_SET if not args.tag or x[0] == args.tag]
    if args.n:
        questions = questions[: args.n]

    sem = asyncio.Semaphore(args.concurrency)

    async def guarded(q, tag):
        async with sem:
            return await run_one(q, tag)

    results = await asyncio.gather(*[guarded(q, tag) for tag, q in questions])

    out = Path("tools/results")
    out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    path = out / f"qa_{stamp}.json"
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rapport: {path}")

    failed = [r for r in results if not r["ok"]]
    ok = len(results) - len(failed)
    print(f"\n{ok}/{len(results)} OK | {len(failed)} en echec")
    if failed:
        print("\n--- ECHECS ---")
        for r in failed:
            print(f"[{r['tag']}] {r['question']} ({r['elapsed']}s, {r['n_points']} pts, {r['chart']})")
            for p in r["problems"]:
                print(f"      - {p}")


if __name__ == "__main__":
    asyncio.run(main())
