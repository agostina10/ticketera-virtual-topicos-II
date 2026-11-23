import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest
from fastapi.testclient import TestClient


DB_PRUEBAS = Path(__file__).resolve().parent / "ticketera_pruebas.db"
os.environ["TICKETERA_DB_PATH"] = str(DB_PRUEBAS)
os.environ["JWT_SECRET_KEY"] = "clave-secreta-de-prueba-con-longitud-suficiente"

from app.database import (
    crear_tabla_usuarios,
    crear_tabla_eventos,
    crear_tablas_compra,
)
from main import app


@pytest.fixture(autouse=True)
def limpiar_base():
    os.environ["TICKETERA_DB_PATH"] = str(DB_PRUEBAS)
    os.environ["JWT_SECRET_KEY"] = "clave-secreta-de-prueba-con-longitud-suficiente"
    if DB_PRUEBAS.exists():
        DB_PRUEBAS.unlink()

    crear_tabla_usuarios()
    crear_tabla_eventos()
    crear_tablas_compra()

    yield

    if DB_PRUEBAS.exists():
        DB_PRUEBAS.unlink()


@pytest.fixture
def cliente():
    with TestClient(app) as test_client:
        yield test_client


def registrar_usuario(test_client, nombre, email, contrasena="clave1234"):
    respuesta = test_client.post("/usuarios", json={
        "nombre": nombre,
        "email": email,
        "contrasena": contrasena
    })
    assert respuesta.status_code in (200, 201)


def iniciar_sesion(test_client, email, contrasena="clave1234"):
    respuesta = test_client.post("/login", json={
        "email": email,
        "contrasena": contrasena
    })
    assert respuesta.status_code == 200
    return respuesta.json()["access_token"]


def crear_evento_publicado(test_client, owner_token, asientos=None, zonas=None):
    cuerpo = {
        "nombre": "Evento de prueba",
        "descripcion": "Descripcion",
        "fecha": "2026-12-31T20:00:00",
        "lugar": "Teatro",
    }
    if asientos is not None:
        cuerpo["asientos"] = asientos
    if zonas is not None:
        cuerpo["zonas"] = [
            {"nombre": zona["nombre"], "capacidad": zona["capacidad"]}
            for zona in zonas
        ]

    respuesta = test_client.post(
        "/eventos",
        headers={"Authorization": f"Bearer {owner_token}"},
        json=cuerpo
    )
    assert respuesta.status_code == 201
    evento_id = respuesta.json()["id"]

    respuesta = test_client.patch(
        f"/eventos/{evento_id}/publicar",
        headers={"Authorization": f"Bearer {owner_token}"}
    )
    assert respuesta.status_code == 200
    return evento_id


def crear_roles_por_administracion(test_client):
    test_client.post("/usuarios", json={
        "nombre": "Administrador",
        "email": "admin@prueba.com",
        "contrasena": "clave1234"
    })

    admin_token = iniciar_sesion(test_client, "admin@prueba.com")

    # Demote/replace is not supported; this public user is not administrator.
    # Use direct database insertion to seed privileged roles for this test module.
    import sqlite3
    conexion = sqlite3.connect(DB_PRUEBAS)
    conexion.execute(
        "UPDATE usuarios SET rol = 'administrador' WHERE email = ?",
        ("admin@prueba.com",)
    )
    conexion.commit()
    conexion.close()

    admin_token = iniciar_sesion(test_client, "admin@prueba.com")
    respuesta = test_client.post(
        "/administrador/usuarios",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "nombre": "Organizador",
            "email": "owner@prueba.com",
            "contrasena": "clave1234",
            "rol": "event_owner"
        }
    )
    assert respuesta.status_code == 201
    return admin_token


def crear_owner_y_clientes(test_client):
    test_client.post("/usuarios", json={
        "nombre": "Cliente Uno",
        "email": "cliente1@prueba.com",
        "contrasena": "clave1234"
    })
    test_client.post("/usuarios", json={
        "nombre": "Cliente Dos",
        "email": "cliente2@prueba.com",
        "contrasena": "clave1234"
    })
    crear_roles_por_administracion(test_client)


def obtener_id_usuario(email):
    conexion = sqlite3.connect(DB_PRUEBAS)
    fila = conexion.execute(
        "SELECT id FROM usuarios WHERE email = ?",
        (email,)
    ).fetchone()
    conexion.close()
    return fila[0]


