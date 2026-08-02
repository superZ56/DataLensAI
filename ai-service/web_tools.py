import re

from ddgs import DDGS
from bs4 import BeautifulSoup
from utils import log


def web_search(query, max_results=5):
    """Recherche web via DuckDuckGo avec 3 tentatives, retourne une liste de resultats"""
    for tentative in range(3):
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
            return [
                {"title": r.get("title", ""), "body": r.get("body", ""), "url": r.get("href", "")}
                for r in results
                if r.get("href")
            ]
        except Exception as e:
            log.warning(f"web_search tentative {tentative + 1}/3: {e}")
    return []


def fetch_page(url):
    """Recupere le contenu texte complet d'une page web en ignorant le HTML"""
    import requests
    try:
        resp = requests.get(url, timeout=20, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
            tag.decompose()
        texte = soup.get_text(separator="\n", strip=True)
        lignes = [l for l in texte.split("\n") if len(l.strip()) > 30]
        return "\n".join(lignes)[:15000]
    except Exception as e:
        return f"Erreur recuperation: {e}"


def _nettoyer_cellule(texte):
    """Supprime les notes de bas de page [1], [note 2] et normalise les espaces"""
    texte = re.sub(r"\[[^\]]*\]", "", texte)
    return re.sub(r"\s+", " ", texte).strip()


def _score_table(table):
    """Nombre de cellules contenant un chiffre: un tableau avec des nombres est plus utile"""
    return sum(
        1 for row in table["data"] for v in row.values() if re.search(r"\d", v)
    )


def extract_table(url):
    """Extrait les tableaux HTML d'une page et les convertit en liste de dicts.

    Tolere les lignes a nombre de cellules different (colspan/rowspan),
    nettoie les notes de bas de page et trie les tableaux numeriques en premier.
    """
    import requests
    try:
        resp = requests.get(url, timeout=20, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")
        tableaux = []
        for table in soup.find_all("table"):
            rows = table.find_all("tr")
            if not rows:
                continue
            # Ligne d en-tetes: premiere ligne contenant des <th>
            ligne_entetes = rows[0]
            for r in rows[:3]:
                if r.find("th"):
                    ligne_entetes = r
                    break
            entetes = [
                _nettoyer_cellule(c.get_text(strip=True)) or f"col{i + 1}"
                for i, c in enumerate(ligne_entetes.find_all(["th", "td"]))
            ]
            data = []
            for row in rows[1:]:
                cellules = [_nettoyer_cellule(c.get_text(strip=True)) for c in row.find_all(["td", "th"])]
                if not cellules:
                    continue
                # Alignement tolerant: pad ou tronque selon le nombre d en-tetes
                if len(cellules) < len(entetes):
                    cellules += [""] * (len(entetes) - len(cellules))
                else:
                    cellules = cellules[:len(entetes)]
                ligne = dict(zip(entetes, cellules))
                if any(ligne.values()):
                    data.append(ligne)
            if len(entetes) >= 2 and len(data) >= 2:
                tableaux.append({"entetes": entetes, "data": data[:30]})
        # Les tableaux contenant des nombres (vraies donnees) passent en premier
        tableaux.sort(key=_score_table, reverse=True)
        return tableaux[:6] if tableaux else "Aucun tableau trouve"
    except Exception as e:
        return f"Erreur extraction tableau: {e}"


def fetch_json(url):
    """Interroge une API REST et retourne les donnees JSON directement"""
    import requests
    try:
        resp = requests.get(url, timeout=20, headers={
            "User-Agent": "DataLensAI/1.0",
            "Accept": "application/json"
        })
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, list):
            return data[:50]
        return data
    except Exception as e:
        return {"error": f"Erreur API: {e}"}
