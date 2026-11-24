import pytest
from sqlalchemy.dialects import postgresql

from ventas import importar_ventas as importer


def datos(
    asientos=(),
    zonas=(),
    compras=(),
    evento_ids=(5,),
    usuario_ids=(17,),
):
    return importer.DatosVentas(
        asientos=tuple(dict(fila) for fila in asientos),
        zonas=tuple(dict(fila) for fila in zonas),
        compras=tuple(dict(fila) for fila in compras),
        evento_ids=frozenset(evento_ids),
        usuario_ids=frozenset(usuario_ids),
    )


def asiento(asiento_id=11, estado="disponible", nombre="A1"):
    return {
        "id": asiento_id,
        "evento_id": 5,
        "nombre": nombre,
        "estado": estado,
    }


def zona(zona_id=21, total=2, disponible=2):
    return {
        "id": zona_id,
        "evento_id": 5,
        "nombre": "General",
        "disponibilidad_total": total,
        "disponible": disponible,
    }


def compra(
    compra_id=31,
    tipo="numerada",
    asiento_id=11,
    zona_id=None,
    operation_id="op-seat",
):
    return {
        "id": compra_id,
        "evento_id": 5,
        "cliente_id": 17,
        "tipo": tipo,
        "asiento_id": asiento_id,
        "zona_id": zona_id,
        "operation_id": operation_id,
    }


def test_planifica_inventario_y_compras_faltantes_con_ids_originales():
    asiento_vendido = asiento(11, estado="vendido")
    zona_general = zona(total=2, disponible=1)
    compra_asiento = compra()
    compra_zona = compra(
        compra_id=32,
        tipo="no_numerada",
        asiento_id=None,
        zona_id=21,
        operation_id="op-zona",
    )
    origen = datos(
        [asiento_vendido],
        [zona_general],
        [compra_asiento, compra_zona],
    )
    destino = datos()

    plan = importer.planificar_importacion(origen, destino)

    assert plan.asientos_a_insertar == (asiento_vendido,)
    assert plan.zonas_a_insertar == (zona_general,)
    assert plan.compras_a_insertar == (compra_asiento, compra_zona)
    assert plan.cantidad_asientos_origen == 1
    assert plan.cantidad_zonas_origen == 1
    assert plan.cantidad_compras_origen == 2


def test_reimportacion_de_filas_identicas_no_duplica():
    origen = datos(
        [asiento()],
        [zona()],
        [],
    )

    plan = importer.planificar_importacion(origen, origen)

    assert plan.asientos_identicos == 1
    assert plan.zonas_identicas == 1
    assert plan.compras_identicas == 0
    assert not plan.asientos_a_insertar
    assert not plan.zonas_a_insertar
    assert not plan.compras_a_insertar


@pytest.mark.parametrize(
    ("origen", "destino", "conflicto"),
    [
        (
            datos([asiento(nombre="A1")]),
            datos([asiento(nombre="A2")]),
            "Conflictos en asientos",
        ),
        (
            datos([], [zona(total=2, disponible=2)]),
            datos([], [zona(total=3, disponible=3)]),
            "Conflictos en zonas",
        ),
        (
            datos(
                [asiento(estado="vendido")],
                [],
                [compra(operation_id="op-original")],
            ),
            datos(
                [asiento(estado="vendido")],
                [],
                [compra(operation_id="op-alterado")],
            ),
            "Conflictos en compras",
        ),
    ],
)
def test_rechaza_filas_con_mismo_id_y_datos_distintos(
    origen,
    destino,
    conflicto,
):
    with pytest.raises(importer.ImportacionError, match=conflicto):
        importer.planificar_importacion(origen, destino)


def test_rechaza_ids_presentes_solo_en_destino():
    with pytest.raises(importer.ImportacionError, match="solo en destino"):
        importer.planificar_importacion(
            datos(),
            datos([asiento(asiento_id=99)]),
        )


def test_rechaza_operation_id_repetido_en_origen():
    compras = [
        compra(compra_id=31, asiento_id=11, operation_id="op-duplicado"),
        compra(compra_id=32, asiento_id=12, operation_id="op-duplicado"),
    ]
    asientos = [
        asiento(asiento_id=11, estado="vendido", nombre="A1"),
        asiento(asiento_id=12, estado="vendido", nombre="A2"),
    ]

    with pytest.raises(importer.ImportacionError, match="operation_id duplicado"):
        importer.planificar_importacion(
            datos(asientos, [], compras),
            datos(),
        )


def test_rechaza_compra_con_asiento_de_otro_evento():
    asientos = [
        {
            "id": 11,
            "evento_id": 6,
            "nombre": "A1",
            "estado": "vendido",
        }
    ]
    origen = datos(
        asientos,
        [],
        [compra()],
        evento_ids=(5, 6),
    )

    with pytest.raises(importer.ImportacionError, match="asiento inválida"):
        importer.planificar_importacion(origen, datos(evento_ids=(5, 6)))


def test_rechaza_compra_con_cliente_inexistente():
    asiento_vendido = asiento(estado="vendido")
    compra_cliente_inexistente = compra()
    compra_cliente_inexistente["cliente_id"] = 99
    origen = datos(
        [asiento_vendido],
        [],
        [compra_cliente_inexistente],
        usuario_ids=(17,),
    )

    with pytest.raises(importer.ImportacionError, match="cliente inexistente"):
        importer.planificar_importacion(origen, datos())


def test_rechaza_disponibilidad_de_zona_inconsistente_con_ventas():
    origen = datos(
        [],
        [zona(total=3, disponible=3)],
        [
            compra(
                tipo="no_numerada",
                asiento_id=None,
                zona_id=21,
            )
        ],
    )

    with pytest.raises(
        importer.ImportacionError,
        match="no coincide con sus compras",
    ):
        importer.planificar_importacion(origen, datos())


