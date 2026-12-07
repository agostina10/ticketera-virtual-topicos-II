import importlib
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def gateway(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_gateway_test",
    )
    monkeypatch.setenv(
        "GATEWAY_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_gateway_test",
    )
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "clave-secreta-de-prueba-con-longitud-suficiente",
    )
    monkeypatch.setenv("VENTAS_URL", "http://ventas.test/")

    module = importlib.import_module("gateway.main")
    monkeypatch.setattr(module, "VENTAS_URL", "http://ventas.test/")

    with TestClient(module.app) as client:
        yield client, module


def crear_token(rol="cliente"):
    seguridad = importlib.import_module("app.seguridad")
    return seguridad.generar_token(42, rol)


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
