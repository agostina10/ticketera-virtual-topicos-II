from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def _cola_sqlite(monkeypatch):
    from ventas import colas, models

    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    models.Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(colas, "SessionLocal", factory)
    return colas, engine


def test_fifo_independencia_idempotencia_y_cancelacion(monkeypatch):
    colas, engine = _cola_sqlite(monkeypatch)
    try:
        colas.configurar_cola(10, True, capacidad_simultanea=1, maximo_pendientes=2, duracion_turno_segundos=600)
        colas.configurar_cola(20, True, capacidad_simultanea=1, maximo_pendientes=2, duracion_turno_segundos=600)
        primero = colas.ingresar_a_cola(1, 10, "op-a")
        segundo = colas.ingresar_a_cola(2, 10, "op-b")
        otro_evento = colas.ingresar_a_cola(3, 20, "op-c")
        repetido = colas.ingresar_a_cola(1, 10, "op-a")

        assert primero["estado"] == "habilitado"
        assert segundo["estado"] == "esperando" and segundo["posicion"] == 1
        assert otro_evento["estado"] == "habilitado"
        assert repetido["id"] == primero["id"]

        colas.cancelar_solicitud(1, primero["id"])
        promovido = colas.consultar_solicitud(2, segundo["id"])
        assert promovido["estado"] == "habilitado"
    finally:
        engine.dispose()


def test_vencimiento_libera_turno_y_backpressure(monkeypatch):
    colas, engine = _cola_sqlite(monkeypatch)
    try:
        inicio = datetime(2026, 12, 12, tzinfo=timezone.utc)
        colas.configurar_cola(30, True, capacidad_simultanea=1, maximo_pendientes=1, duracion_turno_segundos=60)
        primero = colas.ingresar_a_cola(1, 30, "op-1", ahora=inicio)
        segundo = colas.ingresar_a_cola(2, 30, "op-2", ahora=inicio)
        assert primero["estado"] == "habilitado"
        assert segundo["posicion"] == 1

        estado_primero = colas.consultar_solicitud(1, primero["id"], ahora=inicio + timedelta(seconds=61))
        estado_segundo = colas.consultar_solicitud(2, segundo["id"], ahora=inicio + timedelta(seconds=61))
        assert estado_primero["estado"] == "vencido"
        assert estado_segundo["estado"] == "habilitado"
    finally:
        engine.dispose()


def test_concurrencia_postgresql_no_duplica_secuencias():
    """La base aislada se usa después de aplicar la migración 0005."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from ventas import colas

    evento_id = uuid4().int % 1_000_000_000 + 1_000_000_000
    colas.configurar_cola(evento_id, True, capacidad_simultanea=1, maximo_pendientes=10, duracion_turno_segundos=600)
    barrera = Barrier(2)
    try:
        def ingresar(cliente):
            barrera.wait(timeout=10)
            return colas.ingresar_a_cola(cliente, evento_id, f"op-{cliente}-{evento_id}")

        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(executor.map(ingresar, (901001, 901002)))
        assert sorted(resultado["id"] for resultado in resultados)
        assert sum(resultado["estado"] == "habilitado" for resultado in resultados) == 1
    finally:
        from ventas.models import SolicitudColaEvento, ConfiguracionColaEvento
        with colas.SessionLocal.begin() as session:
            session.query(SolicitudColaEvento).filter(SolicitudColaEvento.evento_id == evento_id).delete(synchronize_session=False)
            session.query(ConfiguracionColaEvento).filter(ConfiguracionColaEvento.evento_id == evento_id).delete(synchronize_session=False)


def test_ventas_exige_turno_solo_cuando_la_cola_esta_activa(monkeypatch):
    from fastapi.testclient import TestClient
    from app.seguridad import generar_token
    from ventas import colas, main

    _, engine = _cola_sqlite(monkeypatch)
    monkeypatch.setattr(main, "validar_evento_publicado", lambda *_: None)
    monkeypatch.setattr(
        main,
        "procesar_compra_agrupada",
        lambda *args, **kwargs: ("creada", {"operation_id": "op-con-turno"}),
    )
    try:
        colas.configurar_cola(40, True)
        token = generar_token(42, "cliente")
        headers = {"Authorization": f"Bearer {token}"}
        compra = {"operation_id": "op-con-turno", "evento_id": 40, "asiento_id": 7}
        with TestClient(main.app) as client:
            sin_turno = client.post("/compras", headers=headers, json=compra)
            assert sin_turno.status_code == 409
            assert "turno habilitado" in sin_turno.json()["detail"]

            solicitud = colas.ingresar_a_cola(42, 40, "cola-op-con-turno")
            assert solicitud["estado"] == "habilitado"
            con_turno = client.post("/compras", headers=headers, json=compra)
            assert con_turno.status_code == 201
            assert colas.consultar_solicitud(42, solicitud["id"])["estado"] == "comprado"
    finally:
        engine.dispose()
