import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from agents import query_understanding
from pipeline.graph import make_initial_state, _n1, _n3, _n4
from core.logging import log


async def main():
    for q in [
        "exportations de la Chine et des Etats-Unis en 2022",
        "comparaison du PIB de l'Allemagne et du Royaume-Uni depuis 2010",
    ]:
        state = make_initial_state(q)
        state.update(await _n1(state))
        state.update(await _n3(state))
        print("=" * 80)
        print("Q:", q)
        print("theme:", state["theme"])
        print("candidates:", [(c["kind"], c["name"]) for c in state["candidates"]])
        state.update(await _n4(state))
        print("estimation_mode:", state["estimation_mode"])
        print("n_points:", len(state["data_points"] or []))
        print("sources:", [(s["name"]) for s in state["used_sources"]])
        for p in (state["data_points"] or [])[:4]:
            print("   ", p.get("category"), "=", p.get("value"))


asyncio.run(main())
