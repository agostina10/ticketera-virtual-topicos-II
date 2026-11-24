import importlib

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


def token(rol):
    seguridad = importlib.import_module("app.seguridad")
    return seguridad.generar_token(123, rol)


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
