import importlib
from contextlib import AbstractContextManager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def gateway_store(monkeypatch):
    monkeypatch.setenv(
        "GATEWAY_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_gateway",
    )
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "clave-secreta-de-prueba-con-longitud-suficiente",
    )

    database = importlib.import_module("gateway.database")
    models = importlib.import_module("gateway.models")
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

    yield database, models, test_session

    test_engine.dispose()


def test_buscar_usuario_por_email_devuelve_campos_y_hash_sin_cambios(
    gateway_store,
):
    database, models, session_factory = gateway_store
    hash_guardado = "$2b$12$hash-existente-de-prueba"

    with session_factory.begin() as session:
        session.add(models.Usuario(
            id=42,
            nombre="Cliente",
            email="cliente@example.com",
            rol="cliente",
            contrasena_hash=hash_guardado,
        ))

    assert database.buscar_usuario_por_email("cliente@example.com") == (
        42,
        "Cliente",
        "cliente@example.com",
        "cliente",
        hash_guardado,
    )
    assert database.buscar_usuario_por_email("ausente@example.com") is None


def test_modelo_aplica_unicidad_de_email(gateway_store):
    _, models, session_factory = gateway_store

    with session_factory.begin() as session:
        session.add(models.Usuario(
            id=1,
            nombre="Uno",
            email="duplicado@example.com",
            rol="cliente",
            contrasena_hash=None,
        ))

    with pytest.raises(IntegrityError):
        with session_factory.begin() as session:
            session.add(models.Usuario(
                id=2,
                nombre="Dos",
                email="duplicado@example.com",
                rol="event_owner",
                contrasena_hash=None,
            ))


def test_login_usa_persistencia_gateway_y_conserva_respuesta(
    gateway_store,
):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    contrasena = "clave-segura-123"
    hash_guardado = seguridad.generar_hash(contrasena)

    with session_factory.begin() as session:
        session.add(models.Usuario(
            id=73,
            nombre="Usuario",
            email="usuario@example.com",
            rol="cliente",
            contrasena_hash=hash_guardado,
        ))

    with TestClient(main.app) as client:
        respuesta = client.post(
            "/login",
            json={
                "email": "usuario@example.com",
                "contrasena": contrasena,
            },
        )

    assert respuesta.status_code == 200
    assert respuesta.json()["mensaje"] == "Inicio de sesión correcto"
    assert respuesta.json()["token_type"] == "bearer"
    assert respuesta.json()["usuario"] == {
        "id": 73,
        "nombre": "Usuario",
        "email": "usuario@example.com",
        "rol": "cliente",
    }
    assert seguridad.verificar_token(
        respuesta.json()["access_token"]
    )["sub"] == "73"
    assert database.buscar_usuario_por_email("usuario@example.com")[4] == (
        hash_guardado
    )


def test_gateway_conserva_ruta_inicio_y_respuesta_de_administrador(
    gateway_store,
):
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")

    with TestClient(main.app) as client:
        inicio = client.get("/")
        validacion = client.get("/validar-rol/event_owner")
        administrador = client.get(
            "/administrador",
            headers={
                "Authorization": (
                    "Bearer "
                    + seguridad.generar_token(73, "administrador")
                )
            },
        )

    assert inicio.status_code == 200
    assert inicio.json() == {
        "mensaje": "Bienvenido al sistema de ticketera",
    }
    assert validacion.status_code == 200
    assert validacion.json() == {"resultado": "Rol válido"}
    assert administrador.status_code == 200
    assert administrador.json() == {
        "mensaje": "Acceso autorizado para administrador",
        "usuario": "73",
        "rol": "administrador",
    }


def test_registro_publico_crea_cliente_con_contrasena_hasheada(gateway_store):
    database, _, _ = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    contrasena = "clave-segura-123"

    with TestClient(main.app) as client:
        respuesta = client.post(
            "/usuarios",
            json={
                "nombre": "Nuevo cliente",
                "email": "nuevo@example.com",
                "contrasena": contrasena,
            },
        )

    assert respuesta.status_code == 201
    assert respuesta.json() == {
        "mensaje": "Usuario guardado correctamente",
        "nombre": "Nuevo cliente",
        "email": "nuevo@example.com",
        "rol": "cliente",
    }
    guardado = database.buscar_usuario_por_email("nuevo@example.com")
    assert guardado[3] == "cliente"
    assert guardado[4] != contrasena
    assert seguridad.verificar_contrasena(contrasena, guardado[4])


