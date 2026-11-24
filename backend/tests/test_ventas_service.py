import importlib
from contextlib import AbstractContextManager

import pytest
from fastapi.testclient import TestClient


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

    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(main, "validar_evento_publicado", validar_publicacion)

    with TestClient(main.app) as client:
        yield client, main, factory, validaciones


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
