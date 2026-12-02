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
    estado,
    categoria="Música en vivo",
    ciudad="CABA",
):
    models = importlib.import_module("catalogo.models")

    with session_factory.begin() as session:
        session.add(models.Evento(
            id=evento_id,
            nombre=f"Evento {evento_id}",
            descripcion=None,
            fecha=fecha,
            lugar="Teatro",
            categoria=categoria,
            ciudad=ciudad,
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
                "ciudad": "CABA",
                "categoria": "Música en vivo",
                "precio": 150.0,
                "imagen": None,
                "capacidad": 100,
                "modalidad": "numerada",
            },
            {
                "id": 8,
                "nombre": "Evento 8",
                "descripcion": None,
                "fecha": "2027-01-01T20:00:00",
                "lugar": "Teatro",
                "ciudad": "CABA",
                "categoria": "Música en vivo",
                "precio": 150.0,
                "imagen": None,
                "capacidad": 100,
                "modalidad": "numerada",
            },
        ],
    }


def test_seed_de_35_eventos_es_idempotente(catalogo, monkeypatch):
    client, session_factory, _ = catalogo
    seed = importlib.import_module("catalogo.seed_eventos")
    monkeypatch.setattr(seed, "SessionLocal", session_factory)
    monkeypatch.setattr(seed, "_registrar_inventario", lambda *_: "creado")
    monkeypatch.setattr(seed, "_hay_inventario_disponible", lambda _evento_id: True)

    primera = seed.cargar_eventos()
    segunda = seed.cargar_eventos()

    respuesta = client.get("/eventos")
    assert primera["creados"] == 35
    assert segunda["creados"] == 0
    assert segunda["conservados"] == 35
    assert respuesta.json()["total"] == 35
    assert all(150 <= evento["precio"] <= 500 for evento in respuesta.json()["eventos"])

    for evento in respuesta.json()["eventos"]:
        from pathlib import Path
        ruta = Path(__file__).resolve().parent.parent.parent / "mockups" / evento["imagen"]
        assert ruta.exists()

    eventos_por_nombre = {
        evento["nombre"]: evento
        for evento in respuesta.json()["eventos"]
    }
    assert eventos_por_nombre["Acordes de ciudad"]["categoria"] == "Música"
    assert eventos_por_nombre["Tango entre luces"]["categoria"] == "Tango"
    assert eventos_por_nombre["Ritmos de verano"]["categoria"] == "Música"
    assert eventos_por_nombre["Ritmos de Buenos Aires"]["categoria"] == (
        "Música en vivo"
    )
    assert eventos_por_nombre["Ritmos de Buenos Aires"]["precio"] == 390.0
    assert eventos_por_nombre["Festival del mar"]["precio"] == 500.0


def test_seed_no_publica_evento_si_ventas_falla(catalogo, monkeypatch):
    _, session_factory, _ = catalogo
    seed = importlib.import_module("catalogo.seed_eventos")
    models = importlib.import_module("catalogo.models")
    monkeypatch.setattr(seed, "SessionLocal", session_factory)

    def ventas_no_disponible(*_args):
        raise RuntimeError("Ventas no disponible")

    monkeypatch.setattr(seed, "_registrar_inventario", ventas_no_disponible)

    with pytest.raises(RuntimeError, match="Ventas no disponible"):
        seed.cargar_eventos()

    with session_factory() as session:
        evento = session.query(models.Evento).one()
        assert evento.estado == "borrador"


def test_filtros_detalle_y_sin_resultados(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 21, "2027-05-02T21:30:00", "publicado")

    filtrado = client.get("/eventos", params={
        "nombre": "Evento 21",
        "ciudad": "CABA",
        "fecha": "2027-05-02",
    })
    sin_resultados = client.get("/eventos", params={"nombre": "Inexistente"})
    detalle = client.get("/eventos/21")

    assert filtrado.status_code == 200
    assert filtrado.json()["total"] == 1
    assert sin_resultados.status_code == 200
    assert sin_resultados.json()["total"] == 0
    assert detalle.status_code == 200
    assert detalle.json()["id"] == 21


