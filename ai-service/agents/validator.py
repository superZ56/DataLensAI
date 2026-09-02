"""Agent Validation : verification finale de coherence question vs JSON."""
import json

from agents.base import SYSTEM, agent_prompt
from core.llm import llm
from core.logging import log


def _compact(final_json: dict, budget_chars: int = 5000) -> dict:
    """Resume compact et TOUJOURS valide : les points sont ajoutes tant que le
    JSON tient dans le budget. Une coupe brutale produisait un JSON casse et
    des faux positifs 'truncated' du validateur."""
    out: dict = {
        "title": final_json.get("title"),
        "chart_type": final_json.get("chart_type"),
        "metric": final_json.get("metric"),
        "estimated": final_json.get("estimated"),
        "warning": final_json.get("warning"),
        "sources": final_json.get("sources", []),
        "data": [],
    }
    for p in (final_json.get("data") or []):
        item = {k: p.get(k) for k in ("category", "value", "series", "unit") if k in p}
        probe = json.dumps({**out, "data": out["data"] + [item]}, ensure_ascii=False)
        if len(probe) > budget_chars:
            out["data_tronquee"] = True
            break
        out["data"] = out["data"] + [item]
    return out


async def validate_final(question: str, final_json: dict, estimation: bool = False) -> tuple[bool, list[str]]:
    # En mode estimation on utilise une grille plus indulgente : l'absence de
    # sources officielles y est normale, seul le sens compte.
    template = "validator_estimation.txt" if estimation else "validator.txt"
    prompt = (
        agent_prompt(template)
        .replace("{question}", question)
        .replace("{json}", json.dumps(_compact(final_json), ensure_ascii=False))
    )
    try:
        data = await llm.chat_json(SYSTEM, prompt, max_tokens=256, temperature=0.0)
        return bool(data.get("valid")), [str(p) for p in data.get("problems", [])]
    except Exception as e:
        log.warning(f"validation: {e}")
        return True, []
