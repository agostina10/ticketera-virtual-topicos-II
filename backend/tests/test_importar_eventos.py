import pytest

from catalogo.importar_eventos import (
    ImportacionError,
    _leer_eventos,
    planificar_importacion,
)


def evento(evento_id, nombre="Evento", estado="borrador"):
    return {
        "id": evento_id,
        "nombre": nombre,
        "descripcion": None,
        "fecha": "2026-12-31T20:00:00",
        "lugar": "Teatro",
        "organizador_id": 17,
        "estado": estado,
    }


class ResultadoConteoVacio:
    def scalar_one(self):
        return 0


class ResultadoFilasVacio:
    def mappings(self):
        return self

    def all(self):
        return []


class ConexionDestinoVacio:
    def __init__(self):
        self.sentencias = []
        self.resultados = iter((
            ResultadoConteoVacio(),
            ResultadoFilasVacio(),
        ))

    def execute(self, sentencia):
        self.sentencias.append(str(sentencia))
        return next(self.resultados)


def test_leer_eventos_con_destino_vacio():
    conexion = ConexionDestinoVacio()
    cantidad, eventos = _leer_eventos(conexion, "el destino")

    assert cantidad == 0
    assert eventos == []
    assert len(conexion.sentencias) == 2


def test_planifica_solo_eventos_que_faltan():
    existentes = evento(1, estado="publicado")
    pendiente = evento(2)

    plan = planificar_importacion(
        [existentes, pendiente],
        [existentes.copy()]
    )

    assert plan.cantidad_origen == 2
    assert plan.cantidad_destino == 1
    assert plan.identicos == 1
    assert plan.eventos_a_insertar == (pendiente,)


def test_rechaza_mismo_id_con_datos_distintos():
    with pytest.raises(ImportacionError, match="datos distintos"):
        planificar_importacion(
            [evento(1, nombre="Fuente")],
            [evento(1, nombre="Destino")]
        )


def test_rechaza_ids_que_solo_existen_en_destino():
    with pytest.raises(ImportacionError, match="solo en destino"):
        planificar_importacion(
            [evento(1)],
            [evento(1), evento(2)]
        )


def test_rechaza_ids_duplicados_en_origen():
    with pytest.raises(ImportacionError, match="duplicado en el origen"):
        planificar_importacion(
            [evento(1), evento(1)],
            []
        )
