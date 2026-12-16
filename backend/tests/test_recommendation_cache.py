from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pytest

from gateway import recommendation_cache, recommendations


class Clock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value


def evento(evento_id, fecha="2026-12-20T20:00:00"):
    return {
        "id": evento_id,
        "nombre": f"Evento {evento_id}",
        "categoria": "Música",
        "ciudad": "CABA",
        "fecha": fecha,
        "estado": "publicado",
    }


def test_cache_es_segura_en_concurrencia_y_aplica_lru_determinista():
    cache = recommendation_cache.InMemoryCache(max_entries=2)

    def operar(indice):
        cache.set(f"key-{indice % 2}", indice, 60)
        return cache.get(f"key-{indice % 2}")

    with ThreadPoolExecutor(max_workers=8) as executor:
        resultados = list(executor.map(operar, range(200)))

    assert all(isinstance(resultado, int) for resultado in resultados)
    cache.set("primera", 1, 60)
    cache.set("segunda", 2, 60)
    assert cache.get("primera") == 1
    cache.set("tercera", 3, 60)
    assert cache.get("segunda") is None
    assert cache.get("primera") == 1
    assert cache.get("tercera") == 3


def test_claves_versionadas_normalizan_limite_y_aislan_clientes():
    primera = recommendation_cache.recommendations_cache_key(7, None)
    equivalente = recommendation_cache.recommendations_cache_key(7, 10)
    otro_cliente = recommendation_cache.recommendations_cache_key(8, 10)

    assert primera == equivalente == "v1:recommendations:client:7:limit:10"
    assert otro_cliente == "v1:recommendations:client:8:limit:10"
    assert "jwt" not in primera.casefold()
    assert recommendation_cache.catalogo_cache_key() == "v1:recommendations:catalog"
    with pytest.raises(ValueError):
        recommendation_cache.recommendations_cache_key(0, 10)


def test_recomendaciones_vencen_exactamente_a_los_60_segundos_con_reloj_controlado():
    clock = Clock()
    cache = recommendation_cache.InMemoryCache(clock=clock)
    key = recommendation_cache.recommendations_cache_key(42, 10)
    resultado = ["recomendacion-cacheada"]

    cache.set(
        key,
        resultado,
        recommendation_cache.RECOMENDACIONES_TTL_SECONDS,
    )

    clock.value = recommendation_cache.RECOMENDACIONES_TTL_SECONDS - 0.001
    assert cache.get(key) == resultado

    clock.value = recommendation_cache.RECOMENDACIONES_TTL_SECONDS
    assert cache.get(key) is None


def test_catalogo_cachea_con_ttl_expulsa_por_capacidad_y_vence(monkeypatch):
    clock = Clock()
    cache = recommendation_cache.InMemoryCache(max_entries=1, clock=clock)
    llamadas = []

    def obtener_catalogo(_url):
        llamadas.append("catalogo")
        return [evento(1)]

    monkeypatch.setattr(recommendations, "consultar_catalogo_publicado", obtener_catalogo)

    assert recommendations.consultar_catalogo_cacheado("http://catalogo.test", cache) == [evento(1)]
    assert recommendations.consultar_catalogo_cacheado("http://catalogo.test", cache) == [evento(1)]
    assert llamadas == ["catalogo"]
    cache.set("otra-clave", "valor", 60)
    assert recommendations.consultar_catalogo_cacheado("http://catalogo.test", cache) == [evento(1)]
    assert llamadas == ["catalogo", "catalogo"]
    clock.value += recommendation_cache.CATALOGO_TTL_SECONDS + 1
    assert recommendations.consultar_catalogo_cacheado("http://catalogo.test", cache) == [evento(1)]
    assert llamadas == ["catalogo", "catalogo", "catalogo"]


