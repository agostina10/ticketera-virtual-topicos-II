import os
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


DB_PRUEBAS = Path(__file__).resolve().parent / "ticketera_eventos_pruebas.db"
os.environ["TICKETERA_DB_PATH"] = str(DB_PRUEBAS)
os.environ["JWT_SECRET_KEY"] = "clave-secreta-de-prueba-con-longitud-suficiente"

from app.database import (
    crear_tabla_usuarios,
    crear_tabla_eventos,
    crear_tablas_compra,
)
from main import app


@pytest.fixture
def cliente():
    os.environ["TICKETERA_DB_PATH"] = str(DB_PRUEBAS)
    if DB_PRUEBAS.exists():
        DB_PRUEBAS.unlink()
    crear_tabla_usuarios()
    crear_tabla_eventos()
    crear_tablas_compra()

    with TestClient(app) as test_client:
        yield test_client

    if DB_PRUEBAS.exists():
        DB_PRUEBAS.unlink()


def crear_event_owner(test_client):
    test_client.post("/usuarios", json={
        "nombre": "Organizador",
        "email": "organizador@prueba.com",
        "contrasena": "clave1234"
    })

    conexion = sqlite3.connect(DB_PRUEBAS)
    conexion.execute(
        "UPDATE usuarios SET rol = 'event_owner' WHERE email = ?",
        ("organizador@prueba.com",)
    )
    conexion.commit()
    conexion.close()

    respuesta = test_client.post("/login", json={
        "email": "organizador@prueba.com",
        "contrasena": "clave1234"
    })
    assert respuesta.status_code == 200
    return respuesta.json()["access_token"]


def crear_evento(test_client, token, inventario=None):
    cuerpo = {
        "nombre": "Evento de prueba",
        "descripcion": "Descripcion",
        "fecha": "2026-12-31T20:00:00",
        "lugar": "Teatro"
    }
    if inventario:
        cuerpo.update(inventario)
    respuesta = test_client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {token}"},
        json=cuerpo
    )
    assert respuesta.status_code == 201
    return respuesta.json()["id"]


def test_no_publica_evento_sin_inventario_y_conserva_borrador(cliente):
    token = crear_event_owner(cliente)
    evento_id = crear_evento(cliente, token)

    respuesta = cliente.patch(
        f"/eventos/{evento_id}/publicar",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert respuesta.status_code == 409
    assert "inventario disponible" in respuesta.json()["detail"]

    conexion = sqlite3.connect(DB_PRUEBAS)
    estado = conexion.execute(
        "SELECT estado FROM eventos WHERE id = ?",
        (evento_id,)
    ).fetchone()[0]
    conexion.close()
    assert estado == "borrador"


@pytest.mark.parametrize("inventario", [
    {"asientos": ["A1"]},
    {"zonas": [{"nombre": "General", "capacidad": 2}]}
])
def test_publica_evento_con_inventario_disponible(cliente, inventario):
    token = crear_event_owner(cliente)
    evento_id = crear_evento(cliente, token, inventario)

    respuesta = cliente.patch(
        f"/eventos/{evento_id}/publicar",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "publicado"

    repetida = cliente.patch(
        f"/eventos/{evento_id}/publicar",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert repetida.status_code == 404
