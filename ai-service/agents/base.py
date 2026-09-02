"""Fondations communes aux agents LLM."""
from core.llm import LLMError, llm
from core.prompts import load_prompt

SYSTEM = load_prompt("system.txt")


def agent_prompt(name: str) -> str:
    """Charge le prompt d'un agent (fichier prompts/<name>.txt)."""
    return load_prompt(name)
