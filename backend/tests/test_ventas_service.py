import importlib
import os
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager
from threading import Barrier, Lock, get_ident
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event as sqlalchemy_event
from sqlalchemy import func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


class FakeResult:
    def __init__(self, first=None, rowcount=1, scalar=None):
        self._first = first
        self.rowcount = rowcount
        self._scalar = scalar

    def mappings(self):
        return self

    def first(self):
        return self._first

    def scalar_one(self):
        return self._scalar


class FakeSession:
    def __init__(
        self,
        existing=None,
        asiento_rowcount=1,
        zona_rowcount=1,
        compra_id=71,
    ):
        self.existing = existing
        self.asiento_rowcount = asiento_rowcount
        self.zona_rowcount = zona_rowcount
        self.compra_id = compra_id
        self.statements = []

    def execute(self, statement, parameters=None):
        sql = str(statement)
        self.statements.append((sql, parameters))

        if "SELECT id, evento_id, tipo, asiento_id, zona_id, operation_id" in sql:
            return FakeResult(first=self.existing)
        if "UPDATE asientos" in sql:
            return FakeResult(rowcount=self.asiento_rowcount)
        if "UPDATE zonas" in sql:
            return FakeResult(rowcount=self.zona_rowcount)
        if "INSERT INTO compras" in sql:
            return FakeResult(scalar=self.compra_id)
        return FakeResult()


class FakeTransaction(AbstractContextManager):
    def __init__(self, factory):
        self.factory = factory

    def __enter__(self):
        return self.factory.session

    def __exit__(self, exc_type, _exc_value, _traceback):
        _ = _exc_value, _traceback
        if exc_type is None:
            self.factory.commits += 1
        else:
            self.factory.rollbacks += 1
        return False


class FakeSessionFactory:
    def __init__(self, **session_options):
        self.session = FakeSession(**session_options)
        self.begin_count = 0
        self.commits = 0
        self.rollbacks = 0

    def begin(self):
        self.begin_count += 1
        return FakeTransaction(self)


@pytest.fixture
def ventas(monkeypatch):
    monkeypatch.setenv(
        "VENTAS_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_ventas",
    )
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "clave-secreta-de-prueba-con-longitud-suficiente",
    )
    monkeypatch.setenv("CATALOGO_URL", "http://catalogo.test")

    main = importlib.import_module("ventas.main")
    factory = FakeSessionFactory()
    validaciones = []

    def validar_publicacion(evento_id, token):
        validaciones.append((evento_id, token))

    def validar_gestion(_evento_id, _token):
        return None

    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(main, "validar_evento_publicado", validar_publicacion)
    monkeypatch.setattr(main, "validar_evento_gestionable", validar_gestion)

    with TestClient(main.app) as client:
        yield client, main, factory, validaciones


@pytest.fixture
def ventas_database(ventas, monkeypatch):
    client, main, _, _ = ventas
    database = importlib.import_module("ventas.database")
    models = importlib.import_module("ventas.models")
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

    yield client, main, test_session, models

    test_engine.dispose()


@pytest.fixture
def ventas_postgresql(ventas, monkeypatch):
    client, main, _, _ = ventas
    database_url = (
        os.environ.get("DATABASE_URL")
        or os.environ.get("VENTAS_DATABASE_URL")
    )
    if not database_url or make_url(database_url).get_backend_name() != "postgresql":
        pytest.skip("Se requiere una URL PostgreSQL para la integración de Ventas")

    test_engine = create_engine(database_url, pool_pre_ping=True)
    with test_engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    session_factory = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )
    database = importlib.import_module("ventas.database")
    monkeypatch.setattr(main, "SessionLocal", session_factory)
    monkeypatch.setattr(database, "SessionLocal", session_factory)
    monkeypatch.setattr(main, "validar_evento_publicado", lambda *_: None)

    yield client, main, test_engine

    test_engine.dispose()


def crear_token(rol="cliente", cliente_id=42):
    seguridad = importlib.import_module("app.seguridad")
    return seguridad.generar_token(cliente_id, rol)