def test_registro_rechaza_email_duplicado(gateway_store):
    _, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    with session_factory.begin() as session:
        session.add(models.Usuario(
            nombre="Existente",
            email="duplicado@example.com",
            rol="cliente",
            contrasena_hash="hash",
        ))

    with TestClient(main.app) as client:
        respuesta = client.post(
            "/usuarios",
            json={
                "nombre": "Otro",
                "email": "duplicado@example.com",
                "contrasena": "clave-segura-123",
            },
        )

    assert respuesta.status_code == 409
    assert respuesta.json()["detail"] == (
        "El correo electrónico ya está registrado"
    )


def test_administracion_de_usuarios_exige_admin_y_respeta_rol(gateway_store):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    with session_factory.begin() as session:
        session.add(models.Usuario(
            nombre="Cliente",
            email="cliente@example.com",
            rol="cliente",
            contrasena_hash="hash",
        ))

    payload = {
        "nombre": "Organizador",
        "email": "organizador@example.com",
        "contrasena": "clave-segura-123",
        "rol": "event_owner",
    }
    with TestClient(main.app) as client:
        denegada = client.post(
            "/administrador/usuarios",
            headers={
                "Authorization": (
                    "Bearer "
                    + seguridad.generar_token(1, "cliente")
                )
            },
            json=payload,
        )
        aceptada = client.post(
            "/administrador/usuarios",
            headers={
                "Authorization": (
                    "Bearer "
                    + seguridad.generar_token(2, "administrador")
                )
            },
            json=payload,
        )

    assert denegada.status_code == 403
    assert aceptada.status_code == 201
    assert aceptada.json() == {
        "mensaje": "Usuario creado por administrador",
        "nombre": "Organizador",
        "email": "organizador@example.com",
        "rol": "event_owner",
    }
    assert database.buscar_usuario_por_email("organizador@example.com")[3] == (
        "event_owner"
    )


def test_persistencia_gateway_no_usa_database_url_como_fallback(monkeypatch):
    monkeypatch.delenv("GATEWAY_DATABASE_URL", raising=False)
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/monolith",
    )
    database = importlib.import_module("gateway.database")

    with pytest.raises(RuntimeError, match="GATEWAY_DATABASE_URL"):
        database.obtener_gateway_database_url()


class Resultado:
    def __init__(self, scalar=None, filas=(), fila=None):
        self._scalar = scalar
        self._filas = filas
        self._fila = fila

    def scalar_one(self):
        return self._scalar

    def scalar_one_or_none(self):
        return self._scalar

    def mappings(self):
        return self

    def all(self):
        return list(self._filas)

    def one_or_none(self):
        return self._fila

    def one(self):
        return self._fila


class Transaccion(AbstractContextManager):
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        _ = exc_type, exc_value, traceback
        return False


class ConexionOrigen:
    def __init__(self, usuarios):
        self.usuarios = usuarios
        self.sentencias = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        _ = exc_type, exc_value, traceback
        return False

    def begin(self):
        return Transaccion()

    def exec_driver_sql(self, sentencia):
        self.sentencias.append(sentencia)

    def execute(self, sentencia):
        sql = str(sentencia)
        self.sentencias.append(sql)
        if sql == "SELECT COUNT(*) FROM usuarios":
            return Resultado(scalar=len(self.usuarios))
        return Resultado(filas=self.usuarios)


class EngineOrigen:
    def __init__(self, usuarios):
        self.connection = ConexionOrigen(usuarios)

    def connect(self):
        return self.connection


def usuario(
    usuario_id=1,
    email="usuario@example.com",
    rol="cliente",
    contrasena_hash="$2b$hash",
):
    return {
        "id": usuario_id,
        "nombre": "Usuario",
        "email": email,
        "rol": rol,
        "contrasena_hash": contrasena_hash,
    }


def test_importador_lee_origen_en_transaccion_read_only():
    engine = EngineOrigen((usuario(),))

    usuarios = importlib.import_module(
        "gateway.importar_usuarios"
    )._leer_usuarios_origen(engine)

    assert usuarios == (usuario(),)
    assert engine.connection.sentencias[0] == (
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
    )
    assert all(
        sentencia.strip().startswith("SELECT ")
        or sentencia.strip().startswith("SET TRANSACTION ")
        for sentencia in engine.connection.sentencias
    )


