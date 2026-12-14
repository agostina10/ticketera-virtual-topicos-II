import importlib

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient


@pytest.fixture
def gateway(monkeypatch):
    monkeypatch.setenv(
        "GATEWAY_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_gateway_test",
    )
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "clave-secreta-de-prueba-con-longitud-suficiente",
    )

    module = importlib.import_module("gateway.main")
    database = importlib.import_module("gateway.database")

    monkeypatch.setattr(
        database,
        "obtener_usuario_vigente",
        lambda usuario_id: {
            "id": usuario_id,
            "rol": "cliente" if usuario_id == 42 else "event_owner",
            "activo": True,
        } if usuario_id in (42, 43) else None,
    )

    monkeypatch.setattr(module, "CATALOGO_URL", "http://catalogo.test")
    monkeypatch.setattr(module, "VENTAS_URL", "http://ventas.test")

    with TestClient(module.app) as client:
        yield client, module


def crear_token(rol="cliente"):
    seguridad = importlib.import_module("app.seguridad")
    usuario_id = 42 if rol == "cliente" else 43
    return seguridad.generar_token(usuario_id, rol)


def recomendacion(evento_id=71):
    recommendations = importlib.import_module("gateway.recommendations")
    return recommendations.Recomendacion(
        evento={"id": evento_id, "nombre": "Concierto", "disponible": True},
        motivo="Evento próximo disponible",
    )


def test_endpoint_recomendaciones_devuelve_contrato_y_limite(gateway, monkeypatch):
    client, module = gateway
    llamadas = []
    monkeypatch.setattr(
        module,
        "recomponer_recomendaciones_cacheadas",
        lambda catalogo, ventas, token, cliente_id, limite: (
            llamadas.append((catalogo, ventas, token, cliente_id, limite))
            or [recomendacion()]
        ),
    )
    token = crear_token()

    respuesta = client.get(
        "/recomendaciones/mias?limite=4",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "limite": 4,
        "recomendaciones": [{
            "evento": {"id": 71, "nombre": "Concierto", "disponible": True},
            "motivo": "Evento próximo disponible",
        }],
        "cache": {
            "catalogo_ttl_segundos": 120,
            "recomendaciones_ttl_segundos": 60,
        },
    }
    assert llamadas == [("http://catalogo.test", "http://ventas.test", token, 42, 4)]


@pytest.mark.parametrize("headers,status", [({}, 401), ({"Authorization": "Bearer invalido"}, 401)])
def test_endpoint_recomendaciones_rechaza_sesion_invalida_sin_recomponer(gateway, monkeypatch, headers, status):
    client, module = gateway
    llamadas = []
    monkeypatch.setattr(module, "recomponer_recomendaciones_cacheadas", lambda *_: llamadas.append(True))

    respuesta = client.get("/recomendaciones/mias", headers=headers)

    assert respuesta.status_code == status
    assert llamadas == []


def test_endpoint_recomendaciones_rechaza_otro_rol_sin_recomponer(gateway, monkeypatch):
    client, module = gateway
    llamadas = []
    monkeypatch.setattr(module, "recomponer_recomendaciones_cacheadas", lambda *_: llamadas.append(True))

    respuesta = client.get(
        "/recomendaciones/mias",
        headers={"Authorization": f"Bearer {crear_token('event_owner')}"},
    )

    assert respuesta.status_code == 403
    assert llamadas == []


def test_endpoint_recomendaciones_valida_limite_sin_recomponer(gateway, monkeypatch):
    client, module = gateway
    llamadas = []
    monkeypatch.setattr(module, "recomponer_recomendaciones_cacheadas", lambda *_: llamadas.append(True))

    respuesta = client.get(
        "/recomendaciones/mias?limite=51",
        headers={"Authorization": f"Bearer {crear_token()}"},
    )

    assert respuesta.status_code == 422
    assert llamadas == []


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (HTTPException(503, "Ventas no disponible"), 503),
        (HTTPException(504, "Ventas tardó demasiado"), 504),
    ],
)
def test_endpoint_recomendaciones_preserva_errores_de_upstream(gateway, monkeypatch, error, status):
    client, module = gateway

    def fallar(*_):
        raise error

    monkeypatch.setattr(module, "recomponer_recomendaciones_cacheadas", fallar)
    respuesta = client.get(
        "/recomendaciones/mias",
        headers={"Authorization": f"Bearer {crear_token()}"},
    )

    assert respuesta.status_code == status