def comprar(client, token, body=None):
    return client.post(
        "/compras",
        headers={"Authorization": f"Bearer {token}"},
        json=body or {
            "operation_id": "op-001",
            "evento_id": 13,
            "asiento_id": 25,
        },
    )


def test_inventario_publico_muestra_asientos_y_zonas(ventas_database):
    client, main, session_factory, models = ventas_database
    from app.eventos import ZonaCapacidad

    database = importlib.import_module("ventas.database")
    database.registrar_inventario_evento(
        81,
        ["A1", "A2"],
        [ZonaCapacidad(nombre="General", capacidad=3)],
    )

    respuesta = client.get("/eventos/81/inventario")

    assert respuesta.status_code == 200
    assert respuesta.json()["evento_id"] == 81
    assert respuesta.json()["asientos"][0]["estado"] == "disponible"
    assert respuesta.json()["zonas"][0]["disponible"] == 3


def test_disponibilidad_agrupada_distingue_eventos_agotados(ventas_database):
    client, _, session_factory, models = ventas_database
    from app.eventos import ZonaCapacidad

    database = importlib.import_module("ventas.database")
    database.registrar_inventario_evento(81, ["A1"], [])
    database.registrar_inventario_evento(
        82,
        ["A1"],
        [ZonaCapacidad(nombre="General", capacidad=1)],
    )

    with session_factory.begin() as session:
        session.query(models.Asiento).filter_by(evento_id=82).update(
            {models.Asiento.estado: "vendido"}
        )
        session.query(models.Zona).filter_by(evento_id=82).update(
            {models.Zona.disponible: 0}
        )

    respuesta = client.get(
        "/eventos/disponibilidad",
        params={"ids": [81, 82, 83]},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "disponibilidad": {
            "81": True,
            "82": False,
            "83": False,
        }
    }


def test_historial_privado_acepta_cliente_y_rechaza_otro_rol(ventas_database):
    client, main, _, _ = ventas_database
    token_cliente = crear_token("cliente", 42)
    token_owner = crear_token("event_owner", 42)

    autorizado = client.get(
        "/compras/mias",
        headers={"Authorization": f"Bearer {token_cliente}"},
    )
    denegado = client.get(
        "/compras/mias",
        headers={"Authorization": f"Bearer {token_owner}"},
    )

    assert autorizado.status_code == 200
    assert autorizado.json() == {"compras": []}
    assert denegado.status_code == 403


def test_health(ventas):
    client, _, _, _ = ventas

    respuesta = client.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "servicio": "ventas",
        "estado": "activo",
    }


def test_compra_numerada_usa_core_y_persiste_en_sesion_de_ventas(ventas):
    client, _, factory, validaciones = ventas
    token = crear_token()

    respuesta = comprar(client, token)

    assert respuesta.status_code == 201
    assert respuesta.json() == {
        "mensaje": "Compra registrada correctamente",
        "compra": {
            "id": 71,
            "evento_id": 13,
            "tipo": "numerada",
            "asiento_id": 25,
            "zona_id": None,
            "operation_id": "op-001",
            "idempotente": False,
        },
    }
    assert validaciones == [(13, token)]
    assert factory.begin_count == 1
    assert factory.commits == 1
    assert factory.rollbacks == 0
    assert any("UPDATE asientos" in sql for sql, _ in factory.session.statements)


