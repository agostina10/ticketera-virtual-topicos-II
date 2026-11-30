import importlib

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def catalogo(monkeypatch):
    monkeypatch.setenv(
        "CATALOGO_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_catalogo"
    )
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "clave-secreta-de-prueba-con-longitud-suficiente"
    )

    database = importlib.import_module("catalogo.database")
    app_module = importlib.import_module("catalogo.main")
    models = importlib.import_module("catalogo.models")

    test_engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    models.Base.metadata.create_all(test_engine)
    test_session = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )
    monkeypatch.setattr(database, "SessionLocal", test_session)

    with TestClient(app_module.app) as client:
        yield client, test_session, app_module

    test_engine.dispose()


def crear_evento(
    session_factory,
    evento_id,
    fecha,
    estado
):
    models = importlib.import_module("catalogo.models")

    with session_factory.begin() as session:
        session.add(models.Evento(
            id=evento_id,
            nombre=f"Evento {evento_id}",
            descripcion=None,
            fecha=fecha,
            lugar="Teatro",
            organizador_id=17,
            estado=estado,
        ))


def token(rol, usuario_id=123):
    seguridad = importlib.import_module("app.seguridad")
    return seguridad.generar_token(usuario_id, rol)


def test_get_eventos_conserva_contrato_y_solo_lista_publicados(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 8, "2027-01-01T20:00:00", "publicado")
    crear_evento(session_factory, 3, "2026-01-01T20:00:00", "publicado")
    crear_evento(session_factory, 5, "2025-01-01T20:00:00", "borrador")

    respuesta = client.get("/eventos")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "total": 2,
        "eventos": [
            {
                "id": 3,
                "nombre": "Evento 3",
                "descripcion": None,
                "fecha": "2026-01-01T20:00:00",
                "lugar": "Teatro",
            },
            {
                "id": 8,
                "nombre": "Evento 8",
                "descripcion": None,
                "fecha": "2027-01-01T20:00:00",
                "lugar": "Teatro",
            },
        ],
    }


@pytest.mark.parametrize(
    ("estado", "publicado"),
    [("publicado", True), ("borrador", False)],
)
def test_consulta_interna_devuelve_estado_de_publicacion(
    catalogo,
    estado,
    publicado
):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 12, "2026-12-31T20:00:00", estado)

    respuesta = client.get(
        "/interno/eventos/12/publicacion",
        headers={"Authorization": f"Bearer {token('cliente')}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "evento_id": 12,
        "publicado": publicado,
    }


def test_consulta_interna_devuelve_404_si_evento_no_existe(catalogo):
    client, _, _ = catalogo

    respuesta = client.get(
        "/interno/eventos/404/publicacion",
        headers={"Authorization": f"Bearer {token('cliente')}"},
    )

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "Evento no encontrado"


@pytest.mark.parametrize(
    ("headers", "status_code"),
    [
        ({}, 401),
        ({"Authorization": "Bearer invalid-token"}, 401),
    ],
)
def test_consulta_interna_rechaza_solicitudes_no_autenticadas(
    catalogo,
    headers,
    status_code
):
    client, _, _ = catalogo

    respuesta = client.get(
        "/interno/eventos/12/publicacion",
        headers=headers,
    )

    assert respuesta.status_code == status_code


def test_consulta_interna_rechaza_roles_distintos_de_cliente(catalogo):
    client, _, _ = catalogo

    respuesta = client.get(
        "/interno/eventos/12/publicacion",
        headers={"Authorization": f"Bearer {token('event_owner')}"},
    )

    assert respuesta.status_code == 403


def test_crear_evento_guarda_borrador_con_el_organizador(catalogo):
    client, session_factory, _ = catalogo

    respuesta = client.post(
        "/eventos",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=41)}"
        },
        json={
            "nombre": "Nuevo evento",
            "descripcion": "Descripción",
            "fecha": "2027-01-01T20:00:00",
            "lugar": "Teatro",
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["estado"] == "borrador"
    models = importlib.import_module("catalogo.models")
    with session_factory() as session:
        evento = session.get(models.Evento, respuesta.json()["id"])
        assert evento.organizador_id == 41
        assert evento.estado == "borrador"


def test_publicar_confirma_inventario_y_cambia_estado(catalogo, monkeypatch):
    client, session_factory, app_module = catalogo
    crear_evento(session_factory, 23, "2027-01-01T20:00:00", "borrador")
    confirmaciones = []

    def confirmar(evento_id, jwt):
        confirmaciones.append((evento_id, jwt))

    monkeypatch.setattr(
        app_module,
        "confirmar_inventario_disponible",
        confirmar,
    )
    jwt = token("event_owner", usuario_id=17)

    respuesta = client.patch(
        "/eventos/23/publicar",
        headers={"Authorization": f"Bearer {jwt}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "publicado"
    assert confirmaciones == [(23, jwt)]
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            23,
        ).estado == "publicado"


def test_publicar_rechaza_evento_de_otro_organizador_sin_consultar_ventas(
    catalogo,
    monkeypatch,
):
    client, session_factory, app_module = catalogo
    crear_evento(session_factory, 24, "2027-01-01T20:00:00", "borrador")
    monkeypatch.setattr(
        app_module,
        "confirmar_inventario_disponible",
        lambda *_: pytest.fail("No debe consultar Ventas para otro dueño"),
    )

    respuesta = client.patch(
        "/eventos/24/publicar",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=99)}"
        },
    )

    assert respuesta.status_code == 404
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            24,
        ).estado == "borrador"


