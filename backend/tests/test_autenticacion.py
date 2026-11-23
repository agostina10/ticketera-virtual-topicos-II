import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


DB_PRUEBAS = Path(__file__).resolve().parent / "ticketera_auth_pruebas.db"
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


def registrar_cliente(test_client):
    respuesta = test_client.post("/usuarios", json={
        "nombre": "Cliente",
        "email": "cliente@prueba.com",
        "contrasena": "clave1234"
    })
    assert respuesta.status_code == 201


def test_rechaza_usuario_inexistente_y_contrasena_incorrecta(cliente):
    respuesta = cliente.post("/login", json={
        "email": "inexistente@prueba.com",
        "contrasena": "clave1234"
    })
    assert respuesta.status_code == 401

    registrar_cliente(cliente)
    respuesta = cliente.post("/login", json={
        "email": "cliente@prueba.com",
        "contrasena": "incorrecta"
    })
    assert respuesta.status_code == 401


@pytest.mark.parametrize("cuerpo", [
    {"email": "no-es-email", "contrasena": "clave1234"},
    {"email": "cliente@prueba.com"},
    {"contrasena": "clave1234"},
])
def test_rechaza_credenciales_mal_formadas(cliente, cuerpo):
    respuesta = cliente.post("/login", json=cuerpo)
    assert respuesta.status_code == 422


def test_rechaza_acceso_sin_token_con_token_invalido_y_por_rol(cliente):
    registrar_cliente(cliente)
    inicio = cliente.post("/login", json={
        "email": "cliente@prueba.com",
        "contrasena": "clave1234"
    })
    token = inicio.json()["access_token"]

    sin_token = cliente.get("/administrador")
    assert sin_token.status_code == 401

    token_invalido = cliente.get(
        "/administrador",
        headers={"Authorization": "Bearer token-invalido"}
    )
    assert token_invalido.status_code == 401

    rol_insuficiente = cliente.get(
        "/administrador",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert rol_insuficiente.status_code == 403
