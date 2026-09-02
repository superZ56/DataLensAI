"""Agent Estimation : estime les donnees manquantes de facon honnete."""
import json

from agents.base import SYSTEM, agent_prompt
from core.llm import llm
from core.logging import log
from rules.loader import rule_for


async def estimate(question: str, metric: str, context: str, question_type: str = "general") -> dict:
    rule = rule_for(question_type)
    prompt = (
        agent_prompt("estimator.txt")
        .replace("{question}", question)
        .replace("{metric}", metric or "Valeur")
        .replace("{context}", context[:3000])
        .replace("{rule}", json.dumps(rule, ensure_ascii=False)[:900])
    )
    try:
        return await llm.chat_json(SYSTEM, prompt, max_tokens=1024, temperature=0.2)
    except Exception as e:
        log.warning(f"estimation: {e}")
        return {"data": [], "method": "", "warning": "Impossible d'estimer des donnees fiables."}