def test_recomposicion_cacheada_no_cachea_historial_ni_disponibilidad(monkeypatch):
    cache = recommendation_cache.InMemoryCache()
    llamadas = []
    ahora = datetime(2026, 12, 7, tzinfo=timezone.utc)

    monkeypatch.setattr(
        recommendations,
        "consultar_catalogo_publicado",
        lambda _url: llamadas.append("catalogo") or [evento(1), evento(2)],
    )
    monkeypatch.setattr(
        recommendations,
        "consultar_historial_propio",
        lambda _url, _token: llamadas.append("historial") or [{"evento_id": 1, "activa": True}],
    )
    monkeypatch.setattr(
        recommendations,
        "consultar_disponibilidad_consolidada",
        lambda _url, ids: llamadas.append(("disponibilidad", ids)) or {str(evento_id): 3 for evento_id in ids},
    )

    primera = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test", "http://ventas.test", "jwt-secreto", 42, 3, ahora, cache,
    )
    segunda = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test", "http://ventas.test", "jwt-secreto", 42, 3, ahora, cache,
    )
    recommendations.invalidar_recomendaciones_cliente(42, cache)
    tercera = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test", "http://ventas.test", "jwt-secreto", 42, 3, ahora, cache,
    )

    assert [recomendacion.evento["id"] for recomendacion in primera] == [2]
    assert segunda == primera
    assert tercera == primera
    assert llamadas == [
        "catalogo", "historial", ("disponibilidad", [1, 2]),
        "historial", ("disponibilidad", [2]),
        "historial", ("disponibilidad", [1, 2]),
    ]


def test_cache_fallida_o_corrupta_se_descarta_y_recompone(monkeypatch):
    class CacheFallida:
        def get(self, _key):
            raise RuntimeError("cache caída")

        def set(self, _key, _value, _ttl):
            raise RuntimeError("cache caída")

        def invalidate(self, _key):
            return False

        def invalidate_prefix(self, _prefix):
            return 0

    llamadas = []
    monkeypatch.setattr(
        recommendations,
        "consultar_catalogo_publicado",
        lambda _url: llamadas.append("catalogo") or [evento(1), evento(2)],
    )
    monkeypatch.setattr(
        recommendations,
        "consultar_historial_propio",
        lambda _url, _token: llamadas.append("historial") or [{"evento_id": 2, "activa": True}],
    )
    monkeypatch.setattr(
        recommendations,
        "consultar_disponibilidad_consolidada",
        lambda _url, ids: llamadas.append("disponibilidad") or {str(evento_id): 3 for evento_id in ids},
    )

    resultado = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test", "http://ventas.test", "jwt-secreto", 42, cache=CacheFallida(),
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == [1]
    assert llamadas == ["catalogo", "historial", "disponibilidad"]


def test_catalogo_corrupto_se_descarta_y_se_recompone(monkeypatch):
    cache = recommendation_cache.InMemoryCache()
    cache.set(recommendation_cache.catalogo_cache_key(), "contenido inválido", 60)
    llamadas = []
    monkeypatch.setattr(
        recommendations,
        "consultar_catalogo_publicado",
        lambda _url: llamadas.append("catalogo") or [evento(1)],
    )

    assert recommendations.consultar_catalogo_cacheado("http://catalogo.test", cache) == [evento(1)]
    assert llamadas == ["catalogo"]


def test_invalida_catalogo_y_todas_las_recomendaciones():
    cache = recommendation_cache.InMemoryCache()
    cache.set(recommendation_cache.catalogo_cache_key(), [evento(1)], 60)
    cache.set(recommendation_cache.recommendations_cache_key(1, 10), [], 60)
    cache.set(recommendation_cache.recommendations_cache_key(2, 10), [], 60)

    assert recommendations.invalidar_cache_por_cambio_evento(cache) == 3
    assert len(cache) == 0


def test_observabilidad_no_registra_jwt_ni_historial(caplog):
    clock = Clock()
    cache = recommendation_cache.InMemoryCache(clock=clock)
    with caplog.at_level("INFO", logger="uvicorn.error"):
        cache.get(recommendation_cache.catalogo_cache_key())
        cache.set(recommendation_cache.catalogo_cache_key(), [evento(1)], 1)
        cache.get(recommendation_cache.catalogo_cache_key())
        clock.value = 2
        cache.get(recommendation_cache.catalogo_cache_key())
        cache.set(recommendation_cache.catalogo_cache_key(), [evento(1)], 60)
        cache.invalidate(recommendation_cache.catalogo_cache_key())

    mensajes = "\n".join(record.getMessage() for record in caplog.records)
    assert "event=miss" in mensajes
    assert "event=hit" in mensajes
    assert "event=expired" in mensajes
    assert "event=invalidated" in mensajes
    assert "cache_type=catalog" in mensajes
    assert "jwt" not in mensajes.casefold()
    assert "Evento 1" not in mensajes
