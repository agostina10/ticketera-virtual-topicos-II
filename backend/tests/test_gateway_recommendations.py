from datetime import datetime, timezone

import httpx
import pytest
from fastapi import HTTPException

from gateway import recommendation_cache, recommendations


AHORA = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)


def evento(evento_id, *, categoria="Música", ciudad="CABA", fecha="2026-12-20T20:00:00", estado="publicado"):
    return {
        "id": evento_id,
        "nombre": f"Evento {evento_id}",
        "categoria": categoria,
        "ciudad": ciudad,
        "fecha": fecha,
        "estado": estado,
    }


def test_ranking_infiere_preferencias_y_aplica_desempates_estables():
    eventos = [
        evento(10, categoria="Música", ciudad="CABA"),
        evento(11, categoria="Teatro", ciudad="CABA", fecha="2026-12-15T20:00:00"),
        evento(12, categoria="Música", ciudad="Rosario", fecha="2026-12-15T20:00:00"),
        evento(13, categoria="Música", ciudad="CABA", fecha="2026-12-18T20:00:00"),
    ]
    compras = [{"evento_id": 10, "activa": True}]
    resultado = recommendations.rankear_recomendaciones(
        eventos,
        compras,
        {"10": True, "11": True, "12": True, "13": True},
        AHORA,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == [13, 11, 12]
    assert resultado[0].motivo == "Coincide con categorías y ciudades de tus compras anteriores"


@pytest.mark.parametrize(
    ("comprado", "candidatas", "esperados", "motivo"),
    [
        (
            evento(1, categoria=" Música ", ciudad="CABA"),
            [
                evento(3, categoria="MÚSICA", ciudad="Rosario", fecha="2026-12-15T20:00:00"),
                evento(2, categoria="música", ciudad="Córdoba", fecha="2026-12-15T20:00:00"),
            ],
            [2, 3],
            "Coincide con categorías de tus compras anteriores",
        ),
        (
            evento(1, categoria="Música", ciudad=" La   Plata "),
            [
                evento(3, categoria="Teatro", ciudad="LA PLATA", fecha="2026-12-15T20:00:00"),
                evento(2, categoria="Comedia", ciudad="la plata", fecha="2026-12-15T20:00:00"),
            ],
            [2, 3],
            "Coincide con ciudades de tus compras anteriores",
        ),
    ],
)
def test_ranking_normaliza_preferencias_individuales_y_desempata_por_id(
    comprado,
    candidatas,
    esperados,
    motivo,
):
    resultado = recommendations.rankear_recomendaciones(
        [comprado, *candidatas],
        [{"evento_id": 1, "activa": True}],
        {"1": True, "2": True, "3": True},
        AHORA,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == esperados
    assert all(recomendacion.motivo == motivo for recomendacion in resultado)


def test_ranking_excluye_comprados_no_publicados_agotados_vencidos_y_eventos_historicos_ausentes():
    eventos = [
        evento(1),
        evento(2, estado="borrador"),
        evento(3),
        evento(4, fecha="2026-12-01T20:00:00"),
        evento(5, categoria="Teatro", ciudad="La Plata"),
        evento(6, fecha="2026-12-07T12:00:00+00:00"),
    ]
    compras = [
        {"evento_id": 1, "activa": True},
        {"evento_id": 99, "activa": True},
    ]
    resultado = recommendations.rankear_recomendaciones(
        eventos,
        compras,
        {"1": True, "2": True, "3": False, "4": True, "5": True, "6": True},
        AHORA,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == [5]
    assert resultado[0].motivo == "Evento próximo disponible"


def test_ranking_expone_disponibilidad_confirmada_para_la_tarjeta_de_recomendacion():
    eventos = [evento(1), evento(2)]

    resultado = recommendations.rankear_recomendaciones(
        eventos,
        [],
        {"1": True, "2": False},
        AHORA,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == [1]
    assert resultado[0].evento["disponible"] is True


def test_cold_start_usa_fecha_e_identificador_y_devuelve_vacio_solo_sin_elegibles():
    eventos = [
        evento(3, fecha="2026-12-10T20:00:00"),
        evento(2, fecha="2026-12-10T20:00:00"),
        evento(1, fecha="2026-12-09T20:00:00"),
    ]
    resultado = recommendations.rankear_recomendaciones(
        eventos,
        [],
        {"1": True, "2": True, "3": True},
        AHORA,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == [1, 2, 3]
    assert all(recomendacion.motivo == "Evento próximo disponible" for recomendacion in resultado)
    assert recommendations.rankear_recomendaciones(eventos, [], {"1": False, "2": False, "3": False}, AHORA) == []


def test_clientes_http_reutilizan_contratos_y_reenvian_jwt(monkeypatch):
    solicitudes = []

    class Respuesta:
        def __init__(self, contenido):
            self.status_code = 200
            self._contenido = contenido

        def json(self):
            return self._contenido

    class Cliente:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def get(self, url, headers=None, params=None):
            solicitudes.append((url, headers, params))
            if url.endswith("/eventos"):
                return Respuesta({"eventos": [evento(1), evento(2, categoria="Teatro")]})
            if url.endswith("/compras/mias"):
                return Respuesta({"compras": [{"evento_id": 1, "activa": True}]})
            return Respuesta({
                "disponibilidad": {"1": True, "2": True},
                "entradas_disponibles": {"1": 4, "2": 2},
            })

    monkeypatch.setattr(recommendations.httpx, "Client", Cliente)
    resultado = recommendations.recomponer_recomendaciones(
        "http://catalogo.test/",
        "http://ventas.test/",
        "jwt-prueba",
        AHORA,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == [2]
    assert solicitudes == [
        ("http://catalogo.test/eventos", None, None),
        ("http://ventas.test/compras/mias", {"Authorization": "Bearer jwt-prueba"}, None),
        ("http://ventas.test/eventos/disponibilidad", None, {"ids": [1, 2]}),
    ]


@pytest.mark.parametrize(
    ("error", "status"),
    [(httpx.ReadTimeout("timeout"), 504), (httpx.ConnectError("down"), 503)],
)
def test_clientes_http_traducen_fallos_de_upstream(monkeypatch, error, status):
    class Cliente:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def get(self, *_args, **_kwargs):
            raise error

    monkeypatch.setattr(recommendations.httpx, "Client", Cliente)

    with pytest.raises(HTTPException) as exception:
        recommendations.consultar_catalogo_publicado("http://catalogo.test")

    assert exception.value.status_code == status


def test_ttl_vencidos_recomponen_con_catalogo_y_ventas_por_http(monkeypatch):
    class Clock:
        def __init__(self):
            self.value = 0.0

        def __call__(self):
            return self.value

    clock = Clock()
    cache = recommendation_cache.InMemoryCache(clock=clock)
    solicitudes = []

    class Respuesta:
        status_code = 200

        def __init__(self, contenido):
            self._contenido = contenido

        def json(self):
            return self._contenido

    class Cliente:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def get(self, url, headers=None, params=None):
            solicitudes.append((url, headers, params))
            if url.endswith("/eventos"):
                return Respuesta({"eventos": [evento(1), evento(2, categoria="Teatro")]})
            if url.endswith("/compras/mias"):
                return Respuesta({"compras": [{"evento_id": 1, "activa": True}]})
            return Respuesta({
                "disponibilidad": {"1": True, "2": True},
                "entradas_disponibles": {"1": 4, "2": 2},
            })

    monkeypatch.setattr(recommendations.httpx, "Client", Cliente)

    primera = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test",
        "http://ventas.test",
        "jwt-prueba",
        42,
        ahora=AHORA,
        cache=cache,
    )
    clock.value = recommendation_cache.CATALOGO_TTL_SECONDS + 1
    segunda = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test",
        "http://ventas.test",
        "jwt-prueba",
        42,
        ahora=AHORA,
        cache=cache,
    )

    assert [recomendacion.evento["id"] for recomendacion in primera] == [2]
    assert segunda == primera
    assert solicitudes == [
        ("http://catalogo.test/eventos", None, None),
        ("http://ventas.test/compras/mias", {"Authorization": "Bearer jwt-prueba"}, None),
        ("http://ventas.test/eventos/disponibilidad", None, {"ids": [1, 2]}),
        ("http://catalogo.test/eventos", None, None),
        ("http://ventas.test/compras/mias", {"Authorization": "Bearer jwt-prueba"}, None),
        ("http://ventas.test/eventos/disponibilidad", None, {"ids": [1, 2]}),
    ]


def test_ranking_usa_solo_compras_activas_para_exclusion_y_preferencias():
    eventos = [
        evento(1, categoria="Música", ciudad="CABA"),
        evento(2, categoria="Música", ciudad="CABA", fecha="2026-12-21T20:00:00"),
        evento(3, categoria="Teatro", ciudad="Rosario", fecha="2026-12-22T20:00:00"),
    ]

    resultado = recommendations.rankear_recomendaciones(
        eventos,
        [{"evento_id": 1, "activa": False}],
        {"1": 2, "2": 2, "3": 2},
        AHORA,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == [1, 2, 3]
    assert all(
        recomendacion.motivo == "Evento próximo disponible"
        for recomendacion in resultado
    )


@pytest.mark.parametrize(
    "compras, esperado",
    [
        pytest.param(
            [{"evento_id": 1, "activa": True}],
            [2],
            id="compra-activa",
        ),
        pytest.param(
            [
                {"evento_id": 1, "activa": False},
                {"evento_id": 1, "activa": False},
            ],
            [1, 2],
            id="devolucion-total",
        ),
        pytest.param(
            [
                {"evento_id": 1, "activa": False},
                {"evento_id": 1, "activa": True},
            ],
            [2],
            id="devolucion-parcial",
        ),
        pytest.param(
            [{"evento_id": 1, "activa": True, "devolucion": {"estado": "pendiente"}}],
            [2],
            id="devolucion-pendiente",
        ),
        pytest.param(
            [{"evento_id": 1, "activa": True, "devolucion": {"estado": "rechazada"}}],
            [2],
            id="devolucion-rechazada",
        ),
    ],
)
def test_ranking_aplica_semantica_de_compra_activa_por_estado_de_devolucion(
    compras,
    esperado,
):
    resultado = recommendations.rankear_recomendaciones(
        [evento(1), evento(2, fecha="2026-12-21T20:00:00")],
        compras,
        {"1": 2, "2": 2},
        AHORA,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == esperado