def test_importador_preserva_hash_y_planifica_solo_usuarios_faltantes():
    importer = importlib.import_module("gateway.importar_usuarios")
    origen = (usuario(), usuario(2, "otro@example.com", "event_owner"))
    destino = (usuario(),)

    plan = importer.planificar_importacion(origen, destino)

    assert plan.identicos == 1
    assert plan.usuarios_a_insertar == (origen[1],)
    assert plan.usuarios_a_insertar[0]["contrasena_hash"] == "$2b$hash"


def test_importador_rechaza_ids_conflictivos_y_emails_con_ids_distintos():
    importer = importlib.import_module("gateway.importar_usuarios")

    with pytest.raises(importer.ImportacionError, match="IDs con datos distintos"):
        importer.planificar_importacion(
            (usuario(),),
            (usuario(1, "cambiado@example.com"),),
        )

    with pytest.raises(
        importer.ImportacionError,
        match="emails asociados a IDs distintos",
    ):
        importer.planificar_importacion(
            (usuario(1),),
            (usuario(2),),
        )


def test_importador_rechaza_roles_hashes_y_emails_invalidos():
    importer = importlib.import_module("gateway.importar_usuarios")

    with pytest.raises(importer.ImportacionError, match="Rol inválido"):
        importer.planificar_importacion(
            (usuario(rol="superuser"),),
            (),
        )
    with pytest.raises(importer.ImportacionError, match="Hash de contraseña"):
        importer.planificar_importacion(
            (usuario(contrasena_hash=123),),
            (),
        )
    with pytest.raises(importer.ImportacionError, match="Email duplicado"):
        importer.planificar_importacion(
            (usuario(1), usuario(2)),
            (),
        )


def test_importador_exige_urls_y_bases_postgresql_explicitas(monkeypatch):
    importer = importlib.import_module("gateway.importar_usuarios")
    monkeypatch.setenv(
        importer.SOURCE_DATABASE_ENV,
        "postgresql://test:test@localhost/ticketera_db",
    )
    monkeypatch.setenv(
        importer.TARGET_DATABASE_ENV,
        "postgresql://test:test@localhost/ticketera_gateway",
    )

    origen = importer._obtener_url(
        importer.SOURCE_DATABASE_ENV,
        importer.SOURCE_DATABASE_NAME,
    )
    destino = importer._obtener_url(
        importer.TARGET_DATABASE_ENV,
        importer.TARGET_DATABASE_NAME,
    )

    assert origen.database == "ticketera_db"
    assert destino.database == "ticketera_gateway"
    assert origen.drivername == "postgresql+psycopg"
    assert destino.drivername == "postgresql+psycopg"


def test_dry_run_no_escribe_ni_ajusta_secuencia(monkeypatch):
    importer = importlib.import_module("gateway.importar_usuarios")
    origen = (usuario(),)

    class ConexionDestino:
        def __init__(self):
            self.sentencias = []

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            _ = exc_type, exc_value, traceback
            return False

        def begin(self):
            return Transaccion()

        def exec_driver_sql(self, sentencia):
            self.sentencias.append(sentencia)

        def execute(self, *args, **kwargs):
            _ = args, kwargs
            raise AssertionError("dry-run no debe ejecutar escrituras")

    class EngineDestino:
        def __init__(self):
            self.connection = ConexionDestino()

        def connect(self):
            return self.connection

    engine_destino = EngineDestino()

    def leer_origen(engine):
        assert engine is not None
        return origen

    def leer_destino(connection, nombre_origen):
        assert connection is not None
        assert nombre_origen == "el destino"
        return ()

    monkeypatch.setattr(importer, "_leer_usuarios_origen", leer_origen)
    monkeypatch.setattr(importer, "_leer_usuarios", leer_destino)

    def no_ajustar_secuencia(*args, **kwargs):
        _ = args, kwargs
        pytest.fail("dry-run no debe ajustar la secuencia")

    monkeypatch.setattr(importer, "_ajustar_secuencia", no_ajustar_secuencia)

    resultado = importer.importar_usuarios(
        engine_origen=object(),
        engine_destino=engine_destino,
        dry_run=True,
    )

    assert engine_destino.connection.sentencias == [
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
    ]
    assert resultado.proximo_id is None
    assert resultado.cantidad_final == 1
