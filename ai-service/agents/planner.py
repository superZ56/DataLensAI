"""Agent Planner : construit la liste de taches a executer."""
from agents.base import SYSTEM, agent_prompt
from core.llm import llm
from core.logging import log
from domain.models import Plan, Task, Understanding


async def plan(understanding: Understanding) -> Plan:
    prompt = (
        agent_prompt("planner.txt")
        .replace("{intent}", understanding.intent)
        .replace("{indicators}", ", ".join(understanding.indicators) or "-")
        .replace("{theme}", understanding.theme)
        .replace("{countries}", ", ".join(understanding.countries) or "-")
        .replace("{years}", ", ".join(str(y) for y in understanding.years) or "-")
        .replace("{categories}", ", ".join(understanding.categories) or "-")
        .replace("{units}", ", ".join(understanding.units) or "-")
    )
    try:
        data = await llm.chat_json(SYSTEM, prompt, max_tokens=512, temperature=0.0)
        tasks = [Task(id=str(t.get("id", i)), name=t.get("name", ""), description=t.get("description", ""))
                 for i, t in enumerate(data.get("tasks", []))]
        return Plan(tasks=tasks)
    except Exception as e:
        log.warning(f"planner: {e}")
        return Plan(tasks=[Task(id="1", name="api_call"), Task(id="2", name="extract"), Task(id="3", name="build_chart")])
