import importlib
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def gateway(monkeypatch):
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "clave-secreta-de-prueba-con-longitud-suficiente",
    )
    monkeypatch.setenv("VENTAS_URL", "http://ventas.test/")

    module = importlib.import_module("gateway.main")
    database = importlib.import_module("gateway.database")

    monkeypatch.setattr(
        database,
        "obtener_usuario_vigente",
        lambda usuario_id: {
            "activo": True,
            "rol": {
                42: "cliente",
                43: "event_owner",
                44: "administrador",
            }[usuario_id],
        },
    )

    monkeypatch.setattr(module, "VENTAS_URL", "http://ventas.test/")

    with TestClient(module.app) as client:
        yield client, module

def crear_token(rol="cliente"):
    seguridad = importlib.import_module("app.seguridad")
    usuario_id = {
        "cliente": 42,
        "event_owner": 43,
        "administrador": 44,
    }[rol]
    return seguridad.generar_token(usuario_id, rol)


def instalar_cliente_http(monkeypatch, module, respuesta=None, error=None):
    solicitudes = []

    class FakeResponse:
        def __init__(self, status_code, contenido):
            self.status_code = status_code
            self.contenido = contenido

        def json(self):
            if isinstance(self.contenido, Exception):
                raise self.contenido
            return self.contenido

    class FakeClient:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def post(self, url, headers, json):
            solicitudes.append({
                "url": url,
                "headers": headers,
                "json": json,
            })
            if error is not None:
                raise error
            return FakeResponse(*respuesta)

    monkeypatch.setattr(module.httpx, "Client", FakeClient)
    return solicitudes


def test_proxy_reenvia_jwt_y_payload_y_conserva_respuesta_201(
    gateway,
    monkeypatch,
):
    client, module = gateway
    contenido = {
        "mensaje": "Compra registrada correctamente",
        "compra": {"id": 91, "operation_id": "op-91"},
    }
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        respuesta=(201, contenido),
    )
    token = crear_token()
    payload = {
        "operation_id": "op-91",
        "evento_id": 25,
        "asiento_id": 38,
    }

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )

    assert respuesta.status_code == 201
    assert respuesta.json() == contenido
    assert solicitudes == [{
        "url": "http://ventas.test/compras",
        "headers": {"Authorization": f"Bearer {token}"},
        "json": payload,
    }]


@pytest.mark.parametrize("status_code", [200, 201])
def test_compra_confirmada_invalida_solo_recomendaciones_del_cliente(
    gateway,
    monkeypatch,
    status_code,
):
    client, module = gateway
    instalar_cliente_http(
        monkeypatch,
        module,
        respuesta=(status_code, {"mensaje": "Compra confirmada", "compra": {}}),
    )
    clientes_invalidados = []
    monkeypatch.setattr(
        module,
        "invalidar_recomendaciones_cliente",
        lambda cliente_id: clientes_invalidados.append(cliente_id),
    )

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json={"operation_id": "op-cache", "evento_id": 25, "asiento_id": 38},
    )

    assert respuesta.status_code == status_code
    assert clientes_invalidados == [42]


def test_compra_no_confirmada_no_invalida_recomendaciones(gateway, monkeypatch):
    client, module = gateway
    instalar_cliente_http(monkeypatch, module, respuesta=(409, {"detail": "Sin disponibilidad"}))
    clientes_invalidados = []
    monkeypatch.setattr(module, "invalidar_recomendaciones_cliente", lambda cliente_id: clientes_invalidados.append(cliente_id))

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json={"operation_id": "op-cache", "evento_id": 25, "asiento_id": 38},
    )

    assert respuesta.status_code == 409
    assert clientes_invalidados == []


@pytest.mark.parametrize(
    ("status_code", "mensaje"),
    [
        (200, "Compra existente devuelta"),
        (409, "El asiento no está disponible"),
        (422, "Solicitud inválida"),
        (503, "Ventas no disponible"),
        (504, "Catálogo tardó demasiado"),
    ],
)
def test_proxy_preserva_respuestas_de_ventas(
    gateway,
    monkeypatch,
    status_code,
    mensaje,
):
    client, module = gateway
    contenido = {"detail": mensaje} if status_code >= 400 else {
        "mensaje": mensaje,
        "compra": {"id": 91, "idempotente": status_code == 200},
    }
    instalar_cliente_http(
        monkeypatch,
        module,
        respuesta=(status_code, contenido),
    )

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json={
            "operation_id": "op-91",
            "evento_id": 25,
            "zona_id": 38,
        },
    )

    assert respuesta.status_code == status_code
    assert respuesta.json() == contenido


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (
            httpx.ReadTimeout("timeout"),
            504,
            "El servicio de Ventas tardó demasiado en responder",
        ),
        (
            httpx.ConnectError("unavailable"),
            503,
            "El servicio de Ventas no está disponible",
        ),
    ],
)
def test_proxy_traduce_timeout_y_fallo_de_conexion(
    gateway,
    monkeypatch,
    error,
    status_code,
    detail,
):
    client, module = gateway
    instalar_cliente_http(monkeypatch, module, error=error)

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json={
            "operation_id": "op-91",
            "evento_id": 25,
            "asiento_id": 38,
        },
    )

    assert respuesta.status_code == status_code
    assert respuesta.json()["detail"] == detail


def test_proxy_convierte_error_500_de_ventas_en_503(gateway, monkeypatch):
    client, module = gateway
    instalar_cliente_http(
        monkeypatch,
        module,
        respuesta=(500, {"detail": "internal error"}),
    )

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json={
            "operation_id": "op-91",
            "evento_id": 25,
            "asiento_id": 38,
        },
    )

    assert respuesta.status_code == 503
    assert respuesta.json()["detail"] == "El servicio de Ventas devolvió un error"


