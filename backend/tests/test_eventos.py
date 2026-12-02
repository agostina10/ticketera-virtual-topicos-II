import os
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

os.environ['JWT_SECRET_KEY'] = 'clave-secreta-de-prueba-con-longitud-suficiente'

from monolith_database import configurar_base_monolito_aislada

configurar_base_monolito_aislada()

from app import database
from main import app


@pytest.fixture
def cliente():
    with TestClient(app) as test_client:
        yield test_client


def crear_event_owner(test_client):
    email = f'organizador-{uuid4().hex}@prueba.com'
    registro = test_client.post('/usuarios', json={
        'nombre': 'Organizador',
        'email': email,
        'contrasena': 'clave1234',
        'confirmar_contrasena': 'clave1234',
    })
    assert registro.status_code == 201, registro.text

    with database.engine.begin() as conexion:
        conexion.execute(
            text('UPDATE usuarios SET rol = :rol WHERE email = :email'),
            {'rol': 'event_owner', 'email': email},
        )

    respuesta = test_client.post('/login', json={
        'email': email,
        'contrasena': 'clave1234',
    })
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()['access_token']


def crear_evento(test_client, token, inventario=None):
    cuerpo = {
        'nombre': 'Evento de prueba',
        'descripcion': 'Descripcion',
        'fecha': '2026-12-31T20:00:00',
        'lugar': 'Teatro',
    }
    if inventario:
        cuerpo.update(inventario)
    respuesta = test_client.post(
        '/eventos',
        headers={'Authorization': f'Bearer {token}'},
        json=cuerpo,
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()['id']


def test_no_publica_evento_sin_inventario_y_conserva_borrador(cliente):
    token = crear_event_owner(cliente)
    evento_id = crear_evento(cliente, token)

    respuesta = cliente.patch(
        f'/eventos/{evento_id}/publicar',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert respuesta.status_code == 409
    assert 'inventario disponible' in respuesta.json()['detail']

    with database.engine.connect() as conexion:
        estado = conexion.execute(
            text('SELECT estado FROM eventos WHERE id = :id'),
            {'id': evento_id},
        ).scalar_one()
    assert estado == 'borrador'


@pytest.mark.parametrize('inventario', [
    {'asientos': ['A1']},
    {'zonas': [{'nombre': 'General', 'capacidad': 2}]},
])
def test_publica_evento_con_inventario_disponible(cliente, inventario):
    token = crear_event_owner(cliente)
    evento_id = crear_evento(cliente, token, inventario)

    respuesta = cliente.patch(
        f'/eventos/{evento_id}/publicar',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert respuesta.status_code == 200
    assert respuesta.json()['estado'] == 'publicado'

    repetida = cliente.patch(
        f'/eventos/{evento_id}/publicar',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert repetida.status_code == 404
