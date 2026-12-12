import importlib
from contextlib import AbstractContextManager
from datetime import datetime, timedelta, timezone
from hashlib import sha256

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
        "postgresql+psycopg://test:test@localhost/ticketera_gateway_test",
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
        True,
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
    _, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")

    with session_factory.begin() as session:
        session.add(models.Usuario(
            id=73,
            nombre="Administrador",
            email="admin@administrador.tkt.com",
            rol="administrador",
            contrasena_hash="hash",
        ))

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
                "confirmar_contrasena": contrasena,
                "rol": "administrador",
            },
        )

    assert respuesta.status_code == 201
    assert respuesta.json() == {
        "mensaje": "Cuenta creada correctamente. Iniciá sesión para continuar",
        "nombre": "Nuevo cliente",
        "email": "nuevo@example.com",
        "rol": "cliente",
    }
    guardado = database.buscar_usuario_por_email("nuevo@example.com")
    assert guardado[3] == "cliente"
    assert guardado[4] != contrasena
    assert seguridad.verificar_contrasena(contrasena, guardado[4])


@pytest.mark.parametrize("email", [
    "alta@administrador.tkt.com",
    "alta@organizador.tkt.com",
])
def test_registro_publico_rechaza_dominios_institucionales_sin_persistir(
    gateway_store,
    email,
):
    database, _, _ = gateway_store
    main = importlib.import_module("gateway.main")

    with TestClient(main.app) as client:
        respuesta = client.post(
            "/usuarios",
            json={
                "nombre": "Alta institucional",
                "email": email,
                "contrasena": "clave-segura-123",
                "confirmar_contrasena": "clave-segura-123",
            },
        )

    assert respuesta.status_code == 403
    assert respuesta.json()["detail"] == (
        "Los correos institucionales deben solicitar el alta a un administrador"
    )
    assert database.buscar_usuario_por_email(email) is None


def test_registro_normaliza_confirmacion_y_rechaza_contrasenas(gateway_store):
    main = importlib.import_module("gateway.main")

    with TestClient(main.app) as client:
        mismatched = client.post("/usuarios", json={
            "nombre": "Cliente Nuevo",
            "email": "nuevo@example.com",
            "contrasena": "clave1234",
            "confirmar_contrasena": "otra1234",
        })
        weak = client.post("/usuarios", json={
            "nombre": "Cliente Nuevo",
            "email": "nuevo@example.com",
            "contrasena": "abcdefgh",
            "confirmar_contrasena": "abcdefgh",
        })
        missing_confirmation = client.post("/usuarios", json={
            "nombre": "Cliente Nuevo",
            "email": "nuevo@example.com",
            "contrasena": "clave1234",
        })
        valid = client.post("/usuarios", json={
            "nombre": "Cliente Nuevo",
            "email": "  NUEVO@Example.COM ",
            "contrasena": "clave1234",
            "confirmar_contrasena": "clave1234",
        })

    assert mismatched.status_code == 422
    assert weak.status_code == 422
    assert missing_confirmation.status_code == 422
    assert valid.status_code == 201
    assert valid.json()["email"] == "nuevo@example.com"


def test_recuperacion_vencida_reutilizada_y_exitosa(gateway_store, monkeypatch):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    monkeypatch.setenv("ENVIRONMENT", "development")

    with session_factory.begin() as session:
        session.add(models.Usuario(
            nombre="Recuperable",
            email="recuperable@example.com",
            rol="cliente",
            contrasena_hash=seguridad.generar_hash("clave1234"),
        ))

    with TestClient(main.app) as client:
        solicitud = client.post("/password-recovery/request", json={
            "email": "recuperable@example.com",
        })
        assert solicitud.status_code == 200
        assert "recuperable" not in solicitud.json()["mensaje"].lower()

        inexistente = client.post("/password-recovery/request", json={
            "email": "no-existe@example.com",
        })
        assert inexistente.status_code == 200
        assert inexistente.json()["mensaje"] == solicitud.json()["mensaje"]

        token = solicitud.json().get("dev_token")
        assert token
        restablecido = client.post("/password-recovery/reset", json={
            "token": token,
            "contrasena": "nueva1234",
            "confirmar_contrasena": "nueva1234",
        })
        assert restablecido.status_code == 200

        reutilizado = client.post("/password-recovery/reset", json={
            "token": token,
            "contrasena": "otra1234",
            "confirmar_contrasena": "otra1234",
        })
        assert reutilizado.status_code == 400