def test_proxy_rechaza_roles_no_cliente_sin_contactar_ventas(
    gateway,
    monkeypatch,
):
    client, module = gateway
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        respuesta=(201, {}),
    )

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token('event_owner')}"},
        json={
            "operation_id": "op-91",
            "evento_id": 25,
            "asiento_id": 38,
        },
    )

    assert respuesta.status_code == 403
    assert solicitudes == []


def test_proxy_rechaza_jwt_invalido_sin_contactar_ventas(
    gateway,
    monkeypatch,
):
    client, module = gateway
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        respuesta=(201, {}),
    )

    respuesta = client.post(
        "/compras",
        headers={"Authorization": "Bearer token-invalido"},
        json={
            "operation_id": "op-91",
            "evento_id": 25,
            "asiento_id": 38,
        },
    )

    assert respuesta.status_code == 401
    assert solicitudes == []


def test_proxy_rechaza_jwt_vencido_sin_contactar_ventas(
    gateway,
    monkeypatch,
):
    client, module = gateway
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        respuesta=(201, {}),
    )
    token_vencido = jwt.encode(
        {
            "sub": "42",
            "rol": "cliente",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        "clave-secreta-de-prueba-con-longitud-suficiente",
        algorithm="HS256",
    )

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {token_vencido}"},
        json={
            "operation_id": "op-expired",
            "evento_id": 25,
            "asiento_id": 38,
        },
    )

    assert respuesta.status_code == 401
    assert respuesta.json()["detail"] == "Token inválido o vencido"
    assert solicitudes == []


def test_gateway_cliente_solicita_devolucion_y_preserva_contrato(gateway, monkeypatch):
    client, module = gateway
    llamadas = []
    monkeypatch.setattr(
        module,
        "_solicitar_servicio",
        lambda metodo, url, token, cuerpo=None: (
            llamadas.append((metodo, url, token, cuerpo))
            or type("Response", (), {"status_code": 201, "json": lambda self: {"devolucion": {"id": 9}}})()
        ),
    )
    token = crear_token()
    payload = {"operation_id": "dev-9", "compra_ids": [71], "motivo": "Cambio de planes"}

    respuesta = client.post("/devoluciones", headers={"Authorization": f"Bearer {token}"}, json=payload)

    assert respuesta.status_code == 201
    assert respuesta.json() == {"devolucion": {"id": 9}}
    assert llamadas == [("POST", "http://ventas.test/devoluciones", token, payload)]


def test_gateway_rechaza_rol_incorrecto_para_devoluciones_sin_contactar_ventas(gateway, monkeypatch):
    client, module = gateway
    llamadas = []
    monkeypatch.setattr(module, "_solicitar_servicio", lambda *_: llamadas.append(True))

    respuesta = client.post(
        "/devoluciones",
        headers={"Authorization": f"Bearer {crear_token('event_owner')}"},
        json={"operation_id": "dev-9", "compra_ids": [71], "motivo": "Cambio"},
    )

    assert respuesta.status_code == 403
    assert llamadas == []


@pytest.mark.parametrize("decision", ["aprobada", "rechazada"])
def test_gateway_decision_administrativa_invalida_solo_si_es_aprobada(gateway, monkeypatch, decision):
    client, module = gateway
    invalidados = []
    monkeypatch.setattr(
        module,
        "_solicitar_servicio",
        lambda *_: type("Response", (), {"status_code": 200, "json": lambda self: {"devolucion": {"id": 9, "cliente_id": 42, "estado": decision}}})(),
    )
    monkeypatch.setattr(module, "invalidar_recomendaciones_cliente", lambda cliente_id: invalidados.append(cliente_id))

    respuesta = client.patch(
        "/administrador/devoluciones/9",
        headers={"Authorization": f"Bearer {crear_token('administrador')}"},
        json={"decision": decision, "motivo": "Revisada"},
    )

    assert respuesta.status_code == 200
    assert invalidados == ([42] if decision == "aprobada" else [])


def test_gateway_aprobacion_invalida_una_cache_de_recomendaciones_poblada(gateway, monkeypatch):
    client, module = gateway
    recommendations = importlib.import_module("gateway.recommendations")
    cache_module = importlib.import_module("gateway.recommendation_cache")
    cache = cache_module.InMemoryCache()
    clave = cache_module.recommendations_cache_key(42, 10)
    cache.set(clave, ["resultado-anterior"], 60)
    monkeypatch.setattr(
        module,
        "_solicitar_servicio",
        lambda *_: type("Response", (), {"status_code": 200, "json": lambda self: {"devolucion": {"cliente_id": 42, "estado": "aprobada"}}})(),
    )
    monkeypatch.setattr(
        module,
        "invalidar_recomendaciones_cliente",
        lambda cliente_id: recommendations.invalidar_recomendaciones_cliente(cliente_id, cache),
    )

    respuesta = client.patch(
        "/administrador/devoluciones/9",
        headers={"Authorization": f"Bearer {crear_token('administrador')}"},
        json={"decision": "aprobada", "motivo": "Revisada"},
    )

    assert respuesta.status_code == 200
    assert cache.get(clave) is None


def test_frontends_devoluciones_exponen_flujos_cliente_y_administrador():
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[2] / "mockups"
    compras = (raiz / "mis-compras.html").read_text(encoding="utf-8")
    administracion = (raiz / "usuarios.html").read_text(encoding="utf-8")

    assert "/devoluciones" in compras
    assert "Solicitar devolución" in compras
    assert "reintegro" in compras
    assert "confirm(" in compras
    assert "Devoluciones pendientes" in administracion
    assert "/administrador/devoluciones" in administracion
    assert "Aprobar" in administracion and "Rechazar" in administracion
