import importlib

import httpx
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def gateway(monkeypatch):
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
            "activo": True,
            "rol": {
                42: "event_owner",
                43: "cliente",
                44: "administrador",
            }[usuario_id],
        },
    )

    monkeypatch.setattr(module, "CATALOGO_URL", "http://catalogo.test")
    monkeypatch.setattr(module, "VENTAS_URL", "http://ventas.test")

    with TestClient(module.app) as client:
        yield client, module


def crear_token(rol="event_owner"):
    seguridad = importlib.import_module("app.seguridad")
    usuario_id = {
        "event_owner": 42,
        "cliente": 43,
        "administrador": 44,
    }[rol]
    return seguridad.generar_token(usuario_id, rol)

class FakeResponse:
    def __init__(self, status_code, content=None):
        self.status_code = status_code
        self.content = content

    def json(self):
        if isinstance(self.content, Exception):
            raise self.content
        return self.content

    def raise_for_status(self):
        pass


def instalar_cliente_http(monkeypatch, module, respuestas):
    solicitudes = []
    respuestas = iter(respuestas)

    class FakeClient:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def request(self, method, url, headers, json):
            solicitudes.append({
                "method": method,
                "url": url,
                "headers": headers,
                "json": json,
            })
            respuesta = next(respuestas)
            if isinstance(respuesta, Exception):
                raise respuesta
            return respuesta

    monkeypatch.setattr(module.httpx, "Client", FakeClient)
    return solicitudes


def cuerpo_evento(con_inventario=True):
    evento = {
        "nombre": "Concierto",
        "descripcion": "En vivo",
        "fecha": "2027-01-01T20:00:00",
        "lugar": "Teatro",
    }
    if con_inventario:
        evento["asientos"] = [" A1 "]
        evento["zonas"] = [{"nombre": " General ", "capacidad": 3}]
    return evento


def test_gateway_coordina_borrador_e_inventario(gateway, monkeypatch):
    client, module = gateway
    jwt = crear_token()
    evento = {
        "mensaje": "Evento creado correctamente",
        "id": 71,
        "nombre": "Concierto",
        "estado": "borrador",
    }
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        [
            FakeResponse(201, evento),
            FakeResponse(201, {"evento_id": 71}),
        ],
    )

    respuesta = client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {jwt}"},
        json=cuerpo_evento(),
    )

    assert respuesta.status_code == 201
    assert respuesta.json() == evento
    assert solicitudes == [
        {
            "method": "POST",
            "url": "http://catalogo.test/eventos",
            "headers": {"Authorization": f"Bearer {jwt}"},
            "json": {
                "nombre": "Concierto",
                "descripcion": "En vivo",
                "fecha": "2027-01-01T20:00:00",
                "lugar": "Teatro",
                "ciudad": "CABA",
                "categoria": "Música en vivo",
                "precio": 150.0,
                "imagen": None,
                "capacidad": 100,
                "modalidad": "numerada",
            },
        },
        {
            "method": "POST",
            "url": "http://ventas.test/interno/eventos/71/inventario",
            "headers": {"Authorization": f"Bearer {jwt}"},
            "json": {
                "asientos": ["A1"],
                "zonas": [{
                    "nombre": "General",
                    "capacidad": 3,
                    "precio_unitario": 150.0,
                }],
            },
        },
    ]


def test_listado_de_eventos_se_enruta_y_conserva_el_contrato(
    gateway,
    monkeypatch,
):
    client, module = gateway
    contenido = {
        "total": 1,
        "eventos": [{"id": 71, "nombre": "Concierto"}],
    }
    solicitudes = []

    class FakeClient:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def get(self, url, params=None):
            solicitudes.append((url, params))
            if url == "http://catalogo.test/eventos":
                return FakeResponse(200, contenido)
            return FakeResponse(200, {
                "disponibilidad": {"71": True},
                "entradas_disponibles": {"71": 6},
            })

    monkeypatch.setattr(module.httpx, "Client", FakeClient)

    respuesta = client.get("/eventos")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "total": 1,
        "eventos": [{
            "id": 71,
            "nombre": "Concierto",
            "disponible": True,
            "entradas_disponibles": 6,
        }],
    }
    assert solicitudes == [
        ("http://catalogo.test/eventos", None),
        ("http://ventas.test/eventos/disponibilidad", {"ids": [71]}),
    ]


@pytest.mark.parametrize("inventario", [
    {"disponibilidad": {"71": True}},
    {"disponibilidad": {"71": True}, "entradas_disponibles": {"71": -1}},
    {"disponibilidad": {"71": False}, "entradas_disponibles": {"71": 1}},
])
def test_listado_rechaza_cantidades_de_ventas_invalidas(gateway, monkeypatch, inventario):
    client, module = gateway

    class Cliente:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def get(self, url, params=None):
            if url == "http://catalogo.test/eventos":
                return FakeResponse(200, {"total": 1, "eventos": [{"id": 71}]})
            return FakeResponse(200, inventario)

    monkeypatch.setattr(module.httpx, "Client", Cliente)

    respuesta = client.get("/eventos")

    assert respuesta.status_code == 503