def test_compra_de_zona_decrementa_inventario_dentro_de_la_transaccion(ventas):
    client, _, factory, _ = ventas
    respuesta = comprar(
        client,
        crear_token(),
        {
            "operation_id": "op-zona",
            "evento_id": 13,
            "zona_id": 31,
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["compra"]["tipo"] == "no_numerada"
    assert any(
        "UPDATE zonas" in sql and "disponible = disponible - 1" in sql
        for sql, _ in factory.session.statements
    )
    assert factory.commits == 1


def test_reintento_idempotente_conserva_el_contrato_y_no_actualiza_inventario(
    ventas,
):
    client, _, factory, _ = ventas
    factory.session.existing = {
        "id": 71,
        "evento_id": 13,
        "tipo": "numerada",
        "asiento_id": 25,
        "zona_id": None,
        "operation_id": "op-001",
    }

    respuesta = comprar(client, crear_token())

    assert respuesta.status_code == 200
    assert respuesta.json()["mensaje"] == "Compra existente devuelta"
    assert respuesta.json()["compra"]["idempotente"] is True
    assert factory.commits == 1
    assert not any(
        "UPDATE asientos" in sql or "UPDATE zonas" in sql
        for sql, _ in factory.session.statements
    )


def test_conflicto_de_operation_id_responde_409_y_revierte(ventas):
    client, _, factory, _ = ventas
    factory.session.existing = {
        "id": 71,
        "evento_id": 13,
        "tipo": "numerada",
        "asiento_id": 99,
        "zona_id": None,
        "operation_id": "op-001",
    }

    respuesta = comprar(client, crear_token())

    assert respuesta.status_code == 409
    assert "operation_id" in respuesta.json()["detail"]
    assert factory.rollbacks == 1


def test_evento_no_publicado_falla_antes_de_abrir_transaccion(ventas, monkeypatch):
    client, main, factory, _ = ventas

    def evento_no_publicado(evento_id, token):
        assert evento_id == 13
        assert token.startswith("ey")
        raise LookupError("El evento no está publicado")

    monkeypatch.setattr(main, "validar_evento_publicado", evento_no_publicado)

    respuesta = comprar(client, crear_token())

    assert respuesta.status_code == 409
    assert respuesta.json()["detail"] == "El evento no está publicado"
    assert factory.begin_count == 0


@pytest.mark.parametrize(
    ("error_name", "status_code"),
    [
        ("CatalogoTimeoutError", 504),
        ("CatalogoUnavailableError", 503),
    ],
)
def test_fallo_de_catalogo_no_inicia_transaccion(
    ventas,
    monkeypatch,
    error_name,
    status_code,
):
    client, main, factory, _ = ventas
    error_type = getattr(
        importlib.import_module("ventas.catalogo_client"),
        error_name,
    )

    def catalogo_fallido(evento_id, token):
        assert evento_id == 13
        assert token.startswith("ey")
        raise error_type("fallo de Catálogo")

    monkeypatch.setattr(main, "validar_evento_publicado", catalogo_fallido)

    respuesta = comprar(client, crear_token())

    assert respuesta.status_code == status_code
    assert respuesta.json()["detail"] == "fallo de Catálogo"
    assert factory.begin_count == 0


def test_rol_incorrecto_es_rechazado_antes_de_consultar_catalogo(ventas):
    client, _, factory, validaciones = ventas

    respuesta = comprar(client, crear_token("event_owner"))

    assert respuesta.status_code == 403
    assert not validaciones
    assert factory.begin_count == 0


def test_catalogo_client_usa_ruta_interna_y_reenvia_jwt(monkeypatch):
    catalogo_client = importlib.import_module("ventas.catalogo_client")
    monkeypatch.setattr(
        catalogo_client,
        "CATALOGO_URL",
        "http://catalogo.test/",
    )
    solicitudes = []

    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"evento_id": 13, "publicado": True}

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

    monkeypatch.setattr(catalogo_client.httpx, "Client", Client)

    catalogo_client.validar_evento_publicado(13, "jwt-de-prueba")

    assert solicitudes == [
        (
            "http://catalogo.test/interno/eventos/13/publicacion",
            {"Authorization": "Bearer jwt-de-prueba"},
        )
    ]


def test_catalogo_client_rechaza_evento_no_publicado(monkeypatch):
    catalogo_client = importlib.import_module("ventas.catalogo_client")

    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"evento_id": 13, "publicado": False}

    class Client:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def get(self, url, headers):
            assert url.endswith("/interno/eventos/13/publicacion")
            assert headers["Authorization"].startswith("Bearer ")
            return Response()

    monkeypatch.setattr(catalogo_client.httpx, "Client", Client)

    with pytest.raises(LookupError, match="no está publicado"):
        catalogo_client.validar_evento_publicado(13, "jwt-de-prueba")