def test_cache_hit_revalida_historial_y_disponibilidad(monkeypatch):
    recommendations = importlib.import_module("gateway.recommendations")
    cache_module = importlib.import_module("gateway.recommendation_cache")
    cache = cache_module.InMemoryCache()
    cached = [recomendacion(71)]
    cache.set(cache_module.recommendations_cache_key(42, 10), cached, 60)
    llamadas = []
    monkeypatch.setattr(
        recommendations,
        "consultar_historial_propio",
        lambda _url, _token: llamadas.append("historial") or [{"evento_id": 71, "activa": True}],
    )
    monkeypatch.setattr(
        recommendations,
        "consultar_disponibilidad_consolidada",
        lambda _url, ids: llamadas.append(("disponibilidad", ids)) or {"71": 0},
    )

    resultado = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test",
        "http://ventas.test",
        "jwt-prueba",
        42,
        10,
        cache=cache,
    )

    assert resultado == []
    assert llamadas == ["historial", ("disponibilidad", [71])]


def test_cache_hit_expone_disponibilidad_vigente_para_la_etiqueta(monkeypatch):
    recommendations = importlib.import_module("gateway.recommendations")
    cache_module = importlib.import_module("gateway.recommendation_cache")
    cache = cache_module.InMemoryCache()
    cache.set(
        cache_module.recommendations_cache_key(42, 10),
        [recommendations.Recomendacion(
            evento={
                "id": 71,
                "nombre": "Concierto",
                "fecha": "2027-01-01T20:00:00+00:00",
                "estado": "publicado",
            },
            motivo="Evento próximo disponible",
        )],
        60,
    )
    monkeypatch.setattr(recommendations, "consultar_historial_propio", lambda *_: [])
    monkeypatch.setattr(
        recommendations,
        "consultar_disponibilidad_consolidada",
        lambda *_: {"71": 2},
    )

    resultado = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test",
        "http://ventas.test",
        "jwt-prueba",
        42,
        10,
        cache=cache,
    )

    assert len(resultado) == 1
    assert resultado[0].evento["disponible"] is True
    assert resultado[0].evento["entradas_disponibles"] == 2


def test_cache_hit_revalida_compra_devuelta_como_elegible(monkeypatch):
    recommendations = importlib.import_module("gateway.recommendations")
    cache_module = importlib.import_module("gateway.recommendation_cache")
    cache = cache_module.InMemoryCache()
    cache.set(
        cache_module.recommendations_cache_key(42, 10),
        [recommendations.Recomendacion(
            evento={
                "id": 71,
                "nombre": "Concierto",
                "fecha": "2027-01-01T20:00:00+00:00",
                "estado": "publicado",
            },
            motivo="Evento próximo disponible",
        )],
        60,
    )
    monkeypatch.setattr(
        recommendations,
        "consultar_historial_propio",
        lambda *_: [{"evento_id": 71, "activa": False}],
    )
    monkeypatch.setattr(
        recommendations,
        "consultar_disponibilidad_consolidada",
        lambda *_: {"71": 2},
    )

    resultado = recommendations.recomponer_recomendaciones_cacheadas(
        "http://catalogo.test",
        "http://ventas.test",
        "jwt-prueba",
        42,
        10,
        cache=cache,
    )

    assert [recomendacion.evento["id"] for recomendacion in resultado] == [71]


def test_frontend_eventos_contiene_secciones_y_carga_no_bloqueante():
    from pathlib import Path

    contenido = (Path(__file__).resolve().parents[2] / "mockups" / "index.html").read_text(encoding="utf-8")

    assert 'id="recommendations-section"' in contenido
    assert "Recomendados para vos" in contenido
    assert "Descubrí eventos seleccionados según tus intereses." in contenido
    assert "Todos los eventos" in contenido
    assert "recomendaciones/mias" in contenido
    assert "function badgeDisponibilidad(cantidad)" in contenido
    assert "Entradas disponibles" in contenido
    assert "¡Últimas ${cantidad} entradas!" in contenido
    assert "¡Última entrada!" in contenido
    assert "Entradas agotadas" in contenido
    assert "availability-available" in contenido
    assert "availability-low" in contenido
    assert "availability-sold-out" in contenido
    assert "badgeDisponibilidad(evento.entradas_disponibles)" in contenido
    assert "Number.isInteger(evento.entradas_disponibles)" in contenido
    assert "evento.disponible !== (evento.entradas_disponibles > 0)" in contenido
    assert "cargarRecomendaciones();" in contenido
    assert "cargarEventos();" in contenido