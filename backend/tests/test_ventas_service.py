import hashlib
import importlib
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy import func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


class FakeResult:
    def __init__(self, first=None, rowcount=1, scalar=None, rows=None):
        self._first = first
        self.rowcount = rowcount
        self._scalar = scalar
        self._rows = rows or []

    def mappings(self):
        return self

    def first(self):
        return self._first

    def scalar_one(self):
        return self._scalar

    def scalar_one_or_none(self):
        return self._scalar

    def all(self):
        return self._rows


class FakeSession:
    def __init__(
        self,
        existing=None,
        existing_operation=None,
        existing_details=None,
        asiento_rowcount=1,
        zona_rowcount=1,
        compra_id=71,
        operacion_id=91,
        precio_asiento=150,
        precio_zona=150,
        zona_disponible=3,
    ):
        self.existing = existing
        self.existing_operation = existing_operation
        self.existing_details = existing_details or []
        self.asiento_rowcount = asiento_rowcount
        self.zona_rowcount = zona_rowcount
        self.compra_id = compra_id
        self.operacion_id = operacion_id
        self.precio_asiento = precio_asiento
        self.precio_zona = precio_zona
        self.zona_disponible = zona_disponible
        self.statements = []
    def get_bind(self):
        from types import SimpleNamespace
        return SimpleNamespace(
            dialect=SimpleNamespace(name="postgresql")
        )
    def execute(self, statement, parameters=None):
        sql = str(statement)
        self.statements.append((sql, parameters))

        if "INSERT INTO operaciones_compra" in sql:
            return FakeResult(
                scalar=(
                    None
                    if self.existing_operation is not None
                    else self.operacion_id
                )
            )
        if "FROM operaciones_compra" in sql:
            return FakeResult(first=self.existing_operation)
        if "FROM compras" in sql and "operacion_id = :operacion_id" in sql:
            return FakeResult(rows=self.existing_details)
        if "SELECT id, estado, precio_unitario" in sql and "FROM asientos" in sql:
            return FakeResult(first={
                "id": (parameters or {}).get("asiento_id"),
                "estado": "disponible",
                "precio_unitario": self.precio_asiento,
            })
        if "SELECT disponible, precio_unitario" in sql and "FROM zonas" in sql:
            return FakeResult(first={
                "disponible": self.zona_disponible,
                "precio_unitario": self.precio_zona,
            })
        if "SELECT id, evento_id, tipo, asiento_id, zona_id, operation_id" in sql:
            return FakeResult(first=self.existing)
        if "SELECT precio_unitario" in sql and "FROM asientos" in sql:
            return FakeResult(first={"precio_unitario": self.precio_asiento})
        if "SELECT precio_unitario" in sql and "FROM zonas" in sql:
            return FakeResult(first={"precio_unitario": self.precio_zona})
        if "UPDATE asientos" in sql:
            return FakeResult(rowcount=self.asiento_rowcount)
        if "UPDATE zonas" in sql:
            return FakeResult(rowcount=self.zona_rowcount)
        if "UPDATE operaciones_compra" in sql:
            return FakeResult(rowcount=1)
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
    os.environ["VENTAS_DATABASE_URL"],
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

    database_url = os.environ["VENTAS_DATABASE_URL"]

    if make_url(database_url).database != "ticketera_ventas_test":
        pytest.fail("Solo se permite la base de pruebas")

    esquema = "test_" + uuid4().hex

    test_engine = create_engine(
        database_url,
        connect_args={"options": f"-c search_path={esquema}"},
    )

    creado = False

    try:
        with test_engine.begin() as connection:
            if connection.execute(
                text("SELECT current_database()")
            ).scalar_one() != "ticketera_ventas_test":
                pytest.fail("Base de datos incorrecta")

            connection.execute(text(f"CREATE SCHEMA {esquema}"))

        creado = True
        models.Base.metadata.create_all(test_engine)

        test_session = sessionmaker(
            bind=test_engine,
            autoflush=False,
            expire_on_commit=False,
        )

        monkeypatch.setattr(database, "SessionLocal", test_session)

        yield client, main, test_session, models

    finally:
        if creado:
            with test_engine.begin() as connection:
                connection.execute(
                    text(f"DROP SCHEMA {esquema} CASCADE")
                )
        test_engine.dispose()


@pytest.fixture
def ventas_postgresql(ventas, monkeypatch):
    client, main, _, _ = ventas
    database_url = os.environ.get("DATABASE_URL")
    if not database_url or make_url(database_url).get_backend_name() != "postgresql":
        pytest.skip("Se requiere una URL PostgreSQL para la integración de Ventas")
    if make_url(database_url).database != "ticketera_ventas_test":
        pytest.fail(
            "Las pruebas PostgreSQL de Ventas solo pueden usar ticketera_ventas_test"
        )

    test_engine = create_engine(database_url, pool_pre_ping=True)
    with test_engine.connect() as connection:
        actual_database = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()
        if actual_database != "ticketera_ventas_test":
            test_engine.dispose()
            pytest.fail(
                "La conexión efectiva no apunta a ticketera_ventas_test"
            )

    session_factory = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )
    database = importlib.import_module("ventas.database")
    monkeypatch.setattr(main, "SessionLocal", session_factory)
    monkeypatch.setattr(database, "SessionLocal", session_factory)
    monkeypatch.setattr(main, "validar_evento_publicado", lambda *_: None)

    eventos_creados = []
    try:
        yield client, main, test_engine, eventos_creados
    finally:
        operations_table_exists = False
        with test_engine.connect() as connection:
            operations_table_exists = connection.execute(
                text("SELECT to_regclass('public.operaciones_compra')")
            ).scalar_one() is not None
        with test_engine.begin() as connection:
            for evento_id in eventos_creados:
                devoluciones_table_exists = connection.execute(
                    text("SELECT to_regclass('public.devoluciones')")
                ).scalar_one() is not None
                if devoluciones_table_exists:
                    connection.execute(
                        text("""
                            DELETE FROM devoluciones_compras
                            WHERE devolucion_id IN (
                                SELECT id FROM devoluciones
                                WHERE cliente_id IN (
                                    SELECT cliente_id FROM compras
                                    WHERE evento_id = :evento_id
                                )
                            )
                        """),
                        {"evento_id": evento_id},
                    )
                    connection.execute(
                        text("""
                            DELETE FROM devoluciones
                            WHERE cliente_id IN (
                                SELECT cliente_id FROM compras
                                WHERE evento_id = :evento_id
                            )
                        """),
                        {"evento_id": evento_id},
                    )
                connection.execute(
                    text("DELETE FROM compras WHERE evento_id = :evento_id"),
                    {"evento_id": evento_id},
                )
                if operations_table_exists:
                    connection.execute(
                        text(
                            "DELETE FROM operaciones_compra "
                            "WHERE evento_id = :evento_id"
                        ),
                        {"evento_id": evento_id},
                    )
                connection.execute(
                    text("DELETE FROM asientos WHERE evento_id = :evento_id"),
                    {"evento_id": evento_id},
                )
                connection.execute(
                    text("DELETE FROM zonas WHERE evento_id = :evento_id"),
                    {"evento_id": evento_id},
                )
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


def crear_compra_activa(session, models, *, compra_id, operacion_id, evento_id,
                         cliente_id, tipo, asiento_id=None, zona_id=None, precio=100,
                         crear_operacion=True):
    operacion = None
    if crear_operacion:
        operacion = models.OperacionCompra(
            id=operacion_id,
            evento_id=evento_id,
            cliente_id=cliente_id,
            operation_id=f"compra-{operacion_id}",
            payload_hash=f"hash-{operacion_id}",
            total=precio,
            creada_en=datetime(2027, 1, 1, tzinfo=timezone.utc),
        )
    compra = models.Compra(
        id=compra_id,
        evento_id=evento_id,
        cliente_id=cliente_id,
        tipo=tipo,
        asiento_id=asiento_id,
        zona_id=zona_id,
        operacion_id=operacion_id,
        operation_id=f"compra-{operacion_id}",
        precio_unitario=precio,
        activa=True,
    )
    session.flush()
    if operacion is not None:
        session.add(operacion)
        session.flush()
    session.add(compra)
    session.flush()
    return compra


def solicitar_devolucion(client, token, operation_id, compra_ids, motivo="Cambio de planes"):
    return client.post(
        "/devoluciones",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "operation_id": operation_id,
            "compra_ids": compra_ids,
            "motivo": motivo,
        },
    )


