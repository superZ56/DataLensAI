import json
import logging
import sys

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger("datalensai")


def extract_json(text):
    """Extrait le premier objet JSON valide d'un texte (supporte markdown et texte autour)"""
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    debut = text.find("{")
    fin = text.rfind("}") + 1
    if debut == -1 or fin == 0:
        return None
    try:
        return json.loads(text[debut:fin])
    except json.JSONDecodeError:
        return None


def validate_schema(data, min_items=5):
    """Verifie les champs, le nombre d'elements et la coherence des types"""
    if not isinstance(data, dict):
        return False, "La reponse n'est pas un objet JSON"
    champs = ["title", "data", "chart_type", "sources"]
    for champ in champs:
        if champ not in data:
            return False, f"Champ obligatoire '{champ}' manquant"
    if not isinstance(data["data"], list):
        return False, "Le champ 'data' doit etre une liste"
    if len(data["data"]) < min_items:
        return False, f"Minimum {min_items} elements requis dans 'data' (actuel: {len(data['data'])})"
    if not isinstance(data["sources"], list) or len(data["sources"]) == 0:
        return False, "Ajoute au moins une source dans le champ 'sources'"
    for item in data["data"]:
        if "value" in item and not isinstance(item["value"], (int, float)):
            return False, f"La valeur '{item.get('category', item.get('name', ''))}' n'est pas un nombre"
        if "category" in item and not isinstance(item["category"], str):
            return False, "Les categories doivent etre des chaines de caracteres"
        nom = item.get("category") or item.get("name") or ""
        if isinstance(nom, str) and (nom.isdigit() or len(nom) < 3):
            return False, f"Nom invalide ou trop court: '{nom}' (ressemble a une invention)"
    return True, None


def request_correction(raison):
    """Construit un message de correction pour le LLM"""
    return {
        "role": "user",
        "content": f"Correction : {raison}\n\nCorrige et retourne UNIQUEMENT le JSON valide."
    }
