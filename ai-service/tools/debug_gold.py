import asyncio
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pipeline.graph import ask  # noqa: E402


async def main():
    r = await ask("les pays qui produisent le plus d'or")
    print("sources:", r.get("sources"))
    for p in (r.get("data") or [])[:12]:
        print(json.dumps(p, ensure_ascii=False)[:200])


asyncio.run(main())