def test_gateway_reenvia_compra_agrupada_a_ventas(gateway, monkeypatch):
    client, module = gateway
    solicitudes = []
    respuesta_ventas = {
        "mensaje": "Compra registrada correctamente",
        "compra": {"operation_id": "op-grupo", "total": 890.0},
    }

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
            return FakeResponse(201, respuesta_ventas)

    monkeypatch.setattr(module.httpx, "Client", FakeClient)
    jwt = crear_token("cliente")

    respuesta = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {jwt}"},
        json={
            "operation_id": "op-grupo",
            "evento_id": 71,
            "asiento_ids": [101, 109],
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.json() == respuesta_ventas
    assert solicitudes == [{
        "url": "http://ventas.test/compras",
        "headers": {"Authorization": f"Bearer {jwt}"},
        "json": {
            "operation_id": "op-grupo",
            "evento_id": 71,
            "asiento_ids": [101, 109],
        },
    }]


def test_fallo_de_ventas_compensa_el_borrador(gateway, monkeypatch):
    client, module = gateway
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        [
            FakeResponse(201, {
                "id": 72,
                "nombre": "Concierto",
                "estado": "borrador",
            }),
            FakeResponse(503, {"detail": "Ventas no disponible"}),
            FakeResponse(204),
        ],
    )

    respuesta = client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json=cuerpo_evento(),
    )

    assert respuesta.status_code == 503
    assert "borrador fue compensado" in respuesta.json()["detail"]
    assert [solicitud["method"] for solicitud in solicitudes] == [
        "POST",
        "POST",
        "DELETE",
    ]
    assert solicitudes[-1]["url"].endswith(
        "/interno/eventos/72/borrador"
    )


def test_timeout_y_fallo_de_compensacion_no_se_reportan_como_exito(
    gateway,
    monkeypatch,
):
    client, module = gateway
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        [
            FakeResponse(201, {
                "id": 73,
                "nombre": "Concierto",
                "estado": "borrador",
            }),
            httpx.ReadTimeout("timeout"),
            FakeResponse(503, {"detail": "Catálogo no disponible"}),
        ],
    )

    respuesta = client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json=cuerpo_evento(),
    )

    assert respuesta.status_code == 504
    assert "permanece sin publicar" in respuesta.json()["detail"]
    assert len(solicitudes) == 3


def test_creacion_sin_inventario_conserva_borrador_y_no_llama_ventas(
    gateway,
    monkeypatch,
):
    client, module = gateway
    evento = {
        "id": 74,
        "nombre": "Concierto",
        "estado": "borrador",
    }
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        [FakeResponse(201, evento)],
    )

    respuesta = client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json=cuerpo_evento(con_inventario=False),
    )

    assert respuesta.status_code == 201
    assert respuesta.json() == evento
    assert [solicitud["url"] for solicitud in solicitudes] == [
        "http://catalogo.test/eventos",
    ]


def test_creacion_permite_administrador_y_rechaza_cliente(
    gateway,
    monkeypatch,
):
    client, module = gateway
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        [FakeResponse(201, {
            "id": 80,
            "nombre": "Concierto",
            "estado": "borrador",
        })],
    )

    administrador = client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {crear_token('administrador')}"},
        json=cuerpo_evento(con_inventario=False),
    )
    cliente = client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {crear_token('cliente')}"},
        json=cuerpo_evento(con_inventario=False),
    )

    assert administrador.status_code == 201
    assert cliente.status_code == 403
    assert len(solicitudes) == 1


def test_admin_gestion_eventos_se_delega_y_otros_roles_no(
    gateway,
    monkeypatch,
):
    client, module = gateway
    listado = {"total": 1, "eventos": [{"id": 80, "estado": "borrador"}]}
    actualizado = {"id": 80, "nombre": "Nombre actualizado"}
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        [FakeResponse(200, listado), FakeResponse(200, actualizado)],
    )
    admin_headers = {
        "Authorization": f"Bearer {crear_token('administrador')}"
    }

    eventos = client.get(
        "/administrador/eventos",
        headers=admin_headers,
    )
    cambio = client.patch(
        "/administrador/eventos/80",
        headers=admin_headers,
        json={"nombre": "Nombre actualizado"},
    )
    denegada = client.get(
        "/administrador/eventos",
        headers={"Authorization": f"Bearer {crear_token('event_owner')}"},
    )

    assert eventos.status_code == 200
    assert eventos.json() == listado
    assert cambio.status_code == 200
    assert cambio.json() == actualizado
    assert denegada.status_code == 403
    assert [solicitud["method"] for solicitud in solicitudes] == [
        "GET",
        "PATCH",
    ]
    assert solicitudes[1]["url"] == (
        "http://catalogo.test/administrador/eventos/80"
    )
    assert solicitudes[1]["json"] == {"nombre": "Nombre actualizado"}


