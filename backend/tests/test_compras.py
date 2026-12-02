import os
import re
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

os.environ["JWT_SECRET_KEY"] = "clave-secreta-de-prueba-con-longitud-suficiente"

from monolith_database import configurar_base_monolito_aislada

configurar_base_monolito_aislada()

from app.database import engine
from main import app

# Cada prueba usa identificadores propios, sin modificar los datos existentes.
_PREFIJO = ""


def email(nombre):
    usuario, dominio = nombre.split("@", 1)
    return f"{usuario}-{_PREFIJO}@{dominio}"


def operacion(nombre):
    return f"{_PREFIJO}-{nombre}"


@pytest.fixture(autouse=True)
def datos_aislados():
    global _PREFIJO
    _PREFIJO = uuid4().hex[:12]
    yield
    # Los datos de esta prueba tienen correos y operaciones únicos.
    # No borramos información de la base compartida automáticamente.


@pytest.fixture
def cliente():
    with TestClient(app) as test_client:
        yield test_client


def registrar_usuario(test_client, nombre, email, contrasena="clave1234"):
    respuesta = test_client.post("/usuarios", json={
        "nombre": nombre,
        "email": email,
        "contrasena": contrasena,
        "confirmar_contrasena": contrasena,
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
        "email": email("admin@prueba.com"),
        "contrasena": "clave1234",
        "confirmar_contrasena": "clave1234",
    })

    admin_token = iniciar_sesion(test_client, email("admin@prueba.com"))

    # Preparar rol administrador en PostgreSQL para esta prueba.
    with engine.begin() as conexion:
        conexion.execute(
            text("UPDATE usuarios SET rol = 'administrador' WHERE email = :email"),
            {"email": email("admin@prueba.com")},
        )

    admin_token = iniciar_sesion(test_client, email("admin@prueba.com"))
    respuesta = test_client.post(
        "/administrador/usuarios",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "nombre": "Organizador",
            "email": email("owner@prueba.com"),
            "contrasena": "clave1234",
            "rol": "event_owner"
        }
    )
    assert respuesta.status_code == 201
    return admin_token


def crear_owner_y_clientes(test_client):
    test_client.post("/usuarios", json={
        "nombre": "Cliente Uno",
        "email": email("cliente1@prueba.com"),
        "contrasena": "clave1234",
        "confirmar_contrasena": "clave1234",
    })
    test_client.post("/usuarios", json={
        "nombre": "Cliente Dos",
        "email": email("cliente2@prueba.com"),
        "contrasena": "clave1234",
        "confirmar_contrasena": "clave1234",
    })
    crear_roles_por_administracion(test_client)


def obtener_id_usuario(correo):
    return consultar_escalar("SELECT id FROM usuarios WHERE email = ?", (correo,))


def test_compra_numerada_y_idempotente(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, email("owner@prueba.com"))
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1", "A2"]
    )
    cliente_token = iniciar_sesion(cliente, email("cliente1@prueba.com"))
    headers = {"Authorization": f"Bearer {cliente_token}"}

    respuesta = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operacion("operacion-numerada"),
            "evento_id": evento_id,
            "asiento_id": obtener_asiento_id(evento_id, "A1")
        }
    )
    assert respuesta.status_code == 201

    repetida = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operacion("operacion-numerada"),
            "evento_id": evento_id,
            "asiento_id": obtener_asiento_id(evento_id, "A1")
        }
    )
    assert repetida.status_code == 200
    assert repetida.json()["compra"]["id"] == respuesta.json()["compra"]["id"]
    assert repetida.json()["compra"]["idempotente"] is True
    assert consultar_escalar(
        "SELECT COUNT(*) FROM compras WHERE cliente_id = ? AND operation_id = ?",
        (obtener_id_usuario(email("cliente1@prueba.com")), operacion("operacion-numerada"))
    ) == 1

    conflicto = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operacion("operacion-numerada"),
            "evento_id": evento_id,
            "asiento_id": obtener_asiento_id(evento_id, "A2")
        }
    )
    assert conflicto.status_code == 409


def obtener_asiento_id(evento_id, nombre):
    return consultar_escalar(
        "SELECT id FROM asientos WHERE evento_id = ? AND nombre = ?",
        (evento_id, nombre),
    )


def obtener_zona_id(evento_id, nombre):
    return consultar_escalar(
        "SELECT id FROM zonas WHERE evento_id = ? AND nombre = ?",
        (evento_id, nombre),
    )


def consultar_escalar(consulta, parametros=()):
    # Convierte los marcadores ? heredados de SQLite a parámetros SQLAlchemy.
    indice = iter(range(len(parametros)))
    consulta = re.sub(r"\?", lambda _: f":p{next(indice)}", consulta)
    valores = {f"p{i}": valor for i, valor in enumerate(parametros)}
    with engine.connect() as conexion:
        return conexion.execute(text(consulta), valores).scalar_one()


