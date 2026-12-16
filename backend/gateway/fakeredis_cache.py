import json
from threading import RLock
from collections import OrderedDict
from math import ceil
from time import perf_counter

import fakeredis

from .recommendation_cache import (
    MAX_CACHE_ENTRIES,
    CacheRead,
    _log_cache_event,
)


class FakeRedisCache:
    def __init__(self, max_entries=MAX_CACHE_ENTRIES):
        if max_entries <= 0:
            raise ValueError("max_entries debe ser positivo")
        self._redis = fakeredis.FakeRedis(decode_responses=True)
        self._max_entries = max_entries
        self._keys = OrderedDict()
        self._lock = RLock()

    def read(self, key):
        started_at = perf_counter()
        with self._lock:
            raw = self._redis.get(key)
            if raw is None:
                state = "expired" if key in self._keys else "miss"
                self._keys.pop(key, None)
                value = None
            else:
                self._keys.move_to_end(key)
                state = "hit"
                value = json.loads(raw)

        _log_cache_event(state, key, (perf_counter() - started_at) * 1000)
        return CacheRead(value=value, state=state)

    def get(self, key):
        return self.read(key).value

    def set(self, key, value, ttl_seconds):
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds debe ser positivo")

        started_at = perf_counter()
        with self._lock:
            self._redis.set(
                key, json.dumps(value),
                px=max(1, ceil(ttl_seconds * 1000))
            )
            self._keys[key] = None
            self._keys.move_to_end(key)

            while len(self._keys) > self._max_entries:
                old_key, _ = self._keys.popitem(last=False)
                self._redis.delete(old_key)
                _log_cache_event("evicted", old_key, 0.0)

        _log_cache_event("stored", key, (perf_counter() - started_at) * 1000)

    def invalidate(self, key):
        with self._lock:
            self._keys.pop(key, None)
            removed = bool(self._redis.delete(key))

        if removed:
            _log_cache_event("invalidated", key, 0.0)
        return removed

    def invalidate_prefix(self, prefix):
        with self._lock:
            keys = [key for key in self._keys if key.startswith(prefix)]
            removed = sum(self._redis.delete(key) for key in keys)
            for key in keys:
                self._keys.pop(key, None)

        if removed:
            _log_cache_event("invalidated", prefix, 0.0)
        return removed

    def __len__(self):
        with self._lock:
            return self._redis.dbsize()