def test_recuperacion_rechaza_token_vencido(gateway_store):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    crudo = "token-vencido-123456789"
    with session_factory.begin() as session:
        usuario = models.Usuario(
            nombre="Vencido",
            email="vencido@example.com",
            rol="cliente",
            contrasena_hash="hash",
        )
        session.add(usuario)
        session.flush()
        session.add(models.PasswordResetToken(
            usuario_id=usuario.id,
            token_hash=sha256(crudo.encode("utf-8")).hexdigest(),
            expires_at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
            used=False,
        ))

    with TestClient(main.app) as client:
        respuesta = client.post("/password-recovery/reset", json={
            "token": crudo,
            "contrasena": "nueva1234",
            "confirmar_contrasena": "nueva1234",
        })

    assert respuesta.status_code == 400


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
                "confirmar_contrasena": "clave-segura-123",
            },
        )

    assert respuesta.status_code == 409
    assert respuesta.json()["detail"] == (
        "Este correo electrónico ya está registrado. "
        "Si no recordás tu contraseña, hacé clic en Olvidé mi contraseña"
    )


def test_administracion_de_usuarios_exige_admin_y_valida_dominios(gateway_store):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(
                id=1,
                nombre="Cliente",
                email="cliente@example.com",
                rol="cliente",
                contrasena_hash="hash",
            ),
            models.Usuario(
                id=2,
                nombre="Administrador",
                email="admin@administrador.tkt.com",
                rol="administrador",
                contrasena_hash="hash",
            ),
        ])

    payload = {
        "nombre": "Organizador",
        "email": "organizador@organizador.tkt.com",
        "contrasena": "clave-segura-123",
        "rol": "event_owner",
    }
    alta_incompatible = {
        "nombre": "Organizador inválido",
        "email": "invalido@example.com",
        "contrasena": "clave-segura-123",
        "rol": "event_owner",
    }
    cliente_institucional = {
        "nombre": "Cliente inválido",
        "email": "cliente@administrador.tkt.com",
        "contrasena": "clave-segura-123",
        "rol": "cliente",
    }
    administrador_valido = {
        "nombre": "Administrador válido",
        "email": "nuevo@administrador.tkt.com",
        "contrasena": "clave-segura-123",
        "rol": "administrador",
    }
    with TestClient(main.app) as client:
        sin_token = client.post("/administrador/usuarios", json=payload)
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
        incompatible = client.post(
            "/administrador/usuarios",
            headers={
                "Authorization": (
                    "Bearer "
                    + seguridad.generar_token(2, "administrador")
                )
            },
            json=alta_incompatible,
        )
        cliente_rechazado = client.post(
            "/administrador/usuarios",
            headers={
                "Authorization": (
                    "Bearer "
                    + seguridad.generar_token(2, "administrador")
                )
            },
            json=cliente_institucional,
        )
        administrador_creado = client.post(
            "/administrador/usuarios",
            headers={
                "Authorization": (
                    "Bearer "
                    + seguridad.generar_token(2, "administrador")
                )
            },
            json=administrador_valido,
        )

    assert sin_token.status_code == 401
    assert denegada.status_code == 403
    assert aceptada.status_code == 201
    assert aceptada.json() == {
        "mensaje": "Usuario creado por administrador",
        "nombre": "Organizador",
        "email": "organizador@organizador.tkt.com",
        "rol": "event_owner",
    }
    assert database.buscar_usuario_por_email("organizador@organizador.tkt.com")[3] == (
        "event_owner"
    )
    assert administrador_creado.status_code == 201
    assert database.buscar_usuario_por_email("nuevo@administrador.tkt.com")[3] == (
        "administrador"
    )
    assert incompatible.status_code == 422
    assert cliente_rechazado.status_code == 422
    assert database.buscar_usuario_por_email("invalido@example.com") is None
    assert database.buscar_usuario_por_email("cliente@administrador.tkt.com") is None