def test_solicitud_devolucion_parcial_en_plazo_y_sin_liberar_inventario(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    ahora = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    monkeypatch.setattr(main, "obtener_inicio_evento", lambda _: ahora + timedelta(hours=25))
    with session_factory.begin() as session:
        session.add_all([
            models.Asiento(id=1001, evento_id=100, nombre="A1", estado="vendido", precio_unitario=100),
            models.Asiento(id=1002, evento_id=100, nombre="A2", estado="vendido", precio_unitario=150),
        ])
        crear_compra_activa(session, models, compra_id=1001, operacion_id=100, evento_id=100, cliente_id=42, tipo="numerada", asiento_id=1001, precio=100)
        crear_compra_activa(session, models, compra_id=1002, operacion_id=100, evento_id=100, cliente_id=42, tipo="numerada", asiento_id=1002, precio=150, crear_operacion=False)

    respuesta = solicitar_devolucion(client, crear_token(), "dev-parcial", [1001])

    assert respuesta.status_code == 201
    assert respuesta.json()["devolucion"]["estado"] == "pendiente"
    with session_factory() as session:
        assert session.get(models.Compra, 1001).activa is True
        assert session.get(models.Asiento, 1001).estado == "vendido"
        assert session.get(models.Compra, 1002).activa is True


@pytest.mark.parametrize(
    "payload_motivo",
    [
        pytest.param({}, id="ausente"),
        pytest.param({"motivo": ""}, id="vacio"),
        pytest.param({"motivo": "   "}, id="solo-espacios"),
    ],
)
def test_solicitud_devolucion_requiere_motivo_no_vacio(
    ventas_database,
    monkeypatch,
    payload_motivo,
):
    client, main, session_factory, models = ventas_database
    with session_factory.begin() as session:
        session.add(models.Asiento(
            id=1003,
            evento_id=1003,
            nombre="A1",
            estado="vendido",
            precio_unitario=100,
        ))
        crear_compra_activa(
            session,
            models,
            compra_id=1003,
            operacion_id=1003,
            evento_id=1003,
            cliente_id=42,
            tipo="numerada",
            asiento_id=1003,
        )
    monkeypatch.setattr(
        main,
        "obtener_inicio_evento",
        lambda _: pytest.fail("No debe consultar Catálogo con un motivo inválido"),
    )

    respuesta = client.post(
        "/devoluciones",
        headers={"Authorization": f"Bearer {crear_token()}"},
        json={
            "operation_id": "dev-sin-motivo",
            "compra_ids": [1003],
            **payload_motivo,
        },
    )

    assert respuesta.status_code == 422
    with session_factory() as session:
        assert session.query(models.Devolucion).count() == 0


def test_solicitud_devolucion_admite_el_limite_exacto_de_24_horas(
    ventas_database,
):
    _, _, session_factory, models = ventas_database
    database = importlib.import_module("ventas.database")
    ahora = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    with session_factory.begin() as session:
        session.add(models.Asiento(id=1005, evento_id=1005, nombre="A1", estado="vendido", precio_unitario=100))
        crear_compra_activa(session, models, compra_id=1005, operacion_id=1005, evento_id=1005, cliente_id=42, tipo="numerada", asiento_id=1005)

    estado, devolucion = database.solicitar_devolucion(
        42,
        "dev-limite-exacto",
        [1005],
        "Cambio de planes",
        ahora + timedelta(hours=24),
        ahora=ahora,
    )

    assert estado == "creada"
    assert devolucion["estado"] == "pendiente"


def test_solicitud_devolucion_rechaza_solo_si_faltan_menos_de_24_horas(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    with session_factory.begin() as session:
        session.add(models.Asiento(id=1011, evento_id=101, nombre="A1", estado="vendido", precio_unitario=100))
        crear_compra_activa(session, models, compra_id=1011, operacion_id=101, evento_id=101, cliente_id=42, tipo="numerada", asiento_id=1011)
    monkeypatch.setattr(
        main,
        "obtener_inicio_evento",
        lambda _: datetime.now(timezone.utc) + timedelta(hours=23, minutes=59),
    )

    respuesta = solicitar_devolucion(client, crear_token(), "dev-fuera-plazo", [1011])

    assert respuesta.status_code == 409
    assert "24 horas" in respuesta.json()["detail"]


def test_solicitud_devolucion_rechaza_compra_ajena_y_duplicada(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    monkeypatch.setattr(main, "obtener_inicio_evento", lambda _: datetime.now(timezone.utc) + timedelta(days=2))
    with session_factory.begin() as session:
        session.add(models.Asiento(id=1021, evento_id=102, nombre="A1", estado="vendido", precio_unitario=100))
        crear_compra_activa(session, models, compra_id=1021, operacion_id=102, evento_id=102, cliente_id=42, tipo="numerada", asiento_id=1021)

    ajena = solicitar_devolucion(client, crear_token("cliente", 99), "dev-ajena", [1021])
    primera = solicitar_devolucion(client, crear_token(), "dev-duplicada-1", [1021])
    duplicada = solicitar_devolucion(client, crear_token(), "dev-duplicada-2", [1021])

    assert ajena.status_code == 409
    assert primera.status_code == 201
    assert duplicada.status_code == 409


def test_administrador_aprueba_restaura_asiento_y_reintegro_historico(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    monkeypatch.setattr(main, "obtener_inicio_evento", lambda _: datetime.now(timezone.utc) + timedelta(days=2))
    with session_factory.begin() as session:
        session.add(models.Asiento(id=1031, evento_id=103, nombre="A1", estado="vendido", precio_unitario=300))
        crear_compra_activa(session, models, compra_id=1031, operacion_id=103, evento_id=103, cliente_id=42, tipo="numerada", asiento_id=1031, precio=123.45)
    solicitud = solicitar_devolucion(client, crear_token(), "dev-aprobar", [1031])
    devolucion_id = solicitud.json()["devolucion"]["id"]

    respuesta = client.patch(
        f"/administrador/devoluciones/{devolucion_id}",
        headers={"Authorization": f"Bearer {crear_token('administrador', 7)}"},
        json={"decision": "aprobada", "motivo": "Aprobada"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["devolucion"]["reintegro_simulado"] == 123.45
    with session_factory() as session:
        assert session.get(models.Compra, 1031).activa is False
        assert session.get(models.Asiento, 1031).estado == "disponible"
        assert session.get(models.Devolucion, devolucion_id).administrador_id == 7


def test_administrador_rechaza_sin_modificar_inventario_ni_reintegro(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    monkeypatch.setattr(main, "obtener_inicio_evento", lambda _: datetime.now(timezone.utc) + timedelta(days=2))
    with session_factory.begin() as session:
        session.add(models.Zona(id=1041, evento_id=104, nombre="General", disponibilidad_total=3, disponible=2, precio_unitario=80))
        crear_compra_activa(session, models, compra_id=1041, operacion_id=104, evento_id=104, cliente_id=42, tipo="no_numerada", zona_id=1041, precio=80)
    solicitud = solicitar_devolucion(client, crear_token(), "dev-rechazar", [1041])
    devolucion_id = solicitud.json()["devolucion"]["id"]

    respuesta = client.patch(
        f"/administrador/devoluciones/{devolucion_id}",
        headers={"Authorization": f"Bearer {crear_token('administrador', 7)}"},
        json={"decision": "rechazada", "motivo": "No corresponde"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["devolucion"]["reintegro_simulado"] is None
    with session_factory() as session:
        assert session.get(models.Compra, 1041).activa is True
        assert session.get(models.Zona, 1041).disponible == 2


def test_aprobacion_repetida_es_rechazada_sin_doble_liberacion(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    monkeypatch.setattr(main, "obtener_inicio_evento", lambda _: datetime.now(timezone.utc) + timedelta(days=2))
    with session_factory.begin() as session:
        session.add(models.Zona(id=1051, evento_id=105, nombre="General", disponibilidad_total=2, disponible=1, precio_unitario=80))
        crear_compra_activa(session, models, compra_id=1051, operacion_id=105, evento_id=105, cliente_id=42, tipo="no_numerada", zona_id=1051, precio=80)
    devolucion_id = solicitar_devolucion(client, crear_token(), "dev-unica", [1051]).json()["devolucion"]["id"]
    headers = {"Authorization": f"Bearer {crear_token('administrador', 7)}"}
    primera = client.patch(f"/administrador/devoluciones/{devolucion_id}", headers=headers, json={"decision": "aprobada", "motivo": "OK"})
    segunda = client.patch(f"/administrador/devoluciones/{devolucion_id}", headers=headers, json={"decision": "aprobada", "motivo": "OK"})

    assert primera.status_code == 200
    assert segunda.status_code == 409
    with session_factory() as session:
        assert session.get(models.Zona, 1051).disponible == 2


def test_aprobacion_revierte_toda_la_restauracion_si_una_entrada_falla(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    monkeypatch.setattr(main, "obtener_inicio_evento", lambda _: datetime.now(timezone.utc) + timedelta(days=2))
    with session_factory.begin() as session:
        session.add_all([
            models.Zona(id=1061, evento_id=106, nombre="General", disponibilidad_total=2, disponible=1, precio_unitario=80),
            models.Asiento(id=1062, evento_id=106, nombre="A1", estado="disponible", precio_unitario=100),
        ])
        crear_compra_activa(session, models, compra_id=1061, operacion_id=106, evento_id=106, cliente_id=42, tipo="no_numerada", zona_id=1061, precio=80)
        crear_compra_activa(session, models, compra_id=1062, operacion_id=106, evento_id=106, cliente_id=42, tipo="numerada", asiento_id=1062, precio=100, crear_operacion=False)
    devolucion_id = solicitar_devolucion(client, crear_token(), "dev-rollback", [1061, 1062]).json()["devolucion"]["id"]

    respuesta = client.patch(
        f"/administrador/devoluciones/{devolucion_id}",
        headers={"Authorization": f"Bearer {crear_token('administrador', 7)}"},
        json={"decision": "aprobada", "motivo": "OK"},
    )

    assert respuesta.status_code == 409
    with session_factory() as session:
        assert session.get(models.Zona, 1061).disponible == 1
        assert session.get(models.Compra, 1061).activa is True
        assert session.get(models.Devolucion, devolucion_id).estado == "pendiente"


def test_historial_privado_muestra_devolucion_parcial_por_entrada(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    monkeypatch.setattr(main, "obtener_inicio_evento", lambda _: datetime.now(timezone.utc) + timedelta(days=2))
    with session_factory.begin() as session:
        session.add_all([
            models.Asiento(id=1071, evento_id=107, nombre="A1", estado="vendido", fila="A", posicion=1, precio_unitario=100),
            models.Asiento(id=1072, evento_id=107, nombre="A2", estado="vendido", fila="A", posicion=2, precio_unitario=150),
        ])
        crear_compra_activa(session, models, compra_id=1071, operacion_id=107, evento_id=107, cliente_id=42, tipo="numerada", asiento_id=1071, precio=100)
        crear_compra_activa(session, models, compra_id=1072, operacion_id=107, evento_id=107, cliente_id=42, tipo="numerada", asiento_id=1072, precio=150, crear_operacion=False)
    solicitud = solicitar_devolucion(client, crear_token(), "dev-historial", [1071])
    devolucion_id = solicitud.json()["devolucion"]["id"]
    client.patch(
        f"/administrador/devoluciones/{devolucion_id}",
        headers={"Authorization": f"Bearer {crear_token('administrador', 7)}"},
        json={"decision": "aprobada", "motivo": "Aprobada"},
    )

    respuesta = client.get("/compras/mias", headers={"Authorization": f"Bearer {crear_token()}"})

    assert respuesta.status_code == 200
    compras = {compra["id"]: compra for compra in respuesta.json()["compras"]}
    assert compras[1071]["activa"] is False
    assert compras[1071]["devolucion"] == {"id": devolucion_id, "estado": "aprobada", "reintegro_simulado": 100.0}
    assert compras[1072]["activa"] is True
    assert compras[1072]["devolucion"] is None


def test_aprobacion_devolucion_actualiza_disponibilidad_solo_por_entradas_devuelta(
    ventas_database,
    monkeypatch,
):
    client, main, session_factory, models = ventas_database
    monkeypatch.setattr(main, "obtener_inicio_evento", lambda _: datetime.now(timezone.utc) + timedelta(days=2))
    with session_factory.begin() as session:
        session.add(models.Zona(id=1081, evento_id=108, nombre="General", disponibilidad_total=2, disponible=0, precio_unitario=90))
        crear_compra_activa(session, models, compra_id=1081, operacion_id=108, evento_id=108, cliente_id=42, tipo="no_numerada", zona_id=1081, precio=90)
    antes = client.get("/eventos/disponibilidad", params={"ids": [108]})
    devolucion_id = solicitar_devolucion(client, crear_token(), "dev-disponibilidad", [1081]).json()["devolucion"]["id"]
    aprobacion = client.patch(
        f"/administrador/devoluciones/{devolucion_id}",
        headers={"Authorization": f"Bearer {crear_token('administrador', 7)}"},
        json={"decision": "aprobada", "motivo": "Aprobada"},
    )
    despues = client.get("/eventos/disponibilidad", params={"ids": [108]})

    assert antes.json()["entradas_disponibles"] == {"108": 0}
    assert aprobacion.status_code == 200
    assert despues.json() == {"disponibilidad": {"108": True}, "entradas_disponibles": {"108": 1}}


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
    database.registrar_inventario_evento(
        81,
        [f"A{numero}" for numero in range(1, 25)],
        [],
    )
    database.registrar_inventario_evento(
        82,
        ["A1"],
        [ZonaCapacidad(nombre="General", capacidad=1, precio_unitario=150)],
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
        },
        "entradas_disponibles": {
            "81": 24,
            "82": 0,
            "83": 0,
        },
    }


def test_disponibilidad_agrupada_suma_asientos_y_zonas_vendibles(ventas_database):
    client, _, session_factory, models = ventas_database

    with session_factory.begin() as session:
        session.add_all([
            models.Asiento(
                evento_id=91,
                nombre="A1",
                estado="disponible",
                precio_unitario=100,
            ),
            models.Asiento(
                evento_id=91,
                nombre="A2",
                estado="vendido",
                precio_unitario=100,
            ),
            models.Asiento(
                evento_id=91,
                nombre="A3",
                estado="disponible",
                precio_unitario=None,
            ),
            models.Zona(
                evento_id=91,
                nombre="General",
                disponibilidad_total=4,
                disponible=2,
                precio_unitario=120,
            ),
            models.Zona(
                evento_id=91,
                nombre="VIP",
                disponibilidad_total=3,
                disponible=3,
                precio_unitario=180,
            ),
            models.Zona(
                evento_id=91,
                nombre="Sin precio",
                disponibilidad_total=5,
                disponible=5,
                precio_unitario=None,
            ),
            models.Zona(
                evento_id=92,
                nombre="Agotada",
                disponibilidad_total=2,
                disponible=0,
                precio_unitario=100,
            ),
        ])

    respuesta = client.get(
        "/eventos/disponibilidad",
        params={"ids": [91, 92, 93]},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "disponibilidad": {"91": True, "92": False, "93": False},
        "entradas_disponibles": {"91": 6, "92": 0, "93": 0},
    }


def test_disponibilidad_refleja_el_cambio_confirmado_de_inventario(ventas_database):
    client, _, session_factory, models = ventas_database

    with session_factory.begin() as session:
        session.add(
            models.Zona(
                id=501,
                evento_id=94,
                nombre="General",
                disponibilidad_total=2,
                disponible=2,
                precio_unitario=150,
            )
        )

    antes = client.get("/eventos/disponibilidad", params={"ids": [94]})
    with session_factory.begin() as session:
        session.query(models.Zona).filter_by(id=501).update(
            {models.Zona.disponible: 1}
        )
    despues = client.get("/eventos/disponibilidad", params={"ids": [94]})

    assert antes.json()["entradas_disponibles"] == {"94": 2}
    assert despues.json() == {
        "disponibilidad": {"94": True},
        "entradas_disponibles": {"94": 1},
    }


def test_modelo_conserva_historial_y_limita_asiento_a_una_compra_activa(
    ventas_database,
):
    _, _, session_factory, models = ventas_database

    with session_factory.begin() as session:
        asiento = models.Asiento(
            id=801,
            evento_id=801,
            nombre="A1",
            estado="vendido",
            precio_unitario=100,
        )
        operacion_historica = models.OperacionCompra(
            id=801,
            evento_id=801,
            cliente_id=1,
            operation_id="compra-historica",
            payload_hash="hash-historico",
        )
        operacion_activa = models.OperacionCompra(
            id=802,
            evento_id=801,
            cliente_id=2,
            operation_id="compra-activa",
            payload_hash="hash-activo",
        )
        session.add_all([
            asiento,
            operacion_historica,
            operacion_activa,
        ])
        session.flush()
        session.add_all([
            models.Compra(
                evento_id=801,
                cliente_id=1,
                tipo="numerada",
                asiento_id=801,
                operacion_id=801,
                operation_id="compra-historica",
                precio_unitario=100,
                activa=False,
            ),
            models.Compra(
                evento_id=801,
                cliente_id=2,
                tipo="numerada",
                asiento_id=801,
                operacion_id=802,
                operation_id="compra-activa",
                precio_unitario=100,
                activa=True,
            ),
        ])

    with pytest.raises(IntegrityError):
        with session_factory.begin() as session:
            session.add(models.Compra(
                evento_id=801,
                cliente_id=3,
                tipo="numerada",
                asiento_id=801,
                operation_id="compra-duplicada-activa",
                precio_unitario=100,
                activa=True,
            ))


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


def test_historial_no_inventa_precio_para_compras_anteriores(ventas_database):
    client, _, session_factory, models = ventas_database
    with session_factory.begin() as session:
        historica = models.OperacionCompra(
            evento_id=81,
            cliente_id=42,
            operation_id="historica-sin-precio",
            payload_hash="hash-historico",
        )
        nueva = models.OperacionCompra(
            evento_id=81,
            cliente_id=42,
            operation_id="nueva-con-precio",
            payload_hash="hash-nuevo",
            total=390,
            creada_en=datetime(2026, 12, 2, 12, 30),
        )
        general = models.OperacionCompra(
            evento_id=81,
            cliente_id=42,
            operation_id="general-con-precio",
            payload_hash="hash-general",
            total=250,
        )
        session.add_all([
            models.Asiento(
                id=101,
                evento_id=81,
                nombre="A1",
                fila="A",
                posicion=1,
                categoria="preferencial",
                precio_unitario=500,
                estado="vendido",
            ),
            models.Asiento(
                id=102,
                evento_id=81,
                nombre="B1",
                fila="B",
                posicion=1,
                categoria="intermedia",
                precio_unitario=390,
                estado="vendido",
            ),
            models.Zona(
                id=103,
                evento_id=81,
                nombre="Platea General",
                disponibilidad_total=2,
                disponible=1,
                precio_unitario=250,
            ),
            historica,
            nueva,
            general,
        ])
        session.flush()
        session.add_all([
            models.Compra(
                evento_id=81,
                cliente_id=42,
                tipo="numerada",
                asiento_id=101,
                operation_id="historica-sin-precio",
                operacion_id=historica.id,
                precio_unitario=None,
            ),
            models.Compra(
                evento_id=81,
                cliente_id=42,
                tipo="numerada",
                asiento_id=102,
                operation_id="nueva-con-precio",
                operacion_id=nueva.id,
                precio_unitario=390,
            ),
            models.Compra(
                evento_id=81,
                cliente_id=42,
                tipo="no_numerada",
                zona_id=103,
                operation_id="general-con-precio",
                operacion_id=general.id,
                precio_unitario=250,
            ),
        ])

    respuesta = client.get(
        "/compras/mias",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', 42)}",
        },
    )

    assert respuesta.status_code == 200
    compras = {
        compra["operation_id"]: compra
        for compra in respuesta.json()["compras"]
    }
    assert compras["historica-sin-precio"]["precio_unitario"] is None
    assert compras["historica-sin-precio"]["fecha_compra"] is None
    assert compras["historica-sin-precio"]["total"] is None
    assert compras["historica-sin-precio"]["asiento_etiqueta"] == "A1"
    assert compras["nueva-con-precio"]["precio_unitario"] == 390.0
    assert datetime.fromisoformat(compras["nueva-con-precio"]["fecha_compra"]).replace(tzinfo=None) == datetime(2026, 12, 2, 12, 30)
    assert compras["nueva-con-precio"]["total"] == 390.0
    assert compras["nueva-con-precio"]["asiento_etiqueta"] == "B1"
    assert compras["general-con-precio"]["zona_nombre"] == "Platea General"


def test_historial_devuelve_solo_compras_del_cliente_autenticado(ventas_database):
    client, _, session_factory, models = ventas_database
    with session_factory.begin() as session:
        session.add_all([
            models.Asiento(
                id=201,
                evento_id=82,
                nombre="A1",
                estado="vendido",
            ),
            models.Asiento(
                id=202,
                evento_id=82,
                nombre="A2",
                estado="vendido",
            ),
            models.Compra(
                evento_id=82,
                cliente_id=42,
                tipo="numerada",
                asiento_id=201,
                operation_id="compra-propia",
            ),
            models.Compra(
                evento_id=82,
                cliente_id=43,
                tipo="numerada",
                asiento_id=202,
                operation_id="compra-ajena",
            ),
        ])

    respuesta = client.get(
        "/compras/mias?cliente_id=43",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', 42)}",
        },
    )

    assert respuesta.status_code == 200
    assert [
        compra["operation_id"]
        for compra in respuesta.json()["compras"]
    ] == ["compra-propia"]
    assert respuesta.json()["compras"][0]["asiento_etiqueta"] is None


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
            "precio_unitario": 150.0,
            "idempotente": False,
            "total": 150.0,
            "saldo_aplicado": 0.0,
            "medio_pago": "simulado",
            "importe_restante": 150.0,
            "importe_pendiente": 0.0,
            "estado_pago": "confirmado_simulado",
        },
    }
    assert validaciones == [(13, token), (13, token)]
    assert factory.begin_count == 1
    assert factory.commits == 1
    assert factory.rollbacks == 0
    assert any("UPDATE asientos" in sql for sql, _ in factory.session.statements)
    insercion = next(
        parameters
        for sql, parameters in factory.session.statements
        if "INSERT INTO compras" in sql
    )
    assert insercion["precio_unitario"] == 150


def test_compra_ignora_precio_enviado_y_usa_el_precio_del_inventario(ventas):
    client, _, factory, _ = ventas
    factory.session.precio_asiento = 500

    respuesta = comprar(
        client,
        crear_token(),
        {
            "operation_id": "precio-autoritativo",
            "evento_id": 13,
            "asiento_id": 25,
            "precio_unitario": 1,
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["compra"]["precio_unitario"] == 500.0
    insercion = next(
        parameters
        for sql, parameters in factory.session.statements
        if "INSERT INTO compras" in sql
    )
    assert insercion["precio_unitario"] == 500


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
        "UPDATE zonas" in sql and "disponible = disponible - :cantidad" in sql
        for sql, _ in factory.session.statements
    )
    assert factory.commits == 1


@pytest.mark.parametrize(
    ("body", "unpriced_inventory", "update_statement"),
    [
        (
            {"operation_id": "unpriced-seat", "evento_id": 13, "asiento_id": 25},
            "precio_asiento",
            "UPDATE asientos",
        ),
        (
            {"operation_id": "unpriced-zone", "evento_id": 13, "zona_id": 31},
            "precio_zona",
            "UPDATE zonas",
        ),
    ],
)
def test_compra_rechaza_inventario_sin_precio_persistido(
    ventas,
    body,
    unpriced_inventory,
    update_statement,
):
    client, _, factory, _ = ventas
    setattr(factory.session, unpriced_inventory, None)

    respuesta = comprar(client, crear_token(), body)

    assert respuesta.status_code == 409
    assert "no tiene precio asignado" in respuesta.json()["detail"]
    assert not any(
        update_statement in sql
        for sql, _ in factory.session.statements
    )
    assert factory.commits == 0
    assert factory.rollbacks == 1


@pytest.mark.parametrize(
    "body",
    [
        {
            "operation_id": "asientos-duplicados",
            "evento_id": 13,
            "asiento_ids": [25, 25],
        },
        {
            "operation_id": "selector-combinado",
            "evento_id": 13,
            "asiento_ids": [25, 26],
            "zona_id": 31,
        },
        {
            "operation_id": "cantidad-no-positiva",
            "evento_id": 13,
            "zona_id": 31,
            "cantidad": 0,
        },
    ],
)
def test_compra_agrupada_rechaza_selectores_invalidos_sin_transaccion(
    ventas,
    body,
):
    client, _, factory, _ = ventas

    respuesta = comprar(client, crear_token(), body)

    assert respuesta.status_code == 422
    assert factory.begin_count == 0


def test_reintento_idempotente_conserva_el_contrato_y_no_actualiza_inventario(
    ventas,
):
    client, _, factory, _ = ventas
    core = importlib.import_module("app.compras_core")
    factory.session.existing_operation = {
        "id": 71,
        "evento_id": 13,
        "payload_hash": core._hash_payload_compra(13, [25], None, None),
        "total": 150,
        "saldo_aplicado": Decimal("0.00"),
        "medio_pago": "simulado",
    }
    factory.session.existing_details = [{
        "id": 72,
        "evento_id": 13,
        "tipo": "numerada",
        "asiento_id": 25,
        "zona_id": None,
        "operation_id": "op-001",
        "precio_unitario": 150,
    }]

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
    factory.session.existing_operation = {
        "id": 71,
        "evento_id": 13,
        "payload_hash": "payload-diferente",
        "total": 500,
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


def test_inventario_expone_precios_por_fila_y_zona(ventas_database):
    client, _, _, _ = ventas_database
    headers = {
        "Authorization": f"Bearer {crear_token('event_owner')}",
    }
    asientos = [
        f"A{numero}"
        for numero in range(1, 25)
    ]

    registro = client.post(
        "/interno/eventos/81/inventario",
        headers=headers,
        json={
            "asientos": asientos,
            "zonas": [
                {
                    "nombre": "General",
                    "capacidad": 3,
                    "precio_unitario": 280,
                }
            ],
        },
    )
    inventario = client.get("/eventos/81/inventario")

    assert registro.status_code == 201, registro.text
    assert inventario.status_code == 200
    por_nombre = {
        asiento["nombre"]: asiento
        for asiento in inventario.json()["asientos"]
    }
    assert (
        por_nombre["A1"]["fila"],
        por_nombre["A1"]["posicion"],
        por_nombre["A1"]["categoria"],
        por_nombre["A1"]["precio_unitario"],
    ) == ("A", 1, "preferencial", 500.0)
    assert por_nombre["A16"]["precio_unitario"] == 390.0
    assert por_nombre["A17"]["precio_unitario"] == 150.0
    assert inventario.json()["zonas"][0]["precio_unitario"] == 280.0


def test_inventario_no_estandar_sigue_sin_precio_y_no_publica_disponibilidad(
    ventas_database,
):
    client, _, _, _ = ventas_database
    headers = {
        "Authorization": f"Bearer {crear_token('event_owner')}",
    }

    registro = client.post(
        "/interno/eventos/82/inventario",
        headers=headers,
        json={"asientos": ["Asiento-custom"]},
    )
    inventario = client.get("/eventos/82/inventario")
    disponible = client.get(
        "/interno/eventos/82/inventario/disponible",
        headers=headers,
    )

    assert registro.status_code == 201
    assert inventario.json()["asientos"][0]["precio_unitario"] is None
    assert disponible.json()["disponible"] is False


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
        json={
            "asientos": [],
            "zonas": [{
                "nombre": "General",
                "capacidad": 1,
                "precio_unitario": 150,
            }],
        },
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


def crear_datos_postgresql(engine, cantidad_clientes=2, eventos_creados=None):
    while True:
        sufijo = uuid4().hex
        base_id = uuid4().int % (2_000_000_000 - cantidad_clientes - 1) + 1
        organizador_id = base_id
        clientes = list(range(base_id + 1, base_id + cantidad_clientes + 1))
        evento_id = base_id + cantidad_clientes + 1
        with engine.connect() as connection:
            existente = connection.execute(
                text("""
                    SELECT EXISTS (
                        SELECT 1 FROM asientos WHERE evento_id = :evento_id
                        UNION ALL
                        SELECT 1 FROM zonas WHERE evento_id = :evento_id
                        UNION ALL
                        SELECT 1 FROM compras WHERE evento_id = :evento_id
                    )
                """),
                {"evento_id": evento_id},
            ).scalar_one()
        if not existente:
            break
    if eventos_creados is not None:
        eventos_creados.append(evento_id)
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
    client, main, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        eventos_creados=eventos_creados,
    )
    asientos = [f"A{numero}" for numero in range(1, 25)]
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        asientos,
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asiento_id = connection.execute(
            text("""
                SELECT id FROM asientos
                WHERE evento_id = :evento_id AND nombre = 'A1'
            """),
            {"evento_id": evento_id},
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
    compra_exitosa = next(
        respuesta for respuesta in respuestas if respuesta.status_code == 201
    )
    assert compra_exitosa.json()["compra"]["precio_unitario"] == 500.0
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


def test_ventas_postgresql_migracion_preserva_historial_y_asiento_activo_unico(
    ventas_postgresql,
):
    _, _, engine, eventos_creados = ventas_postgresql
    _, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        eventos_creados=eventos_creados,
    )
    with engine.begin() as connection:
        asiento_id = connection.execute(
            text("""
                INSERT INTO asientos (evento_id, nombre, estado, precio_unitario)
                VALUES (:evento_id, :nombre, 'vendido', 321.45)
                RETURNING id
            """),
            {"evento_id": evento_id, "nombre": f"H-{sufijo}"},
        ).scalar_one()
        operacion_id = connection.execute(
            text("""
                INSERT INTO operaciones_compra
                    (evento_id, cliente_id, operation_id, payload_hash, total, creada_en)
                VALUES (:evento_id, :cliente_id, :operation_id, :payload_hash, 321.45, CURRENT_TIMESTAMP)
                RETURNING id
            """),
            {"evento_id": evento_id, "cliente_id": clientes[0], "operation_id": f"hist-{sufijo}", "payload_hash": f"hash-{sufijo}"},
        ).scalar_one()
        compra_id = connection.execute(
            text("""
                INSERT INTO compras
                    (evento_id, cliente_id, tipo, asiento_id, operacion_id, operation_id, precio_unitario)
                VALUES (:evento_id, :cliente_id, 'numerada', :asiento_id, :operacion_id, :operation_id, 321.45)
                RETURNING id
            """),
            {"evento_id": evento_id, "cliente_id": clientes[0], "asiento_id": asiento_id, "operacion_id": operacion_id, "operation_id": f"hist-{sufijo}"},
        ).scalar_one()
        historica = connection.execute(
            text("SELECT id, cliente_id, operacion_id, precio_unitario, activa FROM compras WHERE id = :id"),
            {"id": compra_id},
        ).mappings().one()
        assert dict(historica) == {
            "id": compra_id,
            "cliente_id": clientes[0],
            "operacion_id": operacion_id,
            "precio_unitario": Decimal("321.45"),
            "activa": True,
        }
        connection.execute(text("UPDATE compras SET activa = false WHERE id = :id"), {"id": compra_id})
        nueva_id = connection.execute(
            text("""
                INSERT INTO compras
                    (evento_id, cliente_id, tipo, asiento_id, operation_id, precio_unitario, activa)
                VALUES (:evento_id, :cliente_id, 'numerada', :asiento_id, :operation_id, 321.45, true)
                RETURNING id
            """),
            {"evento_id": evento_id, "cliente_id": clientes[1], "asiento_id": asiento_id, "operation_id": f"reventa-{sufijo}"},
        ).scalar_one()
        with pytest.raises(IntegrityError):
            with connection.begin_nested():
                connection.execute(
                    text("""
                        INSERT INTO compras
                            (evento_id, cliente_id, tipo, asiento_id, operation_id, precio_unitario, activa)
                        VALUES (:evento_id, :cliente_id, 'numerada', :asiento_id, :operation_id, 321.45, true)
                    """),
                    {"evento_id": evento_id, "cliente_id": clientes[0], "asiento_id": asiento_id, "operation_id": f"duplicada-{sufijo}"},
                )
        assert nueva_id > compra_id


def test_ventas_postgresql_aprobacion_concurrente_libera_inventario_una_vez(
    ventas_postgresql,
    monkeypatch,
):
    client, main, engine, eventos_creados = ventas_postgresql
    _, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    registro = registrar_inventario_postgresql(
        client,
        1,
        evento_id,
        [],
        [{"nombre": f"General-{sufijo}", "capacidad": 2, "precio_unitario": 80}],
    )
    assert registro.status_code == 201
    with engine.begin() as connection:
        zona_id = connection.execute(
            text("SELECT id FROM zonas WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
    compra = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token('cliente', clientes[0])}"},
        json={"operation_id": f"compra-{sufijo}", "evento_id": evento_id, "zona_id": zona_id},
    )
    assert compra.status_code == 201
    compra_id = compra.json()["compra"]["id"]
    database = importlib.import_module("ventas.database")
    _, devolucion = database.solicitar_devolucion(
        clientes[0],
        f"devolucion-{sufijo}",
        [compra_id],
        "Cambio de planes",
        datetime.now(timezone.utc) + timedelta(days=2),
    )
    barrera = Barrier(2)

    def aprobar(indice):
        with TestClient(main.app) as http_client:
            barrera.wait(timeout=10)
            return http_client.patch(
                f"/administrador/devoluciones/{devolucion['id']}",
                headers={"Authorization": f"Bearer {crear_token('administrador', indice)}"},
                json={"decision": "aprobada", "motivo": "Aprobada"},
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        respuestas = list(executor.map(aprobar, [700, 701]))

    assert sorted(respuesta.status_code for respuesta in respuestas) == [200, 409]
    with engine.connect() as connection:
        disponible = connection.execute(
            text("SELECT disponible FROM zonas WHERE id = :zona_id"),
            {"zona_id": zona_id},
        ).scalar_one()
        reintegro = connection.execute(
            text("SELECT reintegro_simulado FROM devoluciones WHERE id = :id"),
            {"id": devolucion["id"]},
        ).scalar_one()
    assert disponible == 2
    assert reintegro == Decimal("80.00")


def test_ventas_postgresql_asiento_devuelto_puede_revenderse_una_vez(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        eventos_creados=eventos_creados,
    )
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [f"A-{sufijo}"],
        [],
    )
    assert registro.status_code == 201
    with engine.connect() as connection:
        asiento_id = connection.execute(
            text("SELECT id FROM asientos WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
    primera = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token('cliente', clientes[0])}"},
        json={"operation_id": f"primera-{sufijo}", "evento_id": evento_id, "asiento_id": asiento_id},
    )
    assert primera.status_code == 409

    with engine.begin() as connection:
        connection.execute(
            text("UPDATE asientos SET precio_unitario = 100 WHERE id = :asiento_id"),
            {"asiento_id": asiento_id},
        )
    primera = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token('cliente', clientes[0])}"},
        json={"operation_id": f"primera-{sufijo}", "evento_id": evento_id, "asiento_id": asiento_id},
    )
    assert primera.status_code == 201
    compra_id = primera.json()["compra"]["id"]
    database = importlib.import_module("ventas.database")
    _, devolucion = database.solicitar_devolucion(
        clientes[0], f"dev-reventa-{sufijo}", [compra_id], "Cambio de planes",
        datetime.now(timezone.utc) + timedelta(days=2),
    )
    resultado = database.decidir_devolucion(
        devolucion["id"], 900, "aprobada", "Aprobada",
    )
    assert resultado["estado"] == "aprobada"
    reventa = client.post(
        "/compras",
        headers={"Authorization": f"Bearer {crear_token('cliente', clientes[1])}"},
        json={"operation_id": f"reventa-{sufijo}", "evento_id": evento_id, "asiento_id": asiento_id},
    )
    assert reventa.status_code == 201
    with engine.connect() as connection:
        activas = connection.execute(
            text("SELECT count(*) FROM compras WHERE asiento_id = :asiento_id AND activa"),
            {"asiento_id": asiento_id},
        ).scalar_one()
        historicas = connection.execute(
            text("SELECT count(*) FROM compras WHERE asiento_id = :asiento_id"),
            {"asiento_id": asiento_id},
        ).scalar_one()
    assert activas == 1
    assert historicas == 2


def test_ventas_postgresql_rechaza_asiento_sin_precio_sin_consumir_inventario(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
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

    respuesta = client.post(
        "/compras",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
        },
        json={
            "operation_id": f"{sufijo}-sin-precio",
            "evento_id": evento_id,
            "asiento_id": asiento_id,
        },
    )

    assert respuesta.status_code == 409
    assert "no tiene precio asignado" in respuesta.json()["detail"]
    with engine.connect() as connection:
        estado = connection.execute(
            text("SELECT estado FROM asientos WHERE id = :asiento_id"),
            {"asiento_id": asiento_id},
        ).scalar_one()
        compras = connection.execute(
            text("SELECT count(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
    assert estado == "disponible"
    assert compras == 0


def test_ventas_postgresql_usa_precio_persistido_e_ignora_precio_cliente(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    asientos = [f"A{numero}" for numero in range(1, 25)]
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        asientos,
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asiento_id = connection.execute(
            text("""
                SELECT id FROM asientos
                WHERE evento_id = :evento_id AND nombre = 'A1'
            """),
            {"evento_id": evento_id},
        ).scalar_one()

    respuesta = client.post(
        "/compras",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
        },
        json={
            "operation_id": f"{sufijo}-precio",
            "evento_id": evento_id,
            "asiento_id": asiento_id,
            "precio_unitario": 1,
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["compra"]["precio_unitario"] == 500.0
    with engine.connect() as connection:
        precio_cobrado = connection.execute(
            text("""
                SELECT precio_unitario FROM compras
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_id},
        ).scalar_one()
    assert float(precio_cobrado) == 500.0


def test_ventas_postgresql_compra_multiple_asientos_en_una_operacion(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [f"A{numero}" for numero in range(1, 25)],
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asientos = dict(connection.execute(
            text("""
                SELECT nombre, id FROM asientos
                WHERE evento_id = :evento_id AND nombre IN ('A1', 'A9')
            """),
            {"evento_id": evento_id},
        ).all())

    respuesta = client.post(
        "/compras",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
        },
        json={
            "operation_id": f"{sufijo}-multi-seat",
            "evento_id": evento_id,
            "asiento_ids": [asientos["A9"], asientos["A1"]],
        },
    )

    assert respuesta.status_code == 201
    operacion = respuesta.json()["compra"]
    assert operacion["total"] == 890.0
    assert [
        compra["asiento_id"] for compra in operacion["compras"]
    ] == [asientos["A9"], asientos["A1"]]
    assert [compra["precio_unitario"] for compra in operacion["compras"]] == [
        390.0,
        500.0,
    ]
    with engine.connect() as connection:
        estados = dict(connection.execute(
            text("""
                SELECT nombre, estado FROM asientos
                WHERE evento_id = :evento_id AND nombre IN ('A1', 'A9')
            """),
            {"evento_id": evento_id},
        ).all())
        cantidad_compras = connection.execute(
            text("SELECT count(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
    assert estados == {"A1": "vendido", "A9": "vendido"}
    assert cantidad_compras == 2


def test_ventas_postgresql_compra_multiple_revierte_si_falta_un_asiento(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [f"A{numero}" for numero in range(1, 25)],
        [],
    )
    assert registro.status_code == 201

    with engine.begin() as connection:
        asientos = dict(connection.execute(
            text("""
                SELECT nombre, id FROM asientos
                WHERE evento_id = :evento_id AND nombre IN ('A1', 'A2')
            """),
            {"evento_id": evento_id},
        ).all())
        connection.execute(
            text("""
                UPDATE asientos SET estado = 'vendido'
                WHERE id = :asiento_id
            """),
            {"asiento_id": asientos["A2"]},
        )

    respuesta = client.post(
        "/compras",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
        },
        json={
            "operation_id": f"{sufijo}-multi-seat-rollback",
            "evento_id": evento_id,
            "asiento_ids": [asientos["A1"], asientos["A2"]],
        },
    )

    assert respuesta.status_code == 409
    with engine.connect() as connection:
        estados = dict(connection.execute(
            text("""
                SELECT nombre, estado FROM asientos
                WHERE evento_id = :evento_id AND nombre IN ('A1', 'A2')
            """),
            {"evento_id": evento_id},
        ).all())
        cantidad_compras = connection.execute(
            text("SELECT count(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
    assert estados == {"A1": "disponible", "A2": "vendido"}
    assert cantidad_compras == 0


def test_ventas_postgresql_cantidad_general_es_atomica(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    nombre_zona = f"General-{sufijo}"
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [],
        [{
            "nombre": nombre_zona,
            "capacidad": 2,
            "precio_unitario": 150,
        }],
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

    headers = {
        "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
    }
    insuficiente = client.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": f"{sufijo}-general-insuficiente",
            "evento_id": evento_id,
            "zona_id": zona_id,
            "cantidad": 3,
        },
    )
    assert insuficiente.status_code == 409
    with engine.connect() as connection:
        disponible = connection.execute(
            text("SELECT disponible FROM zonas WHERE id = :zona_id"),
            {"zona_id": zona_id},
        ).scalar_one()
        cantidad_compras = connection.execute(
            text("SELECT count(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
    assert disponible == 2
    assert cantidad_compras == 0

    comprada = client.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": f"{sufijo}-general-valida",
            "evento_id": evento_id,
            "zona_id": zona_id,
            "cantidad": 2,
        },
    )
    assert comprada.status_code == 201
    operacion = comprada.json()["compra"]
    assert len(operacion["compras"]) == 2
    assert operacion["total"] == 300.0
    assert all(
        compra["precio_unitario"] == 150.0
        for compra in operacion["compras"]
    )
    with engine.connect() as connection:
        disponible = connection.execute(
            text("SELECT disponible FROM zonas WHERE id = :zona_id"),
            {"zona_id": zona_id},
        ).scalar_one()
        cantidad_compras = connection.execute(
            text("SELECT count(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
    assert disponible == 0
    assert cantidad_compras == 2


def test_ventas_postgresql_replay_agrupado_ignora_orden_de_asientos(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [f"A{numero}" for numero in range(1, 25)],
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asientos = dict(connection.execute(
            text("""
                SELECT nombre, id FROM asientos
                WHERE evento_id = :evento_id AND nombre IN ('A1', 'A9')
            """),
            {"evento_id": evento_id},
        ).all())

    operation_id = f"{sufijo}-agrupada-replay"
    headers = {
        "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
    }
    original = client.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operation_id,
            "evento_id": evento_id,
            "asiento_ids": [asientos["A1"], asientos["A9"]],
        },
    )
    repetida = client.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operation_id,
            "evento_id": evento_id,
            "asiento_ids": [asientos["A9"], asientos["A1"]],
        },
    )

    assert original.status_code == 201
    assert repetida.status_code == 200
    assert repetida.json()["compra"]["idempotente"] is True
    assert repetida.json()["compra"]["total"] == 890.0
    assert repetida.json()["compra"]["compras"] == (
        original.json()["compra"]["compras"]
    )
    with engine.connect() as connection:
        compras = connection.execute(
            text("""
                SELECT count(*) FROM compras
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_id},
        ).scalar_one()
        operaciones = connection.execute(
            text("""
                SELECT count(*) FROM operaciones_compra
                WHERE cliente_id = :cliente_id
                AND operation_id = :operation_id
            """),
            {
                "cliente_id": clientes[0],
                "operation_id": operation_id,
            },
        ).scalar_one()
    assert compras == 2
    assert operaciones == 1


def test_ventas_postgresql_payload_agrupado_conflictivo_no_consumo_asientos(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [f"A{numero}" for numero in range(1, 25)],
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asientos = dict(connection.execute(
            text("""
                SELECT nombre, id FROM asientos
                WHERE evento_id = :evento_id AND nombre IN ('A1', 'A2', 'A9', 'A10')
            """),
            {"evento_id": evento_id},
        ).all())

    operation_id = f"{sufijo}-payload-conflictivo"
    headers = {
        "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
    }
    original = client.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operation_id,
            "evento_id": evento_id,
            "asiento_ids": [asientos["A1"], asientos["A2"]],
        },
    )
    conflicto = client.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operation_id,
            "evento_id": evento_id,
            "asiento_ids": [asientos["A9"], asientos["A10"]],
        },
    )

    assert original.status_code == 201
    assert conflicto.status_code == 409
    assert "operation_id" in conflicto.json()["detail"]
    with engine.connect() as connection:
        estados = dict(connection.execute(
            text("""
                SELECT nombre, estado FROM asientos
                WHERE evento_id = :evento_id
                AND nombre IN ('A1', 'A2', 'A9', 'A10')
            """),
            {"evento_id": evento_id},
        ).all())
        compras = connection.execute(
            text("SELECT count(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
    assert estados == {
        "A1": "vendido",
        "A2": "vendido",
        "A9": "disponible",
        "A10": "disponible",
    }
    assert compras == 2


def test_ventas_postgresql_replay_concurrente_devuelve_compra_existente(
    ventas_postgresql,
):
    client, main, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    asientos = [f"A{numero}" for numero in range(1, 25)]
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        asientos,
        [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asientos_ids = dict(connection.execute(
            text("""
                SELECT nombre, id FROM asientos
                WHERE evento_id = :evento_id AND nombre IN ('A1', 'A9')
            """),
            {"evento_id": evento_id},
        ).all())

    operation_id = f"{sufijo}-concurrent-replay"
    barrera = Barrier(2)

    def comprar():
        with TestClient(main.app) as http_client:
            barrera.wait(timeout=10)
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
                    "asiento_ids": [
                        asientos_ids["A1"],
                        asientos_ids["A9"],
                    ],
                },
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        respuestas = list(executor.map(lambda _: comprar(), range(2)))

    assert sorted(respuesta.status_code for respuesta in respuestas) == [200, 201]
    operaciones = [respuesta.json()["compra"] for respuesta in respuestas]
    ids_compra = [
        {compra["id"] for compra in operacion["compras"]}
        for operacion in operaciones
    ]
    assert ids_compra[0] == ids_compra[1]
    assert len(ids_compra[0]) == 2
    assert all(operacion["total"] == 890.0 for operacion in operaciones)
    assert sum(
        operacion["idempotente"] is True
        for operacion in operaciones
    ) == 1


def test_ventas_postgresql_concurrencia_no_agota_zona_dos_veces(
    ventas_postgresql,
):
    client, main, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        eventos_creados=eventos_creados,
    )
    nombre_zona = f"Zona-{sufijo}"
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [],
        [{
            "nombre": nombre_zona,
            "capacidad": 1,
            "precio_unitario": 150,
        }],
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
    compra_exitosa = next(
        respuesta for respuesta in respuestas if respuesta.status_code == 201
    )
    assert compra_exitosa.json()["compra"]["precio_unitario"] == 150.0
    with engine.connect() as connection:
        cantidad = connection.execute(
            text("SELECT COUNT(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()
        disponible = connection.execute(
            text("SELECT disponible FROM zonas WHERE id = :zona_id"),
            {"zona_id": zona_id},
        ).scalar_one()
        precio_unitario = connection.execute(
            text("SELECT precio_unitario FROM zonas WHERE id = :zona_id"),
            {"zona_id": zona_id},
        ).scalar_one()
    assert cantidad == 1
    assert disponible == 0
    assert float(precio_unitario) == 150.0


def test_ventas_postgresql_idempotencia_y_conflicto_no_consumen_de_mas(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        eventos_creados=eventos_creados,
    )
    inventario = [f"A{numero}" for numero in range(1, 25)]
    asientos = ["A1", "A2"]
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        inventario,
        [],
    )
    assert registro.status_code == 201

    from ventas.colas import consultar_configuracion
    configuracion = consultar_configuracion(evento_id)
    assert configuracion["habilitada"] is False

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
    estados_por_nombre = {nombre: estado for nombre, estado in estados}
    assert all(estados_por_nombre[nombre] == "vendido" for nombre in asientos)
    assert sum(estado == "vendido" for estado in estados_por_nombre.values()) == 2


def test_ventas_postgresql_replay_reconoce_hash_historico_de_migracion(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [f"A{numero}" for numero in range(1, 25)],
        [],
    )
    assert registro.status_code == 201

    operation_id = f"{sufijo}-operacion-historica"
    with engine.begin() as connection:
        asiento_id = connection.execute(
            text("""
                SELECT id FROM asientos
                WHERE evento_id = :evento_id AND nombre = 'A1'
            """),
            {"evento_id": evento_id},
        ).scalar_one()
        payload_hash = hashlib.md5(
            f"{evento_id}|numerada|{asiento_id}|".encode("utf-8")
        ).hexdigest()
        operacion_id = connection.execute(
            text("""
                INSERT INTO operaciones_compra (
                    evento_id,
                    cliente_id,
                    operation_id,
                    payload_hash
                )
                VALUES (
                    :evento_id,
                    :cliente_id,
                    :operation_id,
                    :payload_hash
                )
                RETURNING id
            """),
            {
                "evento_id": evento_id,
                "cliente_id": clientes[0],
                "operation_id": operation_id,
                "payload_hash": payload_hash,
            },
        ).scalar_one()
        connection.execute(
            text("UPDATE asientos SET estado = 'vendido' WHERE id = :id"),
            {"id": asiento_id},
        )
        compra_id = connection.execute(
            text("""
                INSERT INTO compras (
                    evento_id,
                    cliente_id,
                    tipo,
                    asiento_id,
                    operation_id,
                    operacion_id
                )
                VALUES (
                    :evento_id,
                    :cliente_id,
                    'numerada',
                    :asiento_id,
                    :operation_id,
                    :operacion_id
                )
                RETURNING id
            """),
            {
                "evento_id": evento_id,
                "cliente_id": clientes[0],
                "asiento_id": asiento_id,
                "operation_id": operation_id,
                "operacion_id": operacion_id,
            },
        ).scalar_one()

    respuesta = client.post(
        "/compras",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
        },
        json={
            "operation_id": operation_id,
            "evento_id": evento_id,
            "asiento_id": asiento_id,
        },
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["compra"]["id"] == compra_id
    assert respuesta.json()["compra"]["idempotente"] is True
    assert respuesta.json()["compra"]["precio_unitario"] is None


def test_ventas_postgresql_historial_preserva_precio_historico_nulo(
    ventas_postgresql,
):
    client, _, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        [f"A{numero}" for numero in range(1, 25)],
        [],
    )
    assert registro.status_code == 201

    historica_operation_id = f"{sufijo}-historial-historico"
    with engine.begin() as connection:
        asientos = dict(connection.execute(
            text("""
                SELECT nombre, id FROM asientos
                WHERE evento_id = :evento_id AND nombre IN ('A1', 'A2')
            """),
            {"evento_id": evento_id},
        ).all())
        payload_hash = hashlib.md5(
            (
                f"{evento_id}|numerada|{asientos['A1']}|"
            ).encode("utf-8")
        ).hexdigest()
        operacion_id = connection.execute(
            text("""
                INSERT INTO operaciones_compra (
                    evento_id,
                    cliente_id,
                    operation_id,
                    payload_hash
                )
                VALUES (
                    :evento_id,
                    :cliente_id,
                    :operation_id,
                    :payload_hash
                )
                RETURNING id
            """),
            {
                "evento_id": evento_id,
                "cliente_id": clientes[0],
                "operation_id": historica_operation_id,
                "payload_hash": payload_hash,
            },
        ).scalar_one()
        connection.execute(
            text("UPDATE asientos SET estado = 'vendido' WHERE id = :id"),
            {"id": asientos["A1"]},
        )
        historica_id = connection.execute(
            text("""
                INSERT INTO compras (
                    evento_id,
                    cliente_id,
                    tipo,
                    asiento_id,
                    operation_id,
                    operacion_id
                )
                VALUES (
                    :evento_id,
                    :cliente_id,
                    'numerada',
                    :asiento_id,
                    :operation_id,
                    :operacion_id
                )
                RETURNING id
            """),
            {
                "evento_id": evento_id,
                "cliente_id": clientes[0],
                "asiento_id": asientos["A1"],
                "operation_id": historica_operation_id,
                "operacion_id": operacion_id,
            },
        ).scalar_one()

    nueva = client.post(
        "/compras",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
        },
        json={
            "operation_id": f"{sufijo}-historial-nuevo",
            "evento_id": evento_id,
            "asiento_id": asientos["A2"],
        },
    )
    assert nueva.status_code == 201

    historial = client.get(
        "/compras/mias",
        headers={
            "Authorization": f"Bearer {crear_token('cliente', clientes[0])}",
        },
    )

    assert historial.status_code == 200
    compras_por_id = {
        compra["id"]: compra
        for compra in historial.json()["compras"]
    }
    assert compras_por_id[historica_id]["precio_unitario"] is None
    assert compras_por_id[nueva.json()["compra"]["id"]]["precio_unitario"] == 500.0


def test_ventas_postgresql_error_de_unicidad_revierte_reserva_parcial(
    ventas_postgresql,
):
    client, main, engine, eventos_creados = ventas_postgresql
    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=1,
        eventos_creados=eventos_creados,
    )
    inventario = [f"A{numero}" for numero in range(1, 25)]
    asientos = ["A1", "A2"]
    registro = registrar_inventario_postgresql(
        client,
        organizador_id,
        evento_id,
        inventario,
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

    def comprar(asiento_id):
        with TestClient(main.app) as http_client:
            barrera.wait(timeout=10)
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

    with ThreadPoolExecutor(max_workers=2) as executor:
        respuestas = list(executor.map(
            comprar,
            [asiento_ids[asientos[0]], asiento_ids[asientos[1]]],
        ))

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
    estados_por_nombre = {nombre: estado for nombre, estado in estados}
    assert sorted(estados_por_nombre[nombre] for nombre in asientos) == [
        "disponible",
        "vendido",
    ]


@pytest.mark.parametrize("diferenciado", [False, True])
def test_configurable_postgresql_200_asientos(ventas_postgresql, diferenciado):
    client, _, engine, eventos = ventas_postgresql
    owner, clientes, evento, sufijo = crear_datos_postgresql(engine, eventos_creados=eventos)
    headers = {"Authorization": f"Bearer {crear_token('event_owner', owner)}"}
    detalles = []
    for f in range(20):
        fila = chr(65 + f)
        categoria, precio = (("preferencial", 500) if f < 5 else ("intermedia", 390) if f < 12 else ("economica", 150)) if diferenciado else ("economica", 100)
        for pos in range(1, 11):
            detalles.append(dict(nombre=f"{fila}{pos}", fila=fila, posicion=pos, categoria=categoria, precio_unitario=precio))
    ruta = f"/interno/eventos/{evento}/inventario"
    body = {"asientos_detallados": detalles}
    r = client.post(ruta, headers=headers, json=body)
    assert r.status_code == 201, r.text
    r = client.post(ruta, headers=headers, json=body)
    assert r.status_code == 200, r.text
    r = client.get(f"/eventos/{evento}/inventario")
    assert r.status_code == 200, r.text
    asientos = {a["nombre"]: a for a in r.json()["asientos"]}
    assert len(asientos) == 200
    for esperado in detalles:
        actual = asientos[esperado["nombre"]]
        assert all(actual[k] == val for k, val in esperado.items())
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM asientos WHERE evento_id=:e"), {"e": evento}).scalar_one() == 200
    ids = [asientos[n]["id"] for n in ("A10", "T10")]
    compra = {"evento_id": evento, "operation_id": sufijo, "asiento_ids": ids}
    h = {"Authorization": f"Bearer {crear_token('cliente', clientes[0])}"}
    r = client.post("/compras", headers=h, json=compra)
    assert r.status_code == 201, r.text
    assert r.json()["compra"]["total"] == (650 if diferenciado else 200)
    r = client.post("/compras", headers=h, json=compra)
    assert r.status_code == 200, r.text
    assert r.json()["compra"]["idempotente"] is True
    r = client.post("/compras", headers={"Authorization": f"Bearer {crear_token('cliente', clientes[1])}"}, json={**compra, "operation_id": sufijo + "-otro"})
    assert r.status_code == 409, r.text
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM compras WHERE evento_id=:e"), {"e": evento}).scalar_one() == 2
        assert conn.execute(text("SELECT count(*) FROM asientos WHERE evento_id=:e AND estado='vendido'"), {"e": evento}).scalar_one() == 2


@pytest.mark.parametrize("cantidad_clientes", [10, 50, 100])
def test_estres_compra_mismo_asiento(ventas_postgresql, cantidad_clientes):
    from time import perf_counter
    from collections import Counter

    client, main, engine, eventos_creados = ventas_postgresql

    organizador_id, clientes, evento_id, sufijo = crear_datos_postgresql(
        engine,
        cantidad_clientes=cantidad_clientes,
        eventos_creados=eventos_creados,
    )

    registro = registrar_inventario_postgresql(
        client, organizador_id, evento_id,
        [f"A{i}" for i in range(1, 25)], [],
    )
    assert registro.status_code == 201

    with engine.connect() as connection:
        asiento_id = connection.execute(
            text("SELECT id FROM asientos WHERE evento_id = :evento_id AND nombre = 'A1'"),
            {"evento_id": evento_id},
        ).scalar_one()

    barrera = Barrier(cantidad_clientes)

    def comprar(cliente_id):
        with TestClient(main.app) as http_client:
            barrera.wait(timeout=120)
            inicio = perf_counter()

            respuesta = http_client.post(
                "/compras",
                headers={
                    "Authorization": f"Bearer {crear_token('cliente', cliente_id)}"
                },
                json={
                    "operation_id": f"{sufijo}-{cliente_id}",
                    "evento_id": evento_id,
                    "asiento_id": asiento_id,
                },
            )

            return respuesta.status_code, perf_counter() - inicio

    inicio_total = perf_counter()

    with ThreadPoolExecutor(max_workers=cantidad_clientes) as executor:
        resultados = list(executor.map(comprar, clientes))

    duracion = perf_counter() - inicio_total
    estados = Counter(codigo for codigo, _ in resultados)
    tiempos = [tiempo for _, tiempo in resultados]

    with engine.connect() as connection:
        cantidad = connection.execute(
            text("SELECT COUNT(*) FROM compras WHERE evento_id = :evento_id"),
            {"evento_id": evento_id},
        ).scalar_one()

        estado = connection.execute(
            text("SELECT estado FROM asientos WHERE id = :asiento_id"),
            {"asiento_id": asiento_id},
        ).scalar_one()

    print(f"\nClientes simultaneos: {cantidad_clientes}")
    print(f"Compras exitosas: {estados[201]}")
    print(f"Conflictos controlados: {estados[409]}")
    print(f"Errores inesperados: {cantidad_clientes - estados[201] - estados[409]}")
    print(f"Compras registradas en PostgreSQL: {cantidad}")
    print(f"Duracion total: {duracion:.2f} segundos")
    print(f"Respuesta promedio: {sum(tiempos)/len(tiempos):.3f} segundos")
    print(f"Respuesta maxima: {max(tiempos):.3f} segundos")

    assert estados[201] == 1
    assert estados[409] == cantidad_clientes - 1
    assert cantidad == 1
    assert estado == "vendido"