def test_publicacion_se_enruta_a_catalogo_y_rechaza_roles_incorrectos(
    gateway,
    monkeypatch,
):
    client, module = gateway
    jwt = crear_token()
    solicitudes = instalar_cliente_http(
        monkeypatch,
        module,
        [FakeResponse(200, {"id": 75, "estado": "publicado"})],
    )

    respuesta = client.patch(
        "/eventos/75/publicar",
        headers={"Authorization": f"Bearer {jwt}"},
    )
    rechazada = client.patch(
        "/eventos/75/publicar",
        headers={"Authorization": f"Bearer {crear_token('cliente')}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "publicado"
    assert rechazada.status_code == 403
    assert len(solicitudes) == 1
    assert solicitudes[0]["method"] == "PATCH"
    assert solicitudes[0]["url"] == (
        "http://catalogo.test/eventos/75/publicar"
    )


@pytest.mark.parametrize(
    ("method", "path", "role", "body"),
    [
        ("PATCH", "/eventos/75/publicar", "event_owner", None),
        ("PATCH", "/eventos/75", "event_owner", {"nombre": "Actualizado"}),
        ("PATCH", "/administrador/eventos/75", "administrador", {"nombre": "Actualizado"}),
        ("DELETE", "/eventos/75", "event_owner", None),
    ],
)
def test_cambios_confirmados_de_evento_invalidan_cache(
    gateway,
    monkeypatch,
    method,
    path,
    role,
    body,
):
    client, module = gateway
    invalidaciones = []
    monkeypatch.setattr(module, "invalidar_cache_por_cambio_evento", lambda: invalidaciones.append(True))

    class Cliente:
        def __init__(self, timeout):
            assert timeout in (5.0, 20)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def request(self, *_args, **_kwargs):
            return FakeResponse(200, {"id": 75, "estado": "publicado"})

        def delete(self, *_args, **_kwargs):
            return FakeResponse(200, {"id": 75, "estado": "eliminado"})

    monkeypatch.setattr(module.httpx, "Client", Cliente)
    respuesta = client.request(
        method,
        path,
        headers={"Authorization": f"Bearer {crear_token(role)}"},
        json=body,
    )

    assert respuesta.status_code == 200
    assert invalidaciones == [True]


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (httpx.ReadTimeout("timeout"), 504),
        (httpx.ConnectError("unavailable"), 503),
    ],
)
def test_fallo_de_catalogo_impide_confirmar_publicacion(
    gateway,
    monkeypatch,
    error,
    status_code,
):
    client, module = gateway
    instalar_cliente_http(monkeypatch, module, [error])

    respuesta = client.patch(
        "/eventos/76/publicar",
        headers={"Authorization": f"Bearer {crear_token()}"},
    )

    assert respuesta.status_code == status_code
    assert "servicio interno" in respuesta.json()["detail"]


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (httpx.ReadTimeout("timeout"), 504),
        (httpx.ConnectError("unavailable"), 503),
    ],
)
def test_fallos_de_catalogo_en_creacion_son_explicitos(
    gateway,
    monkeypatch,
    error,
    status_code,
):
    client, module = gateway
    instalar_cliente_http(monkeypatch, module, [error])

    respuesta = client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json=cuerpo_evento(),
    )

    assert respuesta.status_code == status_code
    assert "servicio interno" in respuesta.json()["detail"]


def test_gateway_reenvia_asientos_configurables(gateway, monkeypatch):
    client, module = gateway
    solicitudes = instalar_cliente_http(monkeypatch, module, [FakeResponse(201, {"id": 71, "nombre": "Concierto", "estado": "borrador", "mensaje": "Evento creado correctamente"}), FakeResponse(201, {"evento_id": 71})])
    detalles = [{"nombre": "T10", "fila": "T", "posicion": 10, "categoria": "economica", "precio_unitario": 150}]
    body = {**cuerpo_evento(False), "capacidad": 1, "asientos_detallados": detalles}
    r = client.post("/eventos", headers={"Authorization": f"Bearer {crear_token()}"}, json=body)
    assert r.status_code == 201, r.text
    assert len(solicitudes) == 2
    assert "asientos_detallados" not in solicitudes[0]["json"]
    assert solicitudes[1]["url"] == "http://ventas.test/interno/eventos/71/inventario"
    enviados = solicitudes[1]["json"]["asientos_detallados"]
    assert len(enviados) == 1
    assert {k: enviados[0][k] for k in ("nombre", "fila", "posicion", "categoria")} == {k: detalles[0][k] for k in ("nombre", "fila", "posicion", "categoria")}
    assert float(enviados[0]["precio_unitario"]) == 150