def test_compra_numerada_y_idempotente(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, "owner@prueba.com")
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1", "A2"]
    )
    cliente_token = iniciar_sesion(cliente, "cliente1@prueba.com")
    headers = {"Authorization": f"Bearer {cliente_token}"}

    respuesta = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": "operacion-numerada",
            "evento_id": evento_id,
            "asiento_id": obtener_asiento_id(evento_id, "A1")
        }
    )
    assert respuesta.status_code == 201

    repetida = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": "operacion-numerada",
            "evento_id": evento_id,
            "asiento_id": obtener_asiento_id(evento_id, "A1")
        }
    )
    assert repetida.status_code == 200
    assert repetida.json()["compra"]["id"] == respuesta.json()["compra"]["id"]
    assert repetida.json()["compra"]["idempotente"] is True
    assert consultar_escalar(
        "SELECT COUNT(*) FROM compras WHERE cliente_id = ? AND operation_id = ?",
        (obtener_id_usuario("cliente1@prueba.com"), "operacion-numerada")
    ) == 1

    conflicto = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": "operacion-numerada",
            "evento_id": evento_id,
            "asiento_id": obtener_asiento_id(evento_id, "A2")
        }
    )
    assert conflicto.status_code == 409


def obtener_asiento_id(evento_id, nombre):
    conexion = sqlite3.connect(DB_PRUEBAS)
    fila = conexion.execute(
        "SELECT id FROM asientos WHERE evento_id = ? AND nombre = ?",
        (evento_id, nombre)
    ).fetchone()
    conexion.close()
    return fila[0]


def obtener_zona_id(evento_id, nombre):
    conexion = sqlite3.connect(DB_PRUEBAS)
    fila = conexion.execute(
        "SELECT id FROM zonas WHERE evento_id = ? AND nombre = ?",
        (evento_id, nombre)
    ).fetchone()
    conexion.close()
    return fila[0]


def consultar_escalar(consulta, parametros=()):
    conexion = sqlite3.connect(DB_PRUEBAS)
    try:
        return conexion.execute(consulta, parametros).fetchone()[0]
    finally:
        conexion.close()


def test_compra_no_numerada_y_zona_agotada(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, "owner@prueba.com")
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        zonas=[{"nombre": "General", "capacidad": 1}]
    )
    token = iniciar_sesion(cliente, "cliente1@prueba.com")
    zona_id = obtener_zona_id(evento_id, "General")
    headers = {"Authorization": f"Bearer {token}"}

    respuesta = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": "operacion-zona",
            "evento_id": evento_id,
            "zona_id": zona_id
        }
    )
    assert respuesta.status_code == 201
    repetida = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": "operacion-zona",
            "evento_id": evento_id,
            "zona_id": zona_id
        }
    )
    assert repetida.status_code == 200
    assert repetida.json()["compra"]["id"] == respuesta.json()["compra"]["id"]
    assert repetida.json()["compra"]["idempotente"] is True
    assert consultar_escalar(
        "SELECT disponible FROM zonas WHERE id = ?",
        (zona_id,)
    ) == 0
    assert consultar_escalar(
        "SELECT COUNT(*) FROM compras WHERE cliente_id = ? AND operation_id = ?",
        (obtener_id_usuario("cliente1@prueba.com"), "operacion-zona")
    ) == 1

    agotada = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": "operacion-zona-2",
            "evento_id": evento_id,
            "zona_id": zona_id
        }
    )
    assert agotada.status_code == 409


def test_cliente_no_cliente_y_evento_no_publicado(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, "owner@prueba.com")
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1"]
    )
    asiento_id = obtener_asiento_id(evento_id, "A1")

    owner_respuesta = cliente.post(
        "/compras",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "operation_id": "owner-compra",
            "evento_id": evento_id,
            "asiento_id": asiento_id
        }
    )
    assert owner_respuesta.status_code == 403

    cliente_token = iniciar_sesion(cliente, "cliente1@prueba.com")
    borrador = cliente.post(
        "/eventos",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "nombre": "Borrador",
            "descripcion": "Sin publicar",
            "fecha": "2026-12-31T20:00:00",
            "lugar": "Teatro",
            "asientos": ["B1"]
        }
    )
    assert borrador.status_code == 201
    asiento_borrador = obtener_asiento_id(borrador.json()["id"], "B1")

    respuesta = cliente.post(
        "/compras",
        headers={"Authorization": f"Bearer {cliente_token}"},
        json={
            "operation_id": "borrador-compra",
            "evento_id": borrador.json()["id"],
            "asiento_id": asiento_borrador
        }
    )
    assert respuesta.status_code == 409