def test_compra_no_numerada_y_zona_agotada(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, email("owner@prueba.com"))
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        zonas=[{"nombre": "General", "capacidad": 1}]
    )
    token = iniciar_sesion(cliente, email("cliente1@prueba.com"))
    zona_id = obtener_zona_id(evento_id, "General")
    headers = {"Authorization": f"Bearer {token}"}

    respuesta = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operacion("operacion-zona"),
            "evento_id": evento_id,
            "zona_id": zona_id
        }
    )
    assert respuesta.status_code == 201
    repetida = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operacion("operacion-zona"),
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
        (obtener_id_usuario(email("cliente1@prueba.com")), operacion("operacion-zona"))
    ) == 1

    agotada = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operacion("operacion-zona-2"),
            "evento_id": evento_id,
            "zona_id": zona_id
        }
    )
    assert agotada.status_code == 409


def test_cliente_no_cliente_y_evento_no_publicado(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, email("owner@prueba.com"))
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
            "operation_id": operacion("owner-compra"),
            "evento_id": evento_id,
            "asiento_id": asiento_id
        }
    )
    assert owner_respuesta.status_code == 403

    cliente_token = iniciar_sesion(cliente, email("cliente1@prueba.com"))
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
            "operation_id": operacion("borrador-compra"),
            "evento_id": borrador.json()["id"],
            "asiento_id": asiento_borrador
        }
    )
    assert respuesta.status_code == 409


def test_concurrencia_mismo_asiento(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, email("owner@prueba.com"))
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1"]
    )
    asiento_id = obtener_asiento_id(evento_id, "A1")
    cliente1_token = iniciar_sesion(cliente, email("cliente1@prueba.com"))
    cliente2_token = iniciar_sesion(cliente, email("cliente2@prueba.com"))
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
            (cliente1_token, operacion("concurrente-1")),
            (cliente2_token, operacion("concurrente-2"))
        ]))

    assert sorted(respuesta.status_code for respuesta in resultados) == [201, 409]
    assert consultar_escalar(
        "SELECT COUNT(*) FROM compras WHERE asiento_id = ?",
        (asiento_id,)
    ) == 1


def test_operation_id_igual_por_clientes_distintos(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, email("owner@prueba.com"))
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1", "A2"]
    )
    asiento1 = obtener_asiento_id(evento_id, "A1")
    asiento2 = obtener_asiento_id(evento_id, "A2")
    cliente1_token = iniciar_sesion(cliente, email("cliente1@prueba.com"))
    cliente2_token = iniciar_sesion(cliente, email("cliente2@prueba.com"))

    respuesta1 = cliente.post(
        "/compras",
        headers={"Authorization": f"Bearer {cliente1_token}"},
        json={
            "operation_id": operacion("mismo-operation"),
            "evento_id": evento_id,
            "asiento_id": asiento1
        }
    )
    respuesta2 = cliente.post(
        "/compras",
        headers={"Authorization": f"Bearer {cliente2_token}"},
        json={
            "operation_id": operacion("mismo-operation"),
            "evento_id": evento_id,
            "asiento_id": asiento2
        }
    )

    assert respuesta1.status_code == 201
    assert respuesta2.status_code == 201


def test_solicitud_debe_tener_un_selector(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, email("owner@prueba.com"))
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        asientos=["A1"],
        zonas=[{"nombre": "General", "capacidad": 1}]
    )
    cliente_token = iniciar_sesion(cliente, email("cliente1@prueba.com"))
    headers = {"Authorization": f"Bearer {cliente_token}"}

    sin_selector = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operacion("sin-selector"),
            "evento_id": evento_id
        }
    )
    assert sin_selector.status_code == 422

    con_ambos = cliente.post(
        "/compras",
        headers=headers,
        json={
            "operation_id": operacion("ambos-selectores"),
            "evento_id": evento_id,
            "asiento_id": obtener_asiento_id(evento_id, "A1"),
            "zona_id": obtener_zona_id(evento_id, "General")
        }
    )
    assert con_ambos.status_code == 422


def test_concurrencia_zona_agotada(cliente):
    crear_owner_y_clientes(cliente)
    owner_token = iniciar_sesion(cliente, email("owner@prueba.com"))
    evento_id = crear_evento_publicado(
        cliente,
        owner_token,
        zonas=[{"nombre": "General", "capacidad": 1}]
    )
    zona_id = obtener_zona_id(evento_id, "General")
    cliente1_token = iniciar_sesion(cliente, email("cliente1@prueba.com"))
    cliente2_token = iniciar_sesion(cliente, email("cliente2@prueba.com"))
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
            (cliente1_token, operacion("zona-concurrente-1")),
            (cliente2_token, operacion("zona-concurrente-2"))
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