def test_admin_lista_usuarios_y_cambia_roles_sin_exponer_hashes(gateway_store):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(
                id=90,
                nombre="Admin",
                email="admin@example.com",
                rol="administrador",
                contrasena_hash="hash-admin",
            ),
            models.Usuario(
                id=91,
                nombre="Cliente",
                email="cliente@organizador.tkt.com",
                rol="cliente",
                contrasena_hash="hash-cliente",
            ),
        ])

    admin_headers = {
        "Authorization": (
            "Bearer " + seguridad.generar_token(90, "administrador")
        )
    }
    client_headers = {
        "Authorization": "Bearer " + seguridad.generar_token(91, "cliente")
    }
    with TestClient(main.app) as client:
        sin_token = client.get("/administrador/usuarios")
        denegada = client.get(
            "/administrador/usuarios",
            headers=client_headers,
        )
        listado = client.get(
            "/administrador/usuarios",
            headers=admin_headers,
        )
        cambio = client.patch(
            "/administrador/usuarios/91/rol",
            headers=admin_headers,
            json={"rol": "event_owner"},
        )
        promocion_incompatible = client.patch(
            "/administrador/usuarios/91/rol",
            headers=admin_headers,
            json={"rol": "administrador"},
        )
        auto_cambio = client.patch(
            "/administrador/usuarios/90/rol",
            headers=admin_headers,
            json={"rol": "cliente"},
        )

    assert sin_token.status_code == 401
    assert denegada.status_code == 403
    assert listado.status_code == 200
    assert "contrasena_hash" not in str(listado.json())
    assert cambio.status_code == 200
    assert cambio.json()["usuario"]["rol"] == "event_owner"
    assert promocion_incompatible.status_code == 422
    assert auto_cambio.status_code == 409
    assert database.buscar_usuario_por_email("cliente@organizador.tkt.com")[3] == (
        "event_owner"
    )
    assert all(
        "contrasena_hash" not in usuario
        for usuario in database.listar_usuarios()
    )


def test_admin_puede_degradar_cuenta_institucional_a_cliente(gateway_store):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")

    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(
                id=100,
                nombre="Admin",
                email="admin@administrador.tkt.com",
                rol="administrador",
                contrasena_hash="hash-admin",
            ),
            models.Usuario(
                id=101,
                nombre="Organizador",
                email="owner@organizador.tkt.com",
                rol="event_owner",
                contrasena_hash="hash-owner",
            ),
        ])

    headers = {
        "Authorization": "Bearer " + seguridad.generar_token(100, "administrador")
    }
    with TestClient(main.app) as client:
        respuesta = client.patch(
            "/administrador/usuarios/101/rol",
            headers=headers,
            json={"rol": "cliente"},
        )

    assert respuesta.status_code == 200
    assert respuesta.json()["usuario"]["rol"] == "cliente"
    assert database.buscar_usuario_por_email("owner@organizador.tkt.com")[3] == "cliente"


def test_no_se_puede_degradar_al_ultimo_administrador_activo(gateway_store):
    database, models, session_factory = gateway_store
    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(id=110, nombre="Admin activo", email="activo@administrador.tkt.com", rol="administrador", contrasena_hash="hash", activo=True),
            models.Usuario(id=111, nombre="Admin inactivo", email="inactivo@administrador.tkt.com", rol="administrador", contrasena_hash="hash", activo=False),
        ])

    with pytest.raises(ValueError, match="administrador activo"):
        database.actualizar_rol_usuario(110, "cliente", administrador_id=999)


def _headers(seguridad, usuario_id, rol):
    return {"Authorization": f"Bearer {seguridad.generar_token(usuario_id, rol)}"}


def test_administrador_cambia_estado_rechaza_autogestion_y_preserva_ultimo_activo(
    gateway_store,
):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(id=201, nombre="Admin uno", email="uno@administrador.tkt.com", rol="administrador", contrasena_hash="hash"),
            models.Usuario(id=202, nombre="Admin dos", email="dos@administrador.tkt.com", rol="administrador", contrasena_hash="hash"),
            models.Usuario(id=203, nombre="Cliente", email="cliente@example.com", rol="cliente", contrasena_hash="hash"),
        ])

    with TestClient(main.app) as client:
        propio = client.patch("/administrador/usuarios/201/estado", headers=_headers(seguridad, 201, "administrador"), json={"activo": False})
        desactivar = client.patch("/administrador/usuarios/203/estado", headers=_headers(seguridad, 201, "administrador"), json={"activo": False})
        reactivar = client.patch("/administrador/usuarios/203/estado", headers=_headers(seguridad, 201, "administrador"), json={"activo": True})
        permitido = client.patch("/administrador/usuarios/201/estado", headers=_headers(seguridad, 202, "administrador"), json={"activo": False})
        bloqueado = client.patch("/administrador/usuarios/202/estado", headers=_headers(seguridad, 202, "administrador"), json={"activo": False})

    assert propio.status_code == 409
    assert desactivar.status_code == 200
    assert desactivar.json()["usuario"]["activo"] is False
    assert reactivar.status_code == 200
    assert reactivar.json()["usuario"]["activo"] is True
    assert permitido.status_code == 200
    assert bloqueado.status_code == 409
    assert database.buscar_usuario_por_id(202)[5] is True