@pytest.mark.parametrize(
    ("error_name", "status_code"),
    [
        ("InventarioNoDisponibleError", 409),
        ("VentasTimeoutError", 504),
        ("VentasUnavailableError", 503),
    ],
)
def test_publicacion_fallida_conserva_el_borrador(
    catalogo,
    monkeypatch,
    error_name,
    status_code,
):
    client, session_factory, app_module = catalogo
    crear_evento(session_factory, 25, "2027-01-01T20:00:00", "borrador")
    error_type = getattr(
        importlib.import_module("catalogo.ventas_client"),
        error_name,
    )

    def confirmar(*_):
        raise error_type("fallo de Ventas")

    monkeypatch.setattr(
        app_module,
        "confirmar_inventario_disponible",
        confirmar,
    )

    respuesta = client.patch(
        "/eventos/25/publicar",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=17)}"
        },
    )

    assert respuesta.status_code == status_code
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            25,
        ).estado == "borrador"


def test_compensacion_solo_elimina_borrador_del_mismo_organizador(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 26, "2027-01-01T20:00:00", "borrador")

    no_propio = client.delete(
        "/interno/eventos/26/borrador",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=99)}"
        },
    )
    propio = client.delete(
        "/interno/eventos/26/borrador",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=17)}"
        },
    )

    assert no_propio.status_code == 404
    assert propio.status_code == 204
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            26,
        ) is None


def test_catalogo_client_confirma_inventario_en_ventas(monkeypatch):
    ventas_client = importlib.import_module("catalogo.ventas_client")
    monkeypatch.setattr(ventas_client, "VENTAS_URL", "http://ventas.test")
    solicitudes = []

    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"evento_id": 27, "disponible": True}

    class Client:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def get(self, url, headers):
            solicitudes.append((url, headers))
            return Response()

    monkeypatch.setattr(ventas_client.httpx, "Client", Client)

    ventas_client.confirmar_inventario_disponible(27, "jwt-de-prueba")

    assert solicitudes == [
        (
            "http://ventas.test/interno/eventos/27/inventario/disponible",
            {"Authorization": "Bearer jwt-de-prueba"},
        )
    ]


def test_catalogo_client_distingue_timeout_al_confirmar_inventario(
    monkeypatch,
):
    ventas_client = importlib.import_module("catalogo.ventas_client")

    class Client:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def get(self, url, headers):
            assert url.endswith("/interno/eventos/28/inventario/disponible")
            assert headers["Authorization"] == "Bearer jwt-de-prueba"
            raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(ventas_client.httpx, "Client", Client)

    with pytest.raises(ventas_client.VentasTimeoutError):
        ventas_client.confirmar_inventario_disponible(28, "jwt-de-prueba")
