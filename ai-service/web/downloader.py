"""Telechargement de documents avec replis anti-blocage (403/Cloudflare).

Strategie, dans l'ordre :
1. Requete directe (headers navigateur, redirections, 1 retry reseau).
2. Fallback r.jina.ai : rend la page en markdown, contourne Cloudflare/JS.
3. Fallback Wayback Machine : copie archivee de la page.

Les statuts 4xx ne sont jamais rejoues (gain de temps) et les echecs sont
caches (TTL court) pour ne pas retomber sur les memes URLs mortes.
"""
import asyncio
import random

import httpx

from config import settings
from core.cache import cache_get, cache_set
from core.logging import log
from web.content_detector import detect_kind

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:126.0) Gecko/20100101 Firefox/126.0",
]

_FAIL_MARKER = {"__fail__": True}
_FAIL_TTL = 60 * 5  # 5 minutes : un echec reessaye vite, un incident reseau
                    # passager ne doit pas mettre une URL en quarantine longtemps


class DownloadError(RuntimeError):
    """Echec du telechargement apres tous les replis."""


def _headers() -> dict:
    return {
        "User-Agent": random.choice(_USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,text/markdown;q=0.8,*/*;q=0.7",
        "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
        "Cache-Control": "no-cache",
    }


def _looks_like_challenge(status: int, headers: dict, content: bytes) -> bool:
    """Detecte une page Cloudflare / captcha renvoyee en lieu et place du contenu."""
    if status == 403 and "cf-" in " ".join(k for k in headers if k.startswith("cf-")):
        return True
    head = content[:600].lower()
    return any(m in head for m in (
        b"just a moment", b"checking your browser", b"attention required",
        b"captcha", b"verify you are human", b"access denied",
    ))


def _is_wayback_miss(content: bytes) -> bool:
    """True si l'archive Wayback n'a pas de copie de l'URL demandee."""
    head = content[:2000].lower()
    return b"has not archived that url" in head or b"error code: 404" in head


def _build_result(final_url: str, status: int, headers: dict, content: bytes) -> dict:
    kind = detect_kind(final_url, headers.get("content-type", ""), content)
    result = {
        "url": final_url,
        "kind": kind,
        "content": content,
        "headers": headers,
        "status": status,
    }
    if kind in ("html", "json", "csv", "xml", "txt", "markdown"):
        result["text"] = content.decode("utf-8", errors="replace")
    else:
        result["text"] = ""
    return result


async def _try_fetch(client: httpx.AsyncClient, url: str, attempts: int = 1) -> dict | None:
    """Une tentative de telechargement. Retourne le resultat ou None."""
    for i in range(attempts):
        try:
            resp = await client.get(url)
        except httpx.HTTPError as e:
            log.debug(f"fetch {url[:70]}: {e}")
            continue  # erreur reseau : on retente (connexion reset, timeouts)
        if resp.status_code >= 400:
            return None  # 4xx/5xx : pas de retry, inutile
        if _looks_like_challenge(resp.status_code, dict(resp.headers), resp.content):
            log.debug(f"challenge Cloudflare sur {url[:70]}")
            return None
        if "web.archive.org" in url and _is_wayback_miss(resp.content):
            log.debug(f"page non archivee: {url[:70]}")
            return None
        return _build_result(str(resp.url), resp.status_code, dict(resp.headers), resp.content)
    return None


async def download(url: str) -> dict:
    """Telecharge une URL via les replis successifs, avec cache."""
    cache_key = f"download:{url}"
    cached = cache_get(cache_key)
    if isinstance(cached, dict) and cached.get("__fail__"):
        raise DownloadError(f"echec connu: {url[:60]}")
    if cached:
        return cached

    # 1) Requete directe : les API officielles (World Bank...) peuvent etre
    # lentes, on ne bride pas le timeout a 10s.
    async with httpx.AsyncClient(
        timeout=settings.http_timeout,
        headers=_headers(),
        follow_redirects=True,
    ) as client:
        result = await _try_fetch(client, url, attempts=1)

        # 2) Replis en PARALLELE : Jina Reader + Wayback Machine.
        if result is None:
            tasks = [
                _try_fetch(client, f"https://r.jina.ai/{url}", attempts=1),
                _try_fetch(client, f"https://web.archive.org/web/2id_/{url}", attempts=1),
            ]
            done, pending = await asyncio.wait(tasks, timeout=10, return_when=asyncio.ALL_COMPLETED)
            for task in pending:
                task.cancel()
            result = None
            for task in done:
                try:
                    r = task.result()
                except Exception:
                    continue
                if r:
                    result = r
                    break

    if result is None:
        cache_set(cache_key, _FAIL_MARKER, expire=_FAIL_TTL)
        log.warning(f"download {url[:80]}: echec apres replis")
        raise DownloadError(f"echec apres replis: {url[:60]}")

    cache_set(cache_key, result, expire=60 * 60 * 6)
    return result


async def download_many(urls: list[str], max_pages: int | None = None) -> list[dict]:
    """Telecharge plusieurs URLs en parallele, ignore les echecs."""
    limit = max_pages or settings.max_web_pages
    results = []
    semaphore = asyncio.Semaphore(6)

    async def _one(url: str) -> None:
        async with semaphore:
            try:
                results.append(await download(url))
            except Exception:
                log.debug(f"page ignoree: {url[:80]}")

    await asyncio.gather(*[_one(u) for u in urls[:limit]])
    return results
