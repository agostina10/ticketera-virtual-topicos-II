import importlib
from contextlib import AbstractContextManager

import pytest
from sqlalchemy.dialects import postgresql


def usuario(
    usuario_id=1,
    nombre="Usuario",
    email="usuario@example.com",
    rol="cliente",
    contrasena_hash="$2b$hash",
):
    return {
        "id": usuario_id,
        "nombre": nombre,
        "email": email,
        "rol": rol,
        "contrasena_hash": contrasena_hash,
    }


def test_planifica_usuarios_faltantes_y_preserva_hashes():
    importer = importlib.import_module("gateway.importar_usuarios")
    origen = (
        usuario(),
        usuario(
            2,
            "Organizador",
            "organizador@example.com",
            "event_owner",
            "$2b$hash-existente",
        ),
    )

    plan = importer.planificar_importacion(origen, (origen[0],))

    assert plan.cantidad_origen == 2
    assert plan.cantidad_destino == 1
    assert plan.identicos == 1
    assert plan.usuarios_a_insertar == (origen[1],)
    assert plan.usuarios_a_insertar[0]["contrasena_hash"] == (
        "$2b$hash-existente"
    )


def test_reintento_con_usuarios_identicos_no_inserta_duplicados():
    importer = importlib.import_module("gateway.importar_usuarios")
    usuarios = (usuario(),)

    plan = importer.planificar_importacion(usuarios, usuarios)

    assert plan.identicos == 1
    assert not plan.usuarios_a_insertar


@pytest.mark.parametrize(
    ("origen", "destino", "mensaje"),
    [
        (
            (usuario(),),
            (usuario(nombre="Nombre distinto"),),
            "IDs con datos distintos",
        ),
        (
            (usuario(1),),
            (usuario(2),),
            "emails asociados a IDs distintos",
        ),
        (
            (usuario(1),),
            (usuario(1), usuario(2, email="extra@example.com")),
            "IDs presentes solo en destino",
        ),
    ],
)
def test_rechaza_conflictos_de_id_o_email(origen, destino, mensaje):
    importer = importlib.import_module("gateway.importar_usuarios")

    with pytest.raises(importer.ImportacionError, match=mensaje):
        importer.planificar_importacion(origen, destino)


@pytest.mark.parametrize(
    ("usuarios", "mensaje"),
    [
        ((usuario(0),), "ID de usuario inválido"),
        ((usuario(rol="desconocido"),), "Rol inválido"),
        ((usuario(contrasena_hash=17),), "Hash de contraseña inválido"),
        (
            (usuario(1), usuario(2)),
            "Email duplicado",
        ),
    ],
)
def test_rechaza_datos_de_usuario_invalidos(usuarios, mensaje):
    importer = importlib.import_module("gateway.importar_usuarios")

    with pytest.raises(importer.ImportacionError, match=mensaje):
        importer.planificar_importacion(usuarios, ())


def test_exige_urls_postgresql_y_bases_explicitas(monkeypatch):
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


class Resultado:
    def __init__(self, scalar=None, fila=None):
        self.scalar = scalar
        self.fila = fila

    def scalar_one_or_none(self):
        return self.scalar

    def scalar_one(self):
        return self.scalar

    def one_or_none(self):
        return self.fila

    def one(self):
        return self.fila


class ConexionSecuencia:
    dialect = postgresql.dialect()

    def __init__(self):
        self.setval = None

    def execute(self, sentencia, parametros=None):
        sql = str(sentencia)
        if "pg_get_serial_sequence" in sql:
            return Resultado(scalar="public.usuarios_id_seq")
        if "CAST(:nombre_secuencia AS regclass)" in sql:
            if "setval" in sql:
                self.setval = parametros
                return Resultado(scalar=21)
            return Resultado(fila=("public", "usuarios_id_seq"))
        if "SELECT MAX(id) FROM usuarios" in sql:
            return Resultado(scalar=21)
        raise AssertionError(f"Consulta inesperada: {sql}")

    def exec_driver_sql(self, sentencia):
        assert sentencia == (
            'SELECT last_value, is_called FROM "public"."usuarios_id_seq"'
        )
        return Resultado(fila=(10, True))


def test_ajusta_secuencia_despues_del_maximo_importado():
    importer = importlib.import_module("gateway.importar_usuarios")
    connection = ConexionSecuencia()

    proximo_id = importer._ajustar_secuencia(connection)

    assert proximo_id == 22
    assert connection.setval == {
        "nombre_secuencia": "public.usuarios_id_seq",
        "valor_secuencia": 21,
        "secuencia_llamada": True,
    }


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
        sql = str(sentencia).strip()
        self.sentencias.append(sql)
        if sql == "SELECT COUNT(*) FROM usuarios":
            return Resultado(scalar=len(self.usuarios))

        class ResultadoFilas:
            def mappings(self):
                return self

            def all(self):
                return list(self.usuarios)

        resultado = ResultadoFilas()
        resultado.usuarios = self.usuarios
        return resultado


class EngineOrigen:
    def __init__(self, usuarios):
        self.connection = ConexionOrigen(usuarios)

    def connect(self):
        return self.connection


def test_lectura_de_origen_usa_transaccion_read_only():
    importer = importlib.import_module("gateway.importar_usuarios")
    engine = EngineOrigen((usuario(),))

    usuarios = importer._leer_usuarios_origen(engine)

    assert usuarios == (usuario(),)
    assert engine.connection.sentencias[0] == (
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
    )
    assert all(
        sentencia.startswith("SELECT ")
        or sentencia.startswith("SET TRANSACTION ")
        for sentencia in engine.connection.sentencias
    )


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

    def leer_destino(connection, origen_nombre):
        assert connection is not None
        assert origen_nombre == "el destino"
        return ()

    def no_ajustar_secuencia(*args, **kwargs):
        _ = args, kwargs
        pytest.fail("dry-run no debe ajustar la secuencia")

    monkeypatch.setattr(importer, "_leer_usuarios_origen", leer_origen)
    monkeypatch.setattr(importer, "_leer_usuarios", leer_destino)
    monkeypatch.setattr(importer, "_ajustar_secuencia", no_ajustar_secuencia)

    resultado = importer.importar_usuarios(
        engine_origen=object(),
        engine_destino=engine_destino,
        dry_run=True,
    )

    assert engine_destino.connection.sentencias == [
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
    ]
    assert resultado.cantidad_final == 1
    assert resultado.proximo_id is None
