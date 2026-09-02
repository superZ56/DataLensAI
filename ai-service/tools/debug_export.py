import asyncio
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pipeline.graph import ask  # noqa: E402


async def main():
    for q in [
        "exportations de la Chine et des Etats-Unis en 2022",
        "comparaison du PIB de l'Allemagne et du Royaume-Uni depuis 2010",
    ]:
        r = await ask(q)
        print("=" * 80)
        print("Q:", q)
        print("chart:", r.get("chart_type"), "| estimated:", r.get("estimated"))
        print("warning:", (r.get("warning") or "")[:150])
        print("sources:", (r.get("sources") or [])[:3])
        for p in (r.get("data") or [])[:8]:
            print("   ", json.dumps(p, ensure_ascii=False)[:180])


asyncio.run(main())
