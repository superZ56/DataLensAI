"""Selection automatique du modele LLM gratuit le plus fiable sur Groq.

Interroge le catalogue du compte, sonde chaque candidat (disponibilite,
support du mode JSON, latence), puis met en cache le gagnant pour eviter
de re-sonder a chaque demarrage. Un GROQ_MODEL epingle n'est honore que
s'il existe encore reellement chez Groq.
"""
import asyncio
import json
import time
from dataclasses import dataclass

from config import CACHE_DIR, async_client, settings
from core.logging import log

# Candidats gratuits, du plus capable au plus rapide : l'ordre exprime la preference
CANDIDATES: list[str] = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.6-27b",
    "groq/compound-mini",
]

CACHE_FILE = CACHE_DIR / "model_switcher.json"
CACHE_TTL_S = 24 * 3600
PROBE_TIMEOUT_S = 30.0


@dataclass
class ProbeResult:
    """Issue du sondage d'un modele candidat."""
    model: str
    available: bool
    json_mode: bool
    latency_s: float
    error: str = ""


def _read_cache() -> str | None:
    """Retourne le modele en cache s'il est encore frais."""
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if time.time() - float(data.get("ts", 0)) > CACHE_TTL_S:
        return None
    return data.get("model") or None


def _write_cache(model: str) -> None:
    """Persiste le choix avec horodatage pour la TTL."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps({"model": model, "ts": time.time()}), encoding="utf-8")


def invalidate_cache() -> None:
    """Force un nouveau sondage au prochain appel de resolve_model."""
    CACHE_FILE.unlink(missing_ok=True)


async def _catalog(client) -> set[str]:
    """Identifiants des modeles reellement accessibles au compte."""
    page = await client.models.list()
    return {m.id for m in page.data}


async def _probe(client, model: str) -> ProbeResult:
    """Teste un modele: appel minimal pour la disponibilite, puis verification du mode JSON."""
    start = time.perf_counter()
    try:
        await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=5,
            temperature=0,
            timeout=PROBE_TIMEOUT_S,
        )
    except Exception as e:
        return ProbeResult(model, False, False, 0.0, str(e)[:200])
    latency = round(time.perf_counter() - start, 3)

    # Le pipeline repose sur chat_json : un modele sans json_object est dequalifie
    json_ok = False
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": 'Renvoie ce JSON sans texte autour: {"ok": true}'}],
            response_format={"type": "json_object"},
            max_tokens=256,
            temperature=0,
            timeout=PROBE_TIMEOUT_S,
        )
        text = (response.choices[0].message.content or "").strip()
        json_ok = text.startswith("{") and text.endswith("}")
    except Exception as e:
        log.warning(f"Sonde JSON echouee pour {model}: {str(e)[:120]}")
    return ProbeResult(model, True, json_ok, latency)


def _best(results: list[ProbeResult]) -> str | None:
    """Premier candidat sain selon l'ordre de preference ; repli sur un modele sans JSON si besoin."""
    for r in results:
        if r.available and r.json_mode:
            return r.model
    for r in results:
        if r.available:
            return r.model
    return None


async def resolve_model(*, force_refresh: bool = False) -> str:
    """Retourne le meilleur modele disponible, en gerant le cycle de vie du client."""
    client = async_client()
    try:
        return await _resolve(client, force_refresh)
    finally:
        await client.close()


async def _resolve(client, force_refresh: bool) -> str:
    """Corps de la resolution: catalogue, sondage des candidats, election et cache."""
    if not force_refresh:
        cached = _read_cache()
        if cached:
            log.info(f"Modele LLM depuis le cache: {cached}")
            return cached

    catalog = await _catalog(client)

    # Le pin manuel est traite comme un candidat prioritaire, pas comme une certitude
    pin = settings.llm.model
    targets: list[str] = []
    if pin and pin in catalog:
        targets.append(pin)
    targets.extend(c for c in CANDIDATES if c in catalog and c != pin)
    if pin and pin not in catalog:
        log.warning(f"GROQ_MODEL={pin} n'existe plus chez Groq, bascule en selection automatique")
    if not targets:
        raise RuntimeError(
            f"Aucun candidat connu parmi les {len(catalog)} modeles du compte. "
            "Mettre a jour CANDIDATES dans core/model_switcher.py."
        )

    results: list[ProbeResult] = []
    for target in targets:
        result = await _probe(client, target)
        results.append(result)
        status = "OK" if result.available else f"KO ({result.error})"
        log.info(f"Sonde {target}: {status}, json={'oui' if result.json_mode else 'non'}, {result.latency_s}s")

    winner = _best(results)
    if winner is None:
        raise RuntimeError("Tous les candidats Groq ont echoue au sondage.")
    log.info(f"Modele retenu: {winner}")
    _write_cache(winner)
    return winner


if __name__ == "__main__":
    print(asyncio.run(resolve_model(force_refresh=True)))
