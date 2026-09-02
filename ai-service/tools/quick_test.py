import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pipeline.graph import ask  # noqa: E402


async def main():
    questions = [
        "les jeux videos les plus joues en 2025",
        "Classement des pays les plus puissants du monde",
        "les pays les plus riches du monde",
    ]
    for q in questions:
        r = await ask(q)
        print("=" * 80)
        print("Q:", q)
        print("title:", r.get("title"))
        print("chart:", r.get("chart_type"), "| estimated:", r.get("estimated"))
        print("warning:", (r.get("warning") or "")[:100])
        print("sources:", (r.get("sources") or [])[:3])
        for p in (r.get("data") or [])[:5]:
            print("   ", p.get("category"), "=", p.get("value"), p.get("unit") or "")


asyncio.run(main())
