"""Cache disque simple (diskcache) pour les appels reseau et le LLM."""
from config import CACHE_DIR
from core.logging import log

try:
    import diskcache as _diskcache

    _cache = _diskcache.Cache(str(CACHE_DIR))
except ImportError:
    log.warning("diskcache absent : cache desactive")
    _cache = None


def cache_get(key: str):
    if _cache is None:
        return None
    try:
        return _cache.get(key)
    except Exception as e:
        log.warning(f"cache get: {e}")
        return None


def cache_set(key: str, value, expire: int = 60 * 60 * 6) -> None:
    """Stocke une valeur avec expiration par defaut de 6 heures."""
    if _cache is None:
        return
    try:
        _cache.set(key, value, expire=expire)
    except Exception as e:
        log.warning(f"cache set: {e}")
