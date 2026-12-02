import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

os.environ["JWT_SECRET_KEY"] = "clave-secreta-de-prueba-con-longitud-suficiente"

from monolith_database import configurar_base_monolito_aislada

configurar_base_monolito_aislada()

from main import app


@pytest.fixture
def cliente():
    # Un correo distinto por prueba evita colisiones con usuarios existentes.
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def correo_cliente():
    return f"cliente-auth-{uuid4().hex}@prueba.com"


def registrar_cliente(test_client, correo):
    respuesta = test_client.post("/usuarios", json={
        "nombre": "Cliente",
        "email": correo,
        "contrasena": "clave1234",
        "confirmar_contrasena": "clave1234",
    })
    assert respuesta.status_code == 201


def test_rechaza_usuario_inexistente_y_contrasena_incorrecta(cliente, correo_cliente):
    respuesta = cliente.post("/login", json={
        "email": f"inexistente-{uuid4().hex}@prueba.com",
        "contrasena": "clave1234",
    })
    assert respuesta.status_code == 401

    registrar_cliente(cliente, correo_cliente)
    respuesta = cliente.post("/login", json={
        "email": correo_cliente,
        "contrasena": "incorrecta",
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


def test_rechaza_acceso_sin_token_con_token_invalido_y_por_rol(cliente, correo_cliente):
    registrar_cliente(cliente, correo_cliente)
    inicio = cliente.post("/login", json={
        "email": correo_cliente,
        "contrasena": "clave1234",
    })
    assert inicio.status_code == 200
    token = inicio.json()["access_token"]

    sin_token = cliente.get("/administrador")
    assert sin_token.status_code == 401

    token_invalido = cliente.get(
        "/administrador",
        headers={"Authorization": "Bearer token-invalido"},
    )
    assert token_invalido.status_code == 401

    rol_insuficiente = cliente.get(
        "/administrador",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert rol_insuficiente.status_code == 403