def test_filtro_unifica_musica_y_musica_en_vivo_y_se_combina(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(
        session_factory,
        41,
        "2027-03-10T20:00:00",
        "publicado",
        categoria="Música",
        ciudad="La Plata",
    )
    crear_evento(
        session_factory,
        42,
        "2027-03-11T20:00:00",
        "publicado",
        categoria="Música en vivo",
        ciudad="CABA",
    )
    crear_evento(
        session_factory,
        43,
        "2027-03-10T20:00:00",
        "publicado",
        categoria="Jazz",
        ciudad="La Plata",
    )

    por_musica = client.get("/eventos", params={"categoria": "Música"})
    por_musica_en_vivo = client.get(
        "/eventos",
        params={"categoria": "Música en vivo"},
    )
    por_nombre = client.get("/eventos", params={"nombre": "Evento 41"})
    por_ciudad = client.get("/eventos", params={"ciudad": "La Plata"})
    por_fecha = client.get("/eventos", params={"fecha": "2027-03-10"})
    combinados = client.get(
        "/eventos",
        params={
            "categoria": "Música en vivo",
            "ciudad": "La Plata",
            "fecha": "2027-03-10",
            "nombre": "Evento 41",
        },
    )

    assert por_musica.json()["total"] == 2
    assert por_musica_en_vivo.json()["total"] == 2
    assert por_nombre.json()["total"] == 1
    assert por_ciudad.json()["total"] == 2
    assert por_fecha.json()["total"] == 2
    assert {
        evento["categoria"]
        for evento in por_musica.json()["eventos"]
    } == {"Música", "Música en vivo"}
    assert combinados.json()["total"] == 1
    assert combinados.json()["eventos"][0]["id"] == 41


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


def test_administrador_puede_crear_evento(catalogo):
    client, session_factory, _ = catalogo
    respuesta = client.post(
        "/eventos",
        headers={
            "Authorization": f"Bearer {token('administrador', usuario_id=91)}"
        },
        json={
            "nombre": "Evento administrativo",
            "descripcion": "Descripción",
            "fecha": "2027-01-01T20:00:00",
            "lugar": "Teatro",
        },
    )

    assert respuesta.status_code == 201
    models = importlib.import_module("catalogo.models")
    with session_factory() as session:
        evento = session.get(models.Evento, respuesta.json()["id"])
        assert evento.organizador_id == 91
        assert evento.estado == "borrador"


def test_admin_lista_y_actualiza_eventos_sin_autorizar_a_otros_roles(
    catalogo,
):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 31, "2027-01-01T20:00:00", "borrador")
    crear_evento(session_factory, 32, "2027-02-01T20:00:00", "publicado")
    admin_headers = {
        "Authorization": f"Bearer {token('administrador', usuario_id=91)}"
    }
    owner_headers = {
        "Authorization": f"Bearer {token('event_owner', usuario_id=17)}"
    }

    denegada = client.get(
        "/administrador/eventos",
        headers=owner_headers,
    )
    listado = client.get(
        "/administrador/eventos",
        headers=admin_headers,
    )
    actualizacion = client.patch(
        "/administrador/eventos/31",
        headers=admin_headers,
        json={
            "nombre": "Nombre actualizado",
            "fecha": "2027-03-01T20:00:00",
        },
    )
    cambio_no_autorizado = client.patch(
        "/administrador/eventos/31",
        headers=owner_headers,
        json={"nombre": "No debe persistir"},
    )

    assert denegada.status_code == 403
    assert listado.status_code == 200
    assert listado.json()["total"] == 2
    assert {evento["estado"] for evento in listado.json()["eventos"]} == {
        "borrador",
        "publicado",
    }
    assert actualizacion.status_code == 200
    assert actualizacion.json()["nombre"] == "Nombre actualizado"
    assert cambio_no_autorizado.status_code == 403
    with session_factory() as session:
        evento = session.get(
            importlib.import_module("catalogo.models").Evento,
            31,
        )
        assert evento.nombre == "Nombre actualizado"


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

    assert respuesta.status_code == 403
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            24,
        ).estado == "borrador"


def test_administrador_puede_publicar_borrador_de_otro_organizador(
    catalogo,
    monkeypatch,
):
    client, session_factory, app_module = catalogo
    crear_evento(session_factory, 29, "2027-01-01T20:00:00", "borrador")
    monkeypatch.setattr(
        app_module,
        "confirmar_inventario_disponible",
        lambda *_: None,
    )

    respuesta = client.patch(
        "/eventos/29/publicar",
        headers={
            "Authorization": f"Bearer {token('administrador', usuario_id=99)}"
        },
    )

    assert respuesta.status_code == 200
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            29,
        ).estado == "publicado"


def test_gestion_de_borrador_verifica_propietario_y_administrador(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 30, "2027-01-01T20:00:00", "borrador")

    propietario = client.get(
        "/interno/eventos/30/gestion",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=17)}"
        },
    )
    ajeno = client.get(
        "/interno/eventos/30/gestion",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=99)}"
        },
    )
    administrador = client.get(
        "/interno/eventos/30/gestion",
        headers={
            "Authorization": f"Bearer {token('administrador', usuario_id=99)}"
        },
    )

    assert propietario.status_code == 204
    assert ajeno.status_code == 403
    assert administrador.status_code == 204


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