def test_catalogo_client_convierte_timeout_en_error_explicito(monkeypatch):
    catalogo_client = importlib.import_module("ventas.catalogo_client")

    class Client:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def get(self, url, headers):
            assert url.endswith("/interno/eventos/13/publicacion")
            assert headers["Authorization"].startswith("Bearer ")
            raise catalogo_client.httpx.ReadTimeout("timeout")

    monkeypatch.setattr(catalogo_client.httpx, "Client", Client)

    with pytest.raises(catalogo_client.CatalogoTimeoutError):
        catalogo_client.validar_evento_publicado(13, "jwt-de-prueba")


def test_catalogo_client_valida_gestion_del_borrador_y_reenvia_jwt(
    monkeypatch,
):
    catalogo_client = importlib.import_module("ventas.catalogo_client")
    monkeypatch.setattr(catalogo_client, "CATALOGO_URL", "http://catalogo.test")
    solicitudes = []

    class Response:
        status_code = 204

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

    monkeypatch.setattr(catalogo_client.httpx, "Client", Client)

    catalogo_client.validar_evento_gestionable(13, "jwt-de-prueba")

    assert solicitudes == [
        (
            "http://catalogo.test/interno/eventos/13/gestion",
            {"Authorization": "Bearer jwt-de-prueba"},
        )
    ]


def test_catalogo_client_rechaza_gestion_de_evento_ajeno(monkeypatch):
    catalogo_client = importlib.import_module("ventas.catalogo_client")

    class Response:
        status_code = 403

    class Client:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def get(self, url, headers):
            assert url.endswith("/interno/eventos/13/gestion")
            assert headers["Authorization"] == "Bearer jwt-de-prueba"
            return Response()

    monkeypatch.setattr(catalogo_client.httpx, "Client", Client)

    with pytest.raises(catalogo_client.CatalogoForbiddenError):
        catalogo_client.validar_evento_gestionable(13, "jwt-de-prueba")


def test_registro_inventario_acepta_reintento_igual_y_no_duplica(
    ventas_database,
):
    client, _, session_factory, models = ventas_database
    body = {
        "asientos": [" A1 "],
        "zonas": [{"nombre": " General ", "capacidad": 3}],
    }
    headers = {
        "Authorization": f"Bearer {crear_token('event_owner')}",
    }

    inicial = client.post(
        "/interno/eventos/51/inventario",
        headers=headers,
        json=body,
    )
    repetida = client.post(
        "/interno/eventos/51/inventario",
        headers=headers,
        json=body,
    )

    assert inicial.status_code == 201
    assert repetida.status_code == 200
    with session_factory() as session:
        assert session.scalar(
            select(func.count()).select_from(models.Asiento)
        ) == 1
        assert session.scalar(
            select(func.count()).select_from(models.Zona)
        ) == 1


