import asyncio
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import core.llm as llm_mod


class _Offline:
    async def chat_json(self, *a, **k):
        raise llm_mod.LLMError("LLM hors ligne (simulation)")


async def main():
    from pipeline.graph import ask

    llm_mod.llm = _Offline()
    r = await ask("les pays les plus riches du monde")
    print("title:", r.get("title"))
    print("chart:", r.get("chart_type"), "| estimated:", r.get("estimated"))
    print("warning:", (r.get("warning") or "")[:120])
    print("sources:", (r.get("sources") or [])[:2])
    for p in (r.get("data") or [])[:3]:
        print("   ", p.get("category"), "=", p.get("value"))
    print("analysis:", (r.get("analysis") or "")[:100])
    print("JSON final valide:", isinstance(r, dict) and "data" in r)


asyncio.run(main())