def test_cuenta_desactivada_no_inicia_sesion_ni_usa_jwt_previo(gateway_store):
    _, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    contrasena = "clave-segura-123"
    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(id=211, nombre="Admin", email="admin@administrador.tkt.com", rol="administrador", contrasena_hash="hash"),
            models.Usuario(id=212, nombre="Cliente", email="cliente@example.com", rol="cliente", contrasena_hash=seguridad.generar_hash(contrasena)),
        ])

    token_previo = seguridad.generar_token(212, "cliente")
    with TestClient(main.app) as client:
        desactivar = client.patch("/administrador/usuarios/212/estado", headers=_headers(seguridad, 211, "administrador"), json={"activo": False})
        login = client.post("/login", json={"email": "cliente@example.com", "contrasena": contrasena})
        perfil = client.get("/perfil", headers={"Authorization": f"Bearer {token_previo}"})

    assert desactivar.status_code == 200
    assert login.status_code == 403
    assert login.json()["detail"] == "La cuenta está desactivada"
    assert perfil.status_code == 403
    assert perfil.json()["detail"] == "La cuenta está desactivada"


def test_cola_gateway_sse_reconexion_respaldo_y_autorizacion(
    gateway_store,
    monkeypatch,
):
    _, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(id=301, nombre="Cliente", email="cliente-cola@example.com", rol="cliente", contrasena_hash="hash"),
            models.Usuario(id=302, nombre="Otro", email="otro-cola@example.com", rol="cliente", contrasena_hash="hash"),
            models.Usuario(id=303, nombre="Inactivo", email="inactivo-cola@example.com", rol="cliente", contrasena_hash="hash", activo=False),
            models.Usuario(id=304, nombre="Admin", email="admin-cola@administrador.tkt.com", rol="administrador", contrasena_hash="hash"),
        ])

    class Respuesta:
        def __init__(self, status_code, contenido):
            self.status_code = status_code
            self.contenido = contenido

        def json(self):
            return self.contenido

    consultas = iter([
        {"solicitud": {"id": 17, "estado": "esperando", "posicion": 2}},
        {"solicitud": {"id": 17, "estado": "habilitado", "posicion": None}},
        {"solicitud": {"id": 17, "estado": "comprado", "posicion": None}},
        {"solicitud": {"id": 17, "estado": "comprado", "posicion": None}},
    ])
    llamadas = []

    def servicio(metodo, url, token, json_body=None):
        llamadas.append((metodo, url, token, json_body))
        cliente_id = int(seguridad.verificar_token(token)["sub"])
        if cliente_id == 302 and "/colas/17" in url:
            return Respuesta(404, {"detail": "Solicitud de cola no encontrada"})
        if metodo == "GET" and url.endswith("/colas/17"):
            return Respuesta(200, next(consultas))
        if metodo == "DELETE" and url.endswith("/colas/17"):
            return Respuesta(404, {"detail": "Solicitud de cola no encontrada"})
        return Respuesta(200, {"evento_id": 91, "habilitada": True})

    monkeypatch.setattr(main, "_solicitar_servicio", servicio)
    monkeypatch.setattr(main.time, "sleep", lambda _: None)
    cliente_headers = _headers(seguridad, 301, "cliente")
    otro_headers = _headers(seguridad, 302, "cliente")
    inactivo_headers = _headers(seguridad, 303, "cliente")
    admin_headers = _headers(seguridad, 304, "administrador")

    with TestClient(main.app) as client:
        respaldo = client.get("/colas/17", headers=cliente_headers)
        stream = client.get("/colas/17/eventos", headers=cliente_headers)
        reconexion = client.get("/colas/17/eventos", headers=cliente_headers)
        consulta_ajena = client.get("/colas/17", headers=otro_headers)
        cancelacion_ajena = client.delete("/colas/17", headers=otro_headers)
        configurar_cliente = client.put(
            "/administrador/eventos/91/cola",
            headers=cliente_headers,
            json={"habilitada": True},
        )
        configurar_admin = client.put(
            "/administrador/eventos/91/cola",
            headers=admin_headers,
            json={"habilitada": True},
        )
        bloqueadas = [
            client.post("/eventos/91/cola", headers=inactivo_headers, json={"operation_id": "inactivo"}),
            client.get("/colas/17", headers=inactivo_headers),
            client.delete("/colas/17", headers=inactivo_headers),
            client.get("/colas/17/eventos", headers=inactivo_headers),
        ]

    assert respaldo.status_code == 200
    assert respaldo.json()["solicitud"]["estado"] == "esperando"
    assert stream.headers["content-type"].startswith("text/event-stream")
    assert "event: estado" in stream.text
    assert '"estado": "habilitado"' in stream.text
    assert '"estado": "comprado"' in stream.text
    assert reconexion.status_code == 200
    assert reconexion.text.count("event: estado") == 1
    assert '"estado": "comprado"' in reconexion.text
    assert consulta_ajena.status_code == 404
    assert cancelacion_ajena.status_code == 404
    assert configurar_cliente.status_code == 403
    assert configurar_admin.status_code == 200
    assert all(respuesta.status_code == 403 for respuesta in bloqueadas)
    assert all(respuesta.json()["detail"] == "La cuenta está desactivada" for respuesta in bloqueadas)
    assert not any(token == inactivo_headers["Authorization"].removeprefix("Bearer ") for _, _, token, _ in llamadas)


