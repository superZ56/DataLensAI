import os
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq


def load_environment():
    """Charge le .env, verifie GROQ_API_KEY, retourne (client, model, params)"""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise Exception("GROQ_API_KEY introuvable dans le fichier .env")

    params = {
        "model": "llama-3.1-8b-instant",
        "temperature": 0.0,
        "max_tokens": 2048
    }
    return Groq(api_key=api_key), params


def today():
    """Retourne la date du jour pour injection dynamique dans les prompts"""
    return datetime.now().strftime("%d/%m/%Y")