def test_registro_inventario_rechaza_evento_ajeno_sin_persistir(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    error_type = importlib.import_module(
        "ventas.catalogo_client"
    ).CatalogoForbiddenError

    def rechazar_evento_ajeno(_evento_id, _token):
        raise error_type("El evento pertenece a otro organizador")

    monkeypatch.setattr(
        main,
        "validar_evento_gestionable",
        rechazar_evento_ajeno,
    )

    respuesta = client.post(
        "/interno/eventos/52/inventario",
        headers={
            "Authorization": f"Bearer {crear_token('event_owner')}",
        },
        json={"asientos": ["A1"]},
    )

    assert respuesta.status_code == 403
    with session_factory() as session:
        assert session.scalar(
            select(func.count()).select_from(models.Asiento)
        ) == 0


def test_registro_inventario_rechaza_contenido_conflictivo_sin_modificarlo(
    ventas_database,
):
    client, _, session_factory, models = ventas_database
    headers = {
        "Authorization": f"Bearer {crear_token('event_owner')}",
    }
    inicial = client.post(
        "/interno/eventos/52/inventario",
        headers=headers,
        json={"asientos": ["A1"], "zonas": []},
    )
    conflictiva = client.post(
        "/interno/eventos/52/inventario",
        headers=headers,
        json={"asientos": ["A2"], "zonas": []},
    )

    assert inicial.status_code == 201
    assert conflictiva.status_code == 409
    with session_factory() as session:
        asientos = session.scalars(
            select(models.Asiento.nombre)
        ).all()
    assert asientos == ["A1"]


def test_inventario_vacio_no_se_registra_y_no_puede_publicarse(ventas_database):
    client, _, session_factory, _ = ventas_database
    headers = {
        "Authorization": f"Bearer {crear_token('event_owner')}",
    }

    respuesta = client.post(
        "/interno/eventos/53/inventario",
        headers=headers,
        json={"asientos": [], "zonas": []},
    )
    disponibilidad = client.get(
        "/interno/eventos/53/inventario/disponible",
        headers=headers,
    )

    assert respuesta.status_code == 422
    assert disponibilidad.status_code == 200
    assert disponibilidad.json() == {
        "evento_id": 53,
        "disponible": False,
    }


def test_ventas_confirma_inventario_disponible(ventas_database):
    client, _, _, _ = ventas_database
    headers = {
        "Authorization": f"Bearer {crear_token('event_owner')}",
    }
    registro = client.post(
        "/interno/eventos/54/inventario",
        headers=headers,
        json={"asientos": [], "zonas": [{"nombre": "General", "capacidad": 1}]},
    )

    respuesta = client.get(
        "/interno/eventos/54/inventario/disponible",
        headers=headers,
    )

    assert registro.status_code == 201
    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "evento_id": 54,
        "disponible": True,
    }


def crear_datos_postgresql(engine, cantidad_clientes=2):
    sufijo = uuid4().hex
    base_id = uuid4().int % (2_000_000_000 - cantidad_clientes - 1) + 1
    organizador_id = base_id
    clientes = list(range(base_id + 1, base_id + cantidad_clientes + 1))
    evento_id = base_id + cantidad_clientes + 1

    return organizador_id, clientes, evento_id, sufijo


def registrar_inventario_postgresql(
    client,
    organizador_id,
    evento_id,
    asientos,
    zonas,
):
    return client.post(
        f"/interno/eventos/{evento_id}/inventario",
        headers={
            "Authorization": (
                f"Bearer {crear_token('event_owner', organizador_id)}"
            ),
        },
        json={"asientos": asientos, "zonas": zonas},
    )