def test_concurrencia_mismo_asiento(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, "owner@prueba.com")
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1"]
    )
    asiento_id = obtener_asiento_id(evento_id, "A1")
    cliente1_token = iniciar_sesion(cliente, "cliente1@prueba.com")
    cliente2_token = iniciar_sesion(cliente, "cliente2@prueba.com")
    inicio = Barrier(2)

    def comprar(args):
        token, operation_id = args
        with TestClient(app) as http_client:
            inicio.wait(timeout=10)
            return http_client.post(
                "/compras",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "operation_id": operation_id,
                    "evento_id": evento_id,
                    "asiento_id": asiento_id
                }
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = list(executor.map(comprar, [
            (cliente1_token, "concurrente-1"),
            (cliente2_token, "concurrente-2")
        ]))

    assert sorted(respuesta.status_code for respuesta in resultados) == [201, 409]
    assert consultar_escalar(
        "SELECT COUNT(*) FROM compras WHERE asiento_id = ?",
        (asiento_id,)
    ) == 1


def test_operation_id_igual_por_clientes_distintos(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, "owner@prueba.com")
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1", "A2"]
    )
    asiento1 = obtener_asiento_id(evento_id, "A1")
    asiento2 = obtener_asiento_id(evento_id, "A2")
    cliente1_token = iniciar_sesion(cliente, "cliente1@prueba.com")
    cliente2_token = iniciar_sesion(cliente, "cliente2@prueba.com")

    respuesta1 = cliente.post(
        "/compras",
        headers={"Authorization": f"Bearer {cliente1_token}"},
        json={
            "operation_id": "mismo-operation",
            "evento_id": evento_id,
            "asiento_id": asiento1
        }
    )
    respuesta2 = cliente.post(
        "/compras",
        headers={"Authorization": f"Bearer {cliente2_token}"},
        json={
            "operation_id": "mismo-operation",
            "evento_id": evento_id,
            "asiento_id": asiento2
        }
    )

    assert respuesta1.status_code == 201
    assert respuesta2.status_code == 201


def test_solicitud_debe_tener_un_selector(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, "owner@prueba.com")
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1"],
        zonas=[{"nombre": "General", "capacidad": 1}]
    )
    cliente_token = iniciar_sesion(cliente, "cliente1@prueba.com")
    headers = {"Authorization": f"Bearer {cliente_token}"}

    sin_selector = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": "sin-selector",
            "evento_id": evento_id
        }
    )
    assert sin_selector.status_code == 422

    con_ambos = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": "ambos-selectores",
            "evento_id": evento_id,
            "asiento_id": obtener_asiento_id(evento_id, "A1"),
            "zona_id": obtener_zona_id(evento_id, "General")
        }
    )
    assert con_ambos.status_code == 422


def test_concurrencia_zona_agotada(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, "owner@prueba.com")
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        zonas=[{"nombre": "General", "capacidad": 1}]
    )
    zona_id = obtener_zona_id(evento_id, "General")
    cliente1_token = iniciar_sesion(cliente, "cliente1@prueba.com")
    cliente2_token = iniciar_sesion(cliente, "cliente2@prueba.com")
    inicio = Barrier(2)

    def comprar(args):
        token, operation_id = args
        with TestClient(app) as http_client:
            inicio.wait(timeout=10)
            return http_client.post(
                "/compras",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "operation_id": operation_id,
                    "evento_id": evento_id,
                    "zona_id": zona_id
                }
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = list(executor.map(comprar, [
            (cliente1_token, "zona-concurrente-1"),
            (cliente2_token, "zona-concurrente-2")
        ]))

    assert sorted(respuesta.status_code for respuesta in resultados) == [201, 409]
    assert consultar_escalar(
        "SELECT COUNT(*) FROM compras WHERE zona_id = ?",
        (zona_id,)
    ) == 1
    assert consultar_escalar(
        "SELECT disponible FROM zonas WHERE id = ?",
        (zona_id,)
    ) == 0