def test_navegacion_administrativa_expone_y_protege_panel_de_colas():
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[2] / "mockups"
    auth_ui = (raiz / "auth-ui.js").read_text(encoding="utf-8")
    panel = (raiz / "colas-admin.html").read_text(encoding="utf-8")

    assert 'queuesLink.href = "colas-admin.html"' in auth_ui
    assert 'queuesLink.hidden = !administrator' in auth_ui
    assert '["usuarios.html", "colas-admin.html"].includes(currentPage)' in auth_ui
    assert 'href="usuarios.html"' in panel
    assert 'href="styles.css"' in panel
    assert 'href="auth-ui.js"' not in panel
    assert 'src="auth-ui.js"' in panel
    assert '"/administrador/eventos/${evento.id}/cola"' in panel


def test_administrador_consulta_compras_y_elimina_solo_sin_referencias(
    gateway_store,
    monkeypatch,
):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(id=221, nombre="Admin", email="admin@administrador.tkt.com", rol="administrador", contrasena_hash="hash"),
            models.Usuario(id=222, nombre="Sin referencias", email="sin@example.com", rol="cliente", contrasena_hash="hash"),
            models.Usuario(id=223, nombre="Con referencias", email="con@example.com", rol="cliente", contrasena_hash="hash"),
        ])

    class Respuesta:
        def __init__(self, contenido):
            self.status_code = 200
            self.contenido = contenido

        def json(self):
            return self.contenido

    def servicio(_metodo, url, _token, json_body=None):
        _ = json_body
        if url.endswith("/222/compras"):
            return Respuesta({"compras": [{"id": 11}]})
        if url.endswith("/222/referencias"):
            return Respuesta({"referencias": 0})
        if url.endswith("/223/referencias"):
            return Respuesta({"referencias": 1})
        return Respuesta({"referencias": 0})

    monkeypatch.setattr(main, "_solicitar_servicio", servicio)
    headers = _headers(seguridad, 221, "administrador")
    with TestClient(main.app) as client:
        historial = client.get("/administrador/usuarios/222/compras", headers=headers)
        eliminar = client.delete("/administrador/usuarios/222", headers=headers)
        rechazado = client.delete("/administrador/usuarios/223", headers=headers)

    assert historial.status_code == 200
    assert historial.json() == {"usuario_id": 222, "compras": [{"id": 11}]}
    assert eliminar.status_code == 204
    assert database.buscar_usuario_por_id(222) is None
    assert rechazado.status_code == 409
    assert database.buscar_usuario_por_id(223) is not None


def test_eliminacion_conservadora_no_borra_si_catalogo_o_ventas_falla(
    gateway_store,
    monkeypatch,
):
    database, models, session_factory = gateway_store
    main = importlib.import_module("gateway.main")
    seguridad = importlib.import_module("app.seguridad")
    with session_factory.begin() as session:
        session.add_all([
            models.Usuario(id=231, nombre="Admin", email="admin@administrador.tkt.com", rol="administrador", contrasena_hash="hash"),
            models.Usuario(id=232, nombre="Protegido", email="protegido@example.com", rol="cliente", contrasena_hash="hash"),
        ])

    monkeypatch.setattr(
        main,
        "_solicitar_servicio",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            __import__("fastapi").HTTPException(503, "Catálogo no disponible")
        ),
    )
    with TestClient(main.app) as client:
        respuesta = client.delete(
            "/administrador/usuarios/232",
            headers=_headers(seguridad, 231, "administrador"),
        )

    assert respuesta.status_code == 503
    assert database.buscar_usuario_por_id(232) is not None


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