def test_ventas_postgresql_concurrencia_evita_doble_venta_de_asiento(
    ventas_postgresql,
):
    client, main, engine = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(engine)
    nombre_asiento = f"Asiento-{sufijo}"
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [nombre_asiento],
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asiento_id = connection.execute(
            text("""
                SELECT id FROM asientos
                WHERE evento_id = :evento_id AND nombre = :nombre
            """),
            {"evento_id": evento_id, "nombre": nombre_asiento},
        ).scalar_one()

    barrera = Barrier(2)

    def comprar(cliente_id, indice):
        with TestClient(main.app) as http_client:
            barrera.wait(timeout=10)
            return http_client.post(
                "/compras",
                headers={
                    "Authorization": (
                        f"Bearer {crear_token('cliente', cliente_id)}"
                    ),
                },
                json={
                    "operation_id": f"{sufijo}-asiento-{indice}",
                    "evento_id": evento_id,
                    "asiento_id": asiento_id,
                },
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        respuestas = list(executor.map(
            lambda args: comprar(*args),
            [(clientes[0], 1), (clientes[1], 2)],
        ))

    assert sorted(respuesta.status_code for respuesta in respuestas) == [201, 409]
    with engine.connect() as connection:
        cantidad = connection.execute(
            text("SELECT COUNT(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
        estado = connection.execute(
            text("SELECT estado FROM asientos WHERE id = :asiento_id"),
            {"asiento_id": asiento_id},
        ).scalar_one()
    assert cantidad == 1
    assert estado == "vendido"


def test_ventas_postgresql_replay_concurrente_devuelve_compra_existente(
    ventas_postgresql,
):
    client, main, engine = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
    )
    nombre_asiento = f"Asiento-{sufijo}"
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [nombre_asiento],
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asiento_id = connection.execute(
            text("""
                SELECT id FROM asientos
                WHERE evento_id = :evento_id AND nombre = :nombre
            """),
            {"evento_id": evento_id, "nombre": nombre_asiento},
        ).scalar_one()

    operation_id = f"{sufijo}-concurrent-replay"
    barrera = Barrier(2)
    hilos_sincronizados = set()
    lock = Lock()

    def esperar_consultas_idempotentes(
        connection,
        cursor,
        statement,
        parameters,
        context,
        executemany,
    ):
        _ = connection, cursor, context, executemany
        if (
            "FROM compras" in statement
            and isinstance(parameters, Mapping)
            and parameters.get("operation_id") == operation_id
        ):
            with lock:
                primer_consulta = get_ident() not in hilos_sincronizados
                hilos_sincronizados.add(get_ident())
            if primer_consulta:
                barrera.wait(timeout=10)

    sqlalchemy_event.listen(
        engine,
        "after_cursor_execute",
        esperar_consultas_idempotentes,
    )

    def comprar():
        with TestClient(main.app) as http_client:
            return http_client.post(
                "/compras",
                headers={
                    "Authorization": (
                        f"Bearer {crear_token('cliente', clientes[0])}"
                    ),
                },
                json={
                    "operation_id": operation_id,
                    "evento_id": evento_id,
                    "asiento_id": asiento_id,
                },
            )

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            respuestas = list(executor.map(lambda _: comprar(), range(2)))
    finally:
        sqlalchemy_event.remove(
            engine,
            "after_cursor_execute",
            esperar_consultas_idempotentes,
        )

    assert sorted(respuesta.status_code for respuesta in respuestas) == [200, 201]
    ids_compra = {
        respuesta.json()["compra"]["id"]
        for respuesta in respuestas
    }
    assert len(ids_compra) == 1
    assert sum(
        respuesta.json()["compra"]["idempotente"] is True
        for respuesta in respuestas
    ) == 1


def test_ventas_postgresql_concurrencia_no_agota_zona_dos_veces(
    ventas_postgresql,
):
    client, main, engine = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(engine)
    nombre_zona = f"Zona-{sufijo}"
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [],
        [{"nombre": nombre_zona, "capacidad": 1}],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        zona_id = connection.execute(
            text("""
                SELECT id FROM zonas
                WHERE evento_id = :evento_id AND nombre = :nombre
            """),
            {"evento_id": evento_id, "nombre": nombre_zona},
        ).scalar_one()

    barrera = Barrier(2)

    def comprar(cliente_id, indice):
        with TestClient(main.app) as http_client:
            barrera.wait(timeout=10)
            return http_client.post(
                "/compras",
                headers={
                    "Authorization": (
                        f"Bearer {crear_token('cliente', cliente_id)}"
                    ),
                },
                json={
                    "operation_id": f"{sufijo}-zona-{indice}",
                    "evento_id": evento_id,
                    "zona_id": zona_id,
                },
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        respuestas = list(executor.map(
            lambda args: comprar(*args),
            [(clientes[0], 1), (clientes[1], 2)],
        ))

    assert sorted(respuesta.status_code for respuesta in respuestas) == [201, 409]
    with engine.connect() as connection:
        cantidad = connection.execute(
            text("SELECT COUNT(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
        disponible = connection.execute(
            text("SELECT disponible FROM zonas WHERE id = :zona_id"),
            {"zona_id": zona_id},
        ).scalar_one()
    assert cantidad == 1
    assert disponible == 0


def test_ventas_postgresql_idempotencia_y_conflicto_no_consumen_de_mas(
    ventas_postgresql,
):
    client, _, engine = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(engine)
    asientos = [f"Asiento-{sufijo}-1", f"Asiento-{sufijo}-2"]
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        asientos,
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        ids = connection.execute(
            text("""
                SELECT id, nombre FROM asientos
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_id},
        ).all()
    asiento_ids = {nombre: asiento_id for asiento_id, nombre in ids}
    token_cliente = crear_token("cliente", clientes[0])
    token_otro_cliente = crear_token("cliente", clientes[1])
    operation_id = f"{sufijo}-replay"

    def comprar(token, asiento_id):
        return client.post(
            "/compras",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "operation_id": operation_id,
                "evento_id": evento_id,
                "asiento_id": asiento_id,
            },
        )

    original = comprar(token_cliente, asiento_ids[asientos[0]])
    repetida = comprar(token_cliente, asiento_ids[asientos[0]])
    conflicto = comprar(token_cliente, asiento_ids[asientos[1]])
    otro_cliente = comprar(token_otro_cliente, asiento_ids[asientos[1]])

    assert original.status_code == 201
    assert repetida.status_code == 200
    assert repetida.json()["compra"]["idempotente"] is True
    assert repetida.json()["compra"]["id"] == original.json()["compra"]["id"]
    assert conflicto.status_code == 409
    assert otro_cliente.status_code == 201

    with engine.connect() as connection:
        compras = connection.execute(
            text("SELECT COUNT(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
        estados = connection.execute(
            text("""
                SELECT nombre, estado FROM asientos
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_id},
        ).all()
    assert compras == 2
    assert {nombre: estado for nombre, estado in estados} == {
        asientos[0]: "vendido",
        asientos[1]: "vendido",
    }


def test_ventas_postgresql_error_de_unicidad_revierte_reserva_parcial(
    ventas_postgresql,
):
    client, main, engine = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
    )
    asientos = [f"Asiento-{sufijo}-1", f"Asiento-{sufijo}-2"]
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        asientos,
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        ids = connection.execute(
            text("""
                SELECT id, nombre FROM asientos
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_id},
        ).all()
    asiento_ids = {nombre: asiento_id for asiento_id, nombre in ids}
    operation_id = f"{sufijo}-simultaneous-replay"
    barrera = Barrier(2)
    hilos_sincronizados = set()
    lock = Lock()

    def esperar_consultas_idempotentes(
        connection,
        cursor,
        statement,
        parameters,
        context,
        executemany,
    ):
        _ = connection, cursor, context, executemany
        if (
            "FROM compras" in statement
            and isinstance(parameters, Mapping)
            and parameters.get("operation_id") == operation_id
        ):
            with lock:
                primer_consulta = get_ident() not in hilos_sincronizados
                hilos_sincronizados.add(get_ident())
            if primer_consulta:
                barrera.wait(timeout=10)

    sqlalchemy_event.listen(
        engine,
        "after_cursor_execute",
        esperar_consultas_idempotentes,
    )

    def comprar(asiento_id):
        with TestClient(main.app) as http_client:
            return http_client.post(
                "/compras",
                headers={
                    "Authorization": (
                        f"Bearer {crear_token('cliente', clientes[0])}"
                    ),
                },
                json={
                    "operation_id": operation_id,
                    "evento_id": evento_id,
                    "asiento_id": asiento_id,
                },
            )

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            respuestas = list(executor.map(
                comprar,
                [asiento_ids[asientos[0]], asiento_ids[asientos[1]]],
            ))
    finally:
        sqlalchemy_event.remove(
            engine,
            "after_cursor_execute",
            esperar_consultas_idempotentes,
        )

    assert sorted(respuesta.status_code for respuesta in respuestas) == [201, 409]
    with engine.connect() as connection:
        cantidad_compras = connection.execute(
            text("SELECT COUNT(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
        estados = connection.execute(
            text("""
                SELECT nombre, estado FROM asientos
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_id},
        ).all()
    assert cantidad_compras == 1
    assert sorted(estado for _, estado in estados) == ["disponible", "vendido"]
