"""Agent Extraction : transcrit les valeurs presentes dans les pages (jamais invente)."""
from agents.base import SYSTEM, agent_prompt
from core.llm import llm
from core.logging import log


async def extract_from_text(question: str, metric: str, context: str) -> list[dict]:
    prompt = (
        agent_prompt("extraction.txt")
        .replace("{question}", question)
        .replace("{metric}", metric or "Valeur")
        .replace("{context}", context[:6000])
    )
    try:
        data = await llm.chat_json(SYSTEM, prompt, max_tokens=1024, temperature=0.0)
        return data.get("data") or []
    except Exception as e:
        log.warning(f"extraction: {e}")
        return []
