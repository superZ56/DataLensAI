import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import core.llm as llm_mod


class _Offline:
    async def chat_json(self, *a, **k):
        raise llm_mod.DailyLimitError("quota (simulation)")


async def main():
    from pipeline.graph import ask

    llm_mod.llm = _Offline()
    for q in [
        "les pays les plus riches du monde",
        "exportations de la Chine et des Etats-Unis en 2022",
        "population de la France de 1960 a 2023",
        "les jeux videos les plus joues en 2025",
        "les pays qui produisent le plus d'or",
    ]:
        r = await ask(q)
        ok = isinstance(r, dict) and "data" in r
        print(f"{'OK ' if ok else 'BAD'} | {q[:45]:45} | {r.get('chart_type'):16} | {len(r.get('data') or [])} pts | est={r.get('estimated')} | {str(r.get('sources') or [])[:60]}")


asyncio.run(main())
