"""Caché local, acotada y segura para el recomendador del Gateway.

La política de expulsión es LRU: al alcanzar la capacidad se expulsa la entrada
menos recientemente usada. Las entradas solo viven en el proceso actual.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import logging
from threading import RLock
from time import monotonic, perf_counter
from typing import Any, Callable, Protocol


CATALOGO_TTL_SECONDS = 120.0
RECOMENDACIONES_TTL_SECONDS = 60.0
MAX_CACHE_ENTRIES = 200
CACHE_KEY_VERSION = "v1"

_logger = logging.getLogger("uvicorn.error")


class Cache(Protocol):
    def get(self, key: str) -> Any | None: ...

    def set(self, key: str, value: Any, ttl_seconds: float) -> None: ...

    def invalidate(self, key: str) -> bool: ...

    def invalidate_prefix(self, prefix: str) -> int: ...


@dataclass(frozen=True)
class CacheRead:
    value: Any | None
    state: str


@dataclass
class _CacheEntry:
    value: Any
    expires_at: float


class InMemoryCache:
    """Caché LRU protegida por bloqueo y con vencimiento por reloj monotónico."""

    def __init__(
        self,
        max_entries: int = MAX_CACHE_ENTRIES,
        clock: Callable[[], float] = monotonic,
    ):
        if max_entries <= 0:
            raise ValueError("max_entries debe ser positivo")
        self._max_entries = max_entries
        self._clock = clock
        self._entries: OrderedDict[str, _CacheEntry] = OrderedDict()
        self._lock = RLock()

    def read(self, key: str) -> CacheRead:
        started_at = perf_counter()
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                state = "miss"
                value = None
            elif entry.expires_at <= self._clock():
                del self._entries[key]
                state = "expired"
                value = None
            else:
                self._entries.move_to_end(key)
                state = "hit"
                value = entry.value
        _log_cache_event(state, key, (perf_counter() - started_at) * 1000)
        return CacheRead(value=value, state=state)

    def get(self, key: str) -> Any | None:
        return self.read(key).value

    def set(self, key: str, value: Any, ttl_seconds: float) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds debe ser positivo")
        started_at = perf_counter()
        with self._lock:
            self._entries[key] = _CacheEntry(value, self._clock() + ttl_seconds)
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
                _log_cache_event("evicted", key, 0.0)
        _log_cache_event("stored", key, (perf_counter() - started_at) * 1000)

    def invalidate(self, key: str) -> bool:
        started_at = perf_counter()
        with self._lock:
            removed = self._entries.pop(key, None) is not None
        if removed:
            _log_cache_event("invalidated", key, (perf_counter() - started_at) * 1000)
        return removed

    def invalidate_prefix(self, prefix: str) -> int:
        started_at = perf_counter()
        with self._lock:
            keys = [key for key in self._entries if key.startswith(prefix)]
            for key in keys:
                del self._entries[key]
        if keys:
            _log_cache_event("invalidated", prefix, (perf_counter() - started_at) * 1000)
        return len(keys)

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)


def catalogo_cache_key() -> str:
    return f"{CACHE_KEY_VERSION}:recommendations:catalog"


def recommendations_cache_key(cliente_id: int, limite: int) -> str:
    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValueError("cliente_id debe ser un entero positivo")
    return f"{CACHE_KEY_VERSION}:recommendations:client:{cliente_id}:limit:{normalizar_limite(limite)}"


def recommendations_cache_prefix(cliente_id: int | None = None) -> str:
    base = f"{CACHE_KEY_VERSION}:recommendations:client:"
    if cliente_id is None:
        return base
    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValueError("cliente_id debe ser un entero positivo")
    return f"{base}{cliente_id}:"


def normalizar_limite(limite: int | None, default: int = 10, maximum: int = 50) -> int:
    if limite is None:
        return default
    if type(limite) is not int:
        raise ValueError("limite debe ser un entero")
    return min(max(limite, 1), maximum)


def _cache_type(key: str) -> str:
    return "catalog" if ":catalog" in key else "recommendations"


def _log_cache_event(event: str, key: str, duration_ms: float) -> None:
    _logger.info(
        "recommendation_cache event=%s cache_type=%s duration_ms=%.2f",
        event,
        _cache_type(key),
        duration_ms,
    )