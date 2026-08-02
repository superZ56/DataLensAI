import os

DOSSIER_PROMPTS = os.path.join(os.path.dirname(__file__), "prompts")


def load_prompt(filename):
    """Charge le contenu d'un fichier texte depuis le dossier prompts/"""
    chemin = os.path.join(DOSSIER_PROMPTS, filename)
    with open(chemin, "r", encoding="utf-8") as f:
        return f.read().strip()