def test_exige_urls_postgresql_y_bases_explicitas(monkeypatch):
    monkeypatch.setenv(
        importer.SOURCE_DATABASE_ENV,
        "postgresql://test:test@localhost/ticketera_db",
    )
    monkeypatch.setenv(
        importer.TARGET_DATABASE_ENV,
        "postgresql://test:test@localhost/ticketera_ventas",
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
    assert destino.database == "ticketera_ventas"
    assert origen.drivername == "postgresql+psycopg"
    assert destino.drivername == "postgresql+psycopg"


def test_ajusta_secuencia_por_encima_del_maximo_importado():
    class Resultado:
        def __init__(self, scalar=None, fila=None):
            self.scalar = scalar
            self.fila = fila

        def scalar_one_or_none(self):
            return self.scalar

        def one_or_none(self):
            return self.fila

        def scalar_one(self):
            return self.scalar

        def one(self):
            return self.fila

    class Conexion:
        dialect = postgresql.dialect()

        def __init__(self):
            self.setval = None

        def execute(self, sentencia, parametros=None):
            sql = str(sentencia)
            if "pg_get_serial_sequence" in sql:
                return Resultado(scalar="public.asientos_id_seq")
            if "CAST(:nombre_secuencia AS regclass)" in sql:
                if "setval" in sql:
                    self.setval = parametros
                    return Resultado(scalar=12)
                return Resultado(fila=("public", "asientos_id_seq"))
            if "SELECT MAX(id) FROM asientos" in sql:
                return Resultado(scalar=12)
            raise AssertionError(f"Consulta inesperada: {sql}")

        def exec_driver_sql(self, sentencia):
            assert sentencia == (
                'SELECT last_value, is_called FROM "public"."asientos_id_seq"'
            )
            return Resultado(fila=(8, True))

    connection = Conexion()

    proximo_id = importer._ajustar_secuencia(connection, "asientos")

    assert proximo_id == 13
    assert connection.setval == {
        "nombre_secuencia": "public.asientos_id_seq",
        "valor_secuencia": 12,
        "secuencia_llamada": True,
    }


def test_lectura_de_origen_inicia_transaccion_read_only():
    class Resultado:
        def __init__(self, scalar=None, filas=()):
            self.scalar = scalar
            self.filas = filas

        def scalars(self):
            return self

        def mappings(self):
            return self

        def all(self):
            return list(self.filas)

        def scalar_one(self):
            return self.scalar

    class Transaccion:
        def __enter__(self):
            return self

        def __exit__(self, _exc_type, _exc_value, _traceback):
            _ = _exc_type, _exc_value, _traceback
            return False

    class ConexionOrigen:
        def __init__(self):
            self.sentencias = []

        def __enter__(self):
            return self

        def __exit__(self, _exc_type, _exc_value, _traceback):
            _ = _exc_type, _exc_value, _traceback
            return False

        def begin(self):
            return Transaccion()

        def exec_driver_sql(self, sentencia):
            self.sentencias.append(sentencia)

        def execute(self, sentencia):
            sql = str(sentencia)
            self.sentencias.append(sql)
            if sql == "SELECT id FROM eventos ORDER BY id":
                return Resultado(filas=(5,))
            if sql == "SELECT id FROM usuarios ORDER BY id":
                return Resultado(filas=(17,))
            if sql.startswith("SELECT COUNT(*) FROM "):
                return Resultado(scalar=0)
            return Resultado(filas=())

    class EngineOrigen:
        def __init__(self):
            self.connection = ConexionOrigen()

        def connect(self):
            return self.connection

    engine = EngineOrigen()

    resultado = importer._leer_datos_origen(engine)

    assert resultado.evento_ids == frozenset({5})
    assert resultado.usuario_ids == frozenset({17})
    assert engine.connection.sentencias[0] == (
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
    )
    assert all(
        sentencia.startswith("SELECT ")
        or sentencia.startswith("SET TRANSACTION ")
        for sentencia in engine.connection.sentencias
    )


def test_dry_run_usa_transaccion_read_only_y_no_ajusta_secuencias(
    monkeypatch,
):
    origen = datos([asiento()], [zona()], [])
    destino = datos()

    class Transaccion:
        def __enter__(self):
            return self

        def __exit__(self, _exc_type, _exc_value, _traceback):
            _ = _exc_type, _exc_value, _traceback
            return False

    class ConexionDestino:
        def __init__(self):
            self.sentencias = []

        def __enter__(self):
            return self

        def __exit__(self, _exc_type, _exc_value, _traceback):
            _ = _exc_type, _exc_value, _traceback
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

    def leer_destino(connection, nombre_origen, evento_ids, usuario_ids):
        assert connection is not None
        assert nombre_origen == "el destino"
        assert evento_ids == origen.evento_ids
        assert usuario_ids == origen.usuario_ids
        return destino

    def ajustar_secuencia(*args, **kwargs):
        _ = args, kwargs
        pytest.fail("dry-run no debe ajustar secuencias")

    monkeypatch.setattr(importer, "_leer_datos_origen", leer_origen)
    monkeypatch.setattr(importer, "_leer_datos_ventas", leer_destino)
    monkeypatch.setattr(importer, "_ajustar_secuencia", ajustar_secuencia)

    resultado = importer.importar_ventas(
        engine_origen=object(),
        engine_destino=engine_destino,
        dry_run=True,
    )

    assert engine_destino.connection.sentencias == [
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
    ]
    assert resultado.proximos_ids is None
    assert resultado.cantidades_finales == (1, 1, 0)
