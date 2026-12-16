from time import sleep, monotonic
from concurrent.futures import ThreadPoolExecutor

from gateway.fakeredis_cache import FakeRedisCache


def test_fakeredis_almacena_y_recupera_datos():
    cache = FakeRedisCache()
    assert cache.read("evento:1").state == "miss"

    datos = {"id": 1, "disponible": True}
    cache.set("evento:1", datos, 60)

    assert cache.get("evento:1") == datos
    assert cache.read("evento:1").state == "hit"


def test_fakeredis_vencimiento_ttl():
    cache = FakeRedisCache()
    cache.set("evento:1", {"id": 1}, 1)
    assert cache.read("evento:1").state == "hit"

    limite = monotonic() + 3
    while monotonic() < limite:
        resultado = cache.read("evento:1")
        if resultado.state == "expired":
            break
        sleep(0.05)

    assert resultado.state == "expired"
    assert resultado.value is None
    assert cache.read("evento:1").state == "miss"


def test_fakeredis_invalidacion_individual():
    cache = FakeRedisCache()
    cache.set("evento:1", {"id": 1}, 60)

    assert cache.invalidate("evento:1") is True
    assert cache.get("evento:1") is None
    assert cache.invalidate("evento:1") is False


def test_fakeredis_invalidacion_por_prefijo():
    cache = FakeRedisCache()
    cache.set("recomendaciones:1", [1], 60)
    cache.set("recomendaciones:2", [2], 60)
    cache.set("catalogo", [3], 60)

    assert cache.invalidate_prefix("recomendaciones:") == 2
    assert cache.get("recomendaciones:1") is None
    assert cache.get("recomendaciones:2") is None
    assert cache.get("catalogo") == [3]


def test_fakeredis_limite_lru():
    cache = FakeRedisCache(max_entries=2)
    cache.set("a", 1, 60)
    cache.set("b", 2, 60)

    assert cache.get("a") == 1
    cache.set("c", 3, 60)

    assert len(cache) == 2
    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3


def test_fakeredis_acceso_concurrente():
    cache = FakeRedisCache(max_entries=100)

    def operacion(i):
        clave = f"evento:{i}"
        cache.set(clave, {"id": i}, 60)
        return cache.get(clave)

    with ThreadPoolExecutor(max_workers=10) as executor:
        resultados = list(executor.map(operacion, range(50)))

    assert resultados == [{"id": i} for i in range(50)]
    assert len(cache) == 50
