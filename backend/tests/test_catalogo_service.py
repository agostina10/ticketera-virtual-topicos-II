import importlib
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def catalogo(monkeypatch):
    monkeypatch.setenv(
        "CATALOGO_DATABASE_URL",
        "postgresql+psycopg://test:test@localhost/ticketera_catalogo_test"
    )
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "clave-secreta-de-prueba-con-longitud-suficiente"
    )

    database = importlib.import_module("catalogo.database")
    app_module = importlib.import_module("catalogo.main")
    models = importlib.import_module("catalogo.models")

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

    with TestClient(app_module.app) as client:
        yield client, test_session, app_module

    test_engine.dispose()


def crear_evento(
    session_factory,
    evento_id,
    fecha,
    estado,
    categoria="Música en vivo",
    ciudad="CABA",
):
    models = importlib.import_module("catalogo.models")

    with session_factory.begin() as session:
        session.add(models.Evento(
            id=evento_id,
            nombre=f"Evento {evento_id}",
            descripcion=None,
            fecha=fecha,
            lugar="Teatro",
            categoria=categoria,
            ciudad=ciudad,
            organizador_id=17,
            estado=estado,
        ))


def token(rol, usuario_id=123):
    seguridad = importlib.import_module("app.seguridad")
    return seguridad.generar_token(usuario_id, rol)


def test_get_eventos_conserva_contrato_y_solo_lista_publicados(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 8, "2027-01-01T20:00:00", "publicado")
    crear_evento(session_factory, 3, "2026-01-01T20:00:00", "publicado")
    crear_evento(session_factory, 5, "2025-01-01T20:00:00", "borrador")

    respuesta = client.get("/eventos")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "total": 2,
        "eventos": [
            {
                "id": 3,
                "nombre": "Evento 3",
                "descripcion": None,
                "fecha": "2026-01-01T20:00:00",
                "lugar": "Teatro",
                "ciudad": "CABA",
                "categoria": "Música en vivo",
                "precio": 150.0,
                "imagen": None,
                "capacidad": 100,
                "modalidad": "numerada",
            },
            {
                "id": 8,
                "nombre": "Evento 8",
                "descripcion": None,
                "fecha": "2027-01-01T20:00:00",
                "lugar": "Teatro",
                "ciudad": "CABA",
                "categoria": "Música en vivo",
                "precio": 150.0,
                "imagen": None,
                "capacidad": 100,
                "modalidad": "numerada",
            },
        ],
    }


def test_seed_de_35_eventos_es_idempotente(catalogo, monkeypatch):
    client, session_factory, _ = catalogo
    seed = importlib.import_module("catalogo.seed_eventos")
    monkeypatch.setattr(seed, "SessionLocal", session_factory)
    monkeypatch.setattr(seed, "_registrar_inventario", lambda *_: "creado")
    monkeypatch.setattr(seed, "_hay_inventario_disponible", lambda _evento_id: True)

    primera = seed.cargar_eventos()
    segunda = seed.cargar_eventos()

    respuesta = client.get("/eventos")
    assert primera["creados"] == 35
    assert segunda["creados"] == 0
    assert segunda["conservados"] == 35
    assert respuesta.json()["total"] == 35
    assert all(150 <= evento["precio"] <= 500 for evento in respuesta.json()["eventos"])

    for evento in respuesta.json()["eventos"]:
        from pathlib import Path
        ruta = Path(__file__).resolve().parent.parent.parent / "mockups" / evento["imagen"]
        assert ruta.exists()

    eventos_por_nombre = {
        evento["nombre"]: evento
        for evento in respuesta.json()["eventos"]
    }
    assert eventos_por_nombre["Acordes de ciudad"]["categoria"] == "Música"
    assert eventos_por_nombre["Tango entre luces"]["categoria"] == "Tango"
    assert eventos_por_nombre["Ritmos de verano"]["categoria"] == "Música"
    assert eventos_por_nombre["Ritmos de Buenos Aires"]["categoria"] == (
        "Música en vivo"
    )
    assert eventos_por_nombre["Ritmos de Buenos Aires"]["precio"] == 390.0
    assert eventos_por_nombre["Festival del mar"]["precio"] == 500.0


def test_matriz_de_20_eventos_nuevos_coincide_con_afiches_y_spec():
    seed = importlib.import_module("catalogo.seed_eventos")
    esperados = [
        ("Ritmos de Buenos Aires", "CABA", "Música en vivo", "2027-03-20", 390, "ritmos-de-buenos-aires.png"),
        ("Jazz en la ciudad", "CABA", "Jazz", "2027-03-27", 350, "jazz-en-la-ciudad.png"),
        ("Rock urbano", "CABA", "Rock", "2027-04-03", 450, "rock-urbano.png"),
        ("Festival de las luces", "CABA", "Festivales", "2027-04-10", 480, "festival-de-las-luces.png"),
        ("Entre acordes", "La Plata", "Música en vivo", "2027-04-17", 320, "entre-acordes.png"),
        ("Noches de jazz", "La Plata", "Jazz", "2027-04-24", 280, "noches-de-jazz.png"),
        ("Rock bajo el cielo", "La Plata", "Rock", "2027-05-01", 420, "rock-bajo-el-cielo.png"),
        ("Festival de primavera", "La Plata", "Festivales", "2027-05-08", 350, "festival-de-primavera.png"),
        ("Melodías serranas", "Córdoba", "Música en vivo", "2027-05-15", 300, "melodias-serranas.png"),
        ("Jazz entre montañas", "Córdoba", "Jazz", "2027-05-22", 380, "jazz-entre-montanas.png"),
        ("Ecos del rock", "Córdoba", "Rock", "2027-05-29", 450, "ecos-del-rock.png"),
        ("Festival de las sierras", "Córdoba", "Festivales", "2027-06-05", 490, "festival-de-las-sierras.png"),
        ("Canciones frente al mar", "Mar del Plata", "Música en vivo", "2027-06-12", 350, "canciones-frente-al-mar.png"),
        ("Jazz al atardecer", "Mar del Plata", "Jazz", "2027-06-19", 320, "jazz-al-atardecer.png"),
        ("Rock en la costa", "Mar del Plata", "Rock", "2027-06-26", 430, "rock-en-la-costa.png"),
        ("Festival del mar", "Mar del Plata", "Festivales", "2027-07-03", 500, "festival-del-mar.png"),
        ("Una noche de canciones", "Villa Carlos Paz", "Música en vivo", "2027-07-10", 250, "una-noche-de-canciones.png"),
        ("Jazz junto al lago", "Villa Carlos Paz", "Jazz", "2027-07-17", 290, "jazz-junto-al-lago.png"),
        ("Guitarras en vivo", "Villa Carlos Paz", "Rock", "2027-07-24", 400, "guitarras-en-vivo.png"),
        ("Festival de verano", "Villa Carlos Paz", "Festivales", "2027-07-31", 450, "festival-de-verano.png"),
    ]
    eventos_por_nombre = {evento["nombre"]: evento for evento in seed.EVENTOS}
    directorio_imagenes = Path(__file__).resolve().parents[2] / "mockups" / "imagenes"

    assert len(esperados) == 20
    for nombre, ciudad, categoria, fecha, precio, archivo in esperados:
        evento = eventos_por_nombre[nombre]
        assert evento["ciudad"] == ciudad
        assert evento["categoria"] == categoria
        assert evento["fecha"].startswith(fecha)
        assert evento["precio"] == precio
        assert evento["imagen"] == f"imagenes/{archivo}"
        assert (directorio_imagenes / archivo).is_file()


def test_eventos_nuevos_conservan_horarios_lugares_y_modalidades(catalogo, monkeypatch):
    _, session_factory, _ = catalogo
    seed = importlib.import_module("catalogo.seed_eventos")
    models = importlib.import_module("catalogo.models")
    monkeypatch.setattr(seed, "SessionLocal", session_factory)
    inventarios = {}
    datos_eventos_anteriores = seed.EVENTOS[:15]

    with session_factory.begin() as session:
        for indice, evento in enumerate(datos_eventos_anteriores, start=101):
            capacidad = 24 if evento["modalidad"] == "numerada" else 100
            session.add(models.Evento(
                id=indice,
                nombre=evento["nombre"],
                descripcion=f"{evento['categoria']} en {evento['ciudad']}.",
                fecha=evento["fecha"],
                lugar=evento["lugar"],
                organizador_id=1,
                ciudad=evento["ciudad"],
                categoria=evento["categoria"],
                precio=evento["precio"],
                imagen=evento["imagen"],
                capacidad=capacidad,
                modalidad=evento["modalidad"],
                estado="publicado",
            ))

    def registrar_inventario(evento_id, asientos, zonas):
        with session_factory() as session:
            nombre = session.get(models.Evento, evento_id).nombre
        inventarios[nombre] = (
            list(asientos),
            [
                (zona.nombre, zona.capacidad, zona.precio_unitario)
                for zona in zonas
            ],
        )

    monkeypatch.setattr(seed, "_registrar_inventario", registrar_inventario)
    monkeypatch.setattr(seed, "_hay_inventario_disponible", lambda _evento_id: True)

    seed.cargar_eventos()

    eventos = {evento["nombre"]: evento for evento in seed.EVENTOS}
    eventos_nuevos = {
        "Ritmos de Buenos Aires": ("2027-03-20T20:30:00", "Centro Cultural Kirchner", "numerada"),
        "Jazz en la ciudad": ("2027-03-27T21:00:00", "Bebop Club", "numerada"),
        "Rock urbano": ("2027-04-03T20:30:00", "Teatro Vorterix", "numerada"),
        "Festival de las luces": ("2027-04-10T18:00:00", "Parque de la Ciudad", "general"),
        "Entre acordes": ("2027-04-17T20:30:00", "Teatro Argentino", "numerada"),
        "Noches de jazz": ("2027-04-24T21:00:00", "Jazz Club La Plata", "numerada"),
        "Rock bajo el cielo": ("2027-05-01T20:30:00", "Plaza Moreno", "general"),
        "Festival de primavera": ("2027-05-08T18:00:00", "Pasaje Dardo Rocha", "numerada"),
        "Melodías serranas": ("2027-05-15T20:30:00", "Plaza de la Música", "numerada"),
        "Jazz entre montañas": ("2027-05-22T21:00:00", "Teatro del Libertador", "numerada"),
        "Ecos del rock": ("2027-05-29T20:30:00", "Quality Espacio", "general"),
        "Festival de las sierras": ("2027-06-05T18:00:00", "Parque Sarmiento", "numerada"),
        "Canciones frente al mar": ("2027-06-12T20:30:00", "Teatro Auditorium", "numerada"),
        "Jazz al atardecer": ("2027-06-19T21:00:00", "Club TRI", "numerada"),
        "Rock en la costa": ("2027-06-26T20:30:00", "MUTE", "numerada"),
        "Festival del mar": ("2027-07-03T18:00:00", "Parque Camet", "general"),
        "Una noche de canciones": ("2027-07-10T20:30:00", "Teatro Luxor", "numerada"),
        "Jazz junto al lago": ("2027-07-17T21:00:00", "Anfiteatro Municipal", "general"),
        "Guitarras en vivo": ("2027-07-24T20:30:00", "Teatro del Lago", "numerada"),
        "Festival de verano": ("2027-07-31T18:00:00", "Parque Temático", "numerada"),
    }
    nombres_eventos_anteriores = {
        "Acordes de ciudad",
        "El misterio del telón",
        "Historias de familia",
        "Jazz bajo las estrellas",
        "Melodías frente al mar",
        "El último acto",
        "Rock en las sierras",
        "Una noche de enredos",
        "Noches de folklore",
        "Risas sin control",
        "Ritmos de verano",
        "Secretos del escenario",
        "Sinfonía de medianoche",
        "Tango entre luces",
        "Verano a puro rock",
    }
    eventos_generales = {
        "Festival de las luces",
        "Rock bajo el cielo",
        "Ecos del rock",
        "Festival del mar",
        "Jazz junto al lago",
    }

    assert len(seed.EVENTOS) == 35
    assert nombres_eventos_anteriores.issubset(eventos)
    assert len(eventos_nuevos) == 20
    with session_factory() as session:
        ids_persistidos = {
            evento.nombre: evento.id
            for evento in session.query(models.Evento).all()
        }
    assert {
        evento["nombre"]: ids_persistidos[evento["nombre"]]
        for evento in datos_eventos_anteriores
    } == {
        evento["nombre"]: indice
        for indice, evento in enumerate(datos_eventos_anteriores, start=101)
    }

    for nombre, (fecha, lugar, modalidad) in eventos_nuevos.items():
        evento = eventos[nombre]
        assert (evento["fecha"], evento["lugar"], evento["modalidad"]) == (
            fecha,
            lugar,
            modalidad,
        )
        asientos, zonas = inventarios[nombre]
        if nombre in eventos_generales:
            assert asientos == []
            assert zonas == [
                ("General", 100, eventos[nombre]["precio"])
            ]
        else:
            assert asientos == [f"A{numero}" for numero in range(1, 25)]
            assert zonas == []

    assert len(eventos_generales) == 5
    assert len(eventos_nuevos.keys() - eventos_generales) == 15


def test_seed_conserva_metadatos_y_estado_de_eventos_existentes(catalogo, monkeypatch):
    _, session_factory, _ = catalogo
    seed = importlib.import_module("catalogo.seed_eventos")
    models = importlib.import_module("catalogo.models")
    monkeypatch.setattr(seed, "SessionLocal", session_factory)
    datos = seed.EVENTOS[0]
    original = models.Evento(
        id=900,
        nombre=datos["nombre"],
        descripcion="Descripción previa",
        fecha=datos["fecha"],
        lugar="Lugar previo",
        organizador_id=77,
        ciudad="Ciudad previa",
        categoria="Categoría previa",
        precio=123.45,
        imagen="imagen-previa.png",
        capacidad=73,
        modalidad="general",
        estado="borrador",
    )
    with session_factory.begin() as session:
        session.add(original)

    def snapshot(evento):
        return (
            evento.nombre,
            evento.descripcion,
            evento.fecha,
            evento.lugar,
            evento.organizador_id,
            evento.ciudad,
            evento.categoria,
            str(evento.precio),
            evento.imagen,
            evento.capacidad,
            evento.modalidad,
            evento.estado,
        )

    original_snapshot = snapshot(original)
    monkeypatch.setattr(seed, "_registrar_inventario", lambda *_: "idempotente")
    monkeypatch.setattr(seed, "_hay_inventario_disponible", lambda _evento_id: True)

    seed.cargar_eventos()

    with session_factory() as session:
        persisted = session.get(models.Evento, 900)
        assert snapshot(persisted) == original_snapshot


def test_seed_no_publica_evento_si_ventas_falla(catalogo, monkeypatch):
    _, session_factory, _ = catalogo
    seed = importlib.import_module("catalogo.seed_eventos")
    models = importlib.import_module("catalogo.models")
    monkeypatch.setattr(seed, "SessionLocal", session_factory)

    def ventas_no_disponible(*_args):
        raise RuntimeError("Ventas no disponible")

    monkeypatch.setattr(seed, "_registrar_inventario", ventas_no_disponible)

    with pytest.raises(RuntimeError, match="Ventas no disponible"):
        seed.cargar_eventos()

    with session_factory() as session:
        evento = session.query(models.Evento).one()
        assert evento.estado == "borrador"


def test_filtros_detalle_y_sin_resultados(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 21, "2027-05-02T21:30:00", "publicado")

    filtrado = client.get("/eventos", params={
        "nombre": "Evento 21",
        "ciudad": "CABA",
        "fecha": "2027-05-02",
    })
    sin_resultados = client.get("/eventos", params={"nombre": "Inexistente"})
    detalle = client.get("/eventos/21")

    assert filtrado.status_code == 200
    assert filtrado.json()["total"] == 1
    assert sin_resultados.status_code == 200
    assert sin_resultados.json()["total"] == 0
    assert detalle.status_code == 200
    assert detalle.json()["id"] == 21


def test_filtro_unifica_musica_y_musica_en_vivo_y_se_combina(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(
        session_factory,
        41,
        "2027-03-10T20:00:00",
        "publicado",
        categoria="Música",
        ciudad="La Plata",
    )
    crear_evento(
        session_factory,
        42,
        "2027-03-11T20:00:00",
        "publicado",
        categoria="Música en vivo",
        ciudad="CABA",
    )
    crear_evento(
        session_factory,
        43,
        "2027-03-10T20:00:00",
        "publicado",
        categoria="Jazz",
        ciudad="La Plata",
    )

    por_musica = client.get("/eventos", params={"categoria": "Música"})
    por_musica_en_vivo = client.get(
        "/eventos",
        params={"categoria": "Música en vivo"},
    )
    por_nombre = client.get("/eventos", params={"nombre": "Evento 41"})
    por_ciudad = client.get("/eventos", params={"ciudad": "La Plata"})
    por_fecha = client.get("/eventos", params={"fecha": "2027-03-10"})
    combinados = client.get(
        "/eventos",
        params={
            "categoria": "Música en vivo",
            "ciudad": "La Plata",
            "fecha": "2027-03-10",
            "nombre": "Evento 41",
        },
    )

    assert por_musica.json()["total"] == 2
    assert por_musica_en_vivo.json()["total"] == 2
    assert por_nombre.json()["total"] == 1
    assert por_ciudad.json()["total"] == 2
    assert por_fecha.json()["total"] == 2
    assert {
        evento["categoria"]
        for evento in por_musica.json()["eventos"]
    } == {"Música", "Música en vivo"}
    assert combinados.json()["total"] == 1
    assert combinados.json()["eventos"][0]["id"] == 41


@pytest.mark.parametrize(
    ("estado", "publicado"),
    [("publicado", True), ("borrador", False)],
)
def test_consulta_interna_devuelve_estado_de_publicacion(
    catalogo,
    estado,
    publicado
):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 12, "2026-12-31T20:00:00", estado)

    respuesta = client.get(
        "/interno/eventos/12/publicacion",
        headers={"Authorization": f"Bearer {token('cliente')}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "evento_id": 12,
        "publicado": publicado,
    }


def test_consulta_interna_devuelve_404_si_evento_no_existe(catalogo):
    client, _, _ = catalogo

    respuesta = client.get(
        "/interno/eventos/404/publicacion",
        headers={"Authorization": f"Bearer {token('cliente')}"},
    )

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "Evento no encontrado"


@pytest.mark.parametrize(
    ("headers", "status_code"),
    [
        ({}, 401),
        ({"Authorization": "Bearer invalid-token"}, 401),
    ],
)
def test_consulta_interna_rechaza_solicitudes_no_autenticadas(
    catalogo,
    headers,
    status_code
):
    client, _, _ = catalogo

    respuesta = client.get(
        "/interno/eventos/12/publicacion",
        headers=headers,
    )

    assert respuesta.status_code == status_code


def test_consulta_interna_rechaza_roles_distintos_de_cliente(catalogo):
    client, _, _ = catalogo

    respuesta = client.get(
        "/interno/eventos/12/publicacion",
        headers={"Authorization": f"Bearer {token('event_owner')}"},
    )

    assert respuesta.status_code == 403


def test_crear_evento_guarda_borrador_con_el_organizador(catalogo):
    client, session_factory, _ = catalogo

    respuesta = client.post(
        "/eventos",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=41)}"
        },
        json={
            "nombre": "Nuevo evento",
            "descripcion": "Descripción",
            "fecha": "2027-01-01T20:00:00",
            "lugar": "Teatro",
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["estado"] == "borrador"
    models = importlib.import_module("catalogo.models")
    with session_factory() as session:
        evento = session.get(models.Evento, respuesta.json()["id"])
        assert evento.organizador_id == 41
        assert evento.estado == "borrador"


def test_administrador_puede_crear_evento(catalogo):
    client, session_factory, _ = catalogo
    respuesta = client.post(
        "/eventos",
        headers={
            "Authorization": f"Bearer {token('administrador', usuario_id=91)}"
        },
        json={
            "nombre": "Evento administrativo",
            "descripcion": "Descripción",
            "fecha": "2027-01-01T20:00:00",
            "lugar": "Teatro",
        },
    )

    assert respuesta.status_code == 201
    models = importlib.import_module("catalogo.models")
    with session_factory() as session:
        evento = session.get(models.Evento, respuesta.json()["id"])
        assert evento.organizador_id == 91
        assert evento.estado == "borrador"


def test_admin_lista_y_actualiza_eventos_sin_autorizar_a_otros_roles(
    catalogo,
):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 31, "2027-01-01T20:00:00", "borrador")
    crear_evento(session_factory, 32, "2027-02-01T20:00:00", "publicado")
    admin_headers = {
        "Authorization": f"Bearer {token('administrador', usuario_id=91)}"
    }
    owner_headers = {
        "Authorization": f"Bearer {token('event_owner', usuario_id=17)}"
    }

    denegada = client.get(
        "/administrador/eventos",
        headers=owner_headers,
    )
    listado = client.get(
        "/administrador/eventos",
        headers=admin_headers,
    )
    actualizacion = client.patch(
        "/administrador/eventos/31",
        headers=admin_headers,
        json={
            "nombre": "Nombre actualizado",
            "fecha": "2027-03-01T20:00:00",
        },
    )
    cambio_no_autorizado = client.patch(
        "/administrador/eventos/31",
        headers=owner_headers,
        json={"nombre": "No debe persistir"},
    )

    assert denegada.status_code == 403
    assert listado.status_code == 200
    assert listado.json()["total"] == 2
    assert {evento["estado"] for evento in listado.json()["eventos"]} == {
        "borrador",
        "publicado",
    }
    assert actualizacion.status_code == 200
    assert actualizacion.json()["nombre"] == "Nombre actualizado"
    assert cambio_no_autorizado.status_code == 403
    with session_factory() as session:
        evento = session.get(
            importlib.import_module("catalogo.models").Evento,
            31,
        )
        assert evento.nombre == "Nombre actualizado"


def test_publicar_confirma_inventario_y_cambia_estado(catalogo, monkeypatch):
    client, session_factory, app_module = catalogo
    crear_evento(session_factory, 23, "2027-01-01T20:00:00", "borrador")
    confirmaciones = []

    def confirmar(evento_id, jwt):
        confirmaciones.append((evento_id, jwt))

    monkeypatch.setattr(
        app_module,
        "confirmar_inventario_disponible",
        confirmar,
    )
    jwt = token("event_owner", usuario_id=17)

    respuesta = client.patch(
        "/eventos/23/publicar",
        headers={"Authorization": f"Bearer {jwt}"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "publicado"
    assert confirmaciones == [(23, jwt)]
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            23,
        ).estado == "publicado"


def test_publicar_rechaza_evento_de_otro_organizador_sin_consultar_ventas(
    catalogo,
    monkeypatch,
):
    client, session_factory, app_module = catalogo
    crear_evento(session_factory, 24, "2027-01-01T20:00:00", "borrador")
    monkeypatch.setattr(
        app_module,
        "confirmar_inventario_disponible",
        lambda *_: pytest.fail("No debe consultar Ventas para otro dueño"),
    )

    respuesta = client.patch(
        "/eventos/24/publicar",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=99)}"
        },
    )

    assert respuesta.status_code == 403
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            24,
        ).estado == "borrador"


def test_administrador_puede_publicar_borrador_de_otro_organizador(
    catalogo,
    monkeypatch,
):
    client, session_factory, app_module = catalogo
    crear_evento(session_factory, 29, "2027-01-01T20:00:00", "borrador")
    monkeypatch.setattr(
        app_module,
        "confirmar_inventario_disponible",
        lambda *_: None,
    )

    respuesta = client.patch(
        "/eventos/29/publicar",
        headers={
            "Authorization": f"Bearer {token('administrador', usuario_id=99)}"
        },
    )

    assert respuesta.status_code == 200
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            29,
        ).estado == "publicado"


def test_gestion_de_borrador_verifica_propietario_y_administrador(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 30, "2027-01-01T20:00:00", "borrador")

    propietario = client.get(
        "/interno/eventos/30/gestion",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=17)}"
        },
    )
    ajeno = client.get(
        "/interno/eventos/30/gestion",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=99)}"
        },
    )
    administrador = client.get(
        "/interno/eventos/30/gestion",
        headers={
            "Authorization": f"Bearer {token('administrador', usuario_id=99)}"
        },
    )

    assert propietario.status_code == 204
    assert ajeno.status_code == 403
    assert administrador.status_code == 204


@pytest.mark.parametrize(
    ("error_name", "status_code"),
    [
        ("InventarioNoDisponibleError", 409),
        ("VentasTimeoutError", 504),
        ("VentasUnavailableError", 503),
    ],
)
def test_publicacion_fallida_conserva_el_borrador(
    catalogo,
    monkeypatch,
    error_name,
    status_code,
):
    client, session_factory, app_module = catalogo
    crear_evento(session_factory, 25, "2027-01-01T20:00:00", "borrador")
    error_type = getattr(
        importlib.import_module("catalogo.ventas_client"),
        error_name,
    )

    def confirmar(*_):
        raise error_type("fallo de Ventas")

    monkeypatch.setattr(
        app_module,
        "confirmar_inventario_disponible",
        confirmar,
    )

    respuesta = client.patch(
        "/eventos/25/publicar",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=17)}"
        },
    )

    assert respuesta.status_code == status_code
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            25,
        ).estado == "borrador"


def test_compensacion_solo_elimina_borrador_del_mismo_organizador(catalogo):
    client, session_factory, _ = catalogo
    crear_evento(session_factory, 26, "2027-01-01T20:00:00", "borrador")

    no_propio = client.delete(
        "/interno/eventos/26/borrador",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=99)}"
        },
    )
    propio = client.delete(
        "/interno/eventos/26/borrador",
        headers={
            "Authorization": f"Bearer {token('event_owner', usuario_id=17)}"
        },
    )

    assert no_propio.status_code == 404
    assert propio.status_code == 204
    with session_factory() as session:
        assert session.get(
            importlib.import_module("catalogo.models").Evento,
            26,
        ) is None


def test_catalogo_client_confirma_inventario_en_ventas(monkeypatch):
    ventas_client = importlib.import_module("catalogo.ventas_client")
    monkeypatch.setattr(ventas_client, "VENTAS_URL", "http://ventas.test")
    solicitudes = []

    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"evento_id": 27, "disponible": True}

    class Client:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def get(self, url, headers):
            solicitudes.append((url, headers))
            return Response()

    monkeypatch.setattr(ventas_client.httpx, "Client", Client)

    ventas_client.confirmar_inventario_disponible(27, "jwt-de-prueba")

    assert solicitudes == [
        (
            "http://ventas.test/interno/eventos/27/inventario/disponible",
            {"Authorization": "Bearer jwt-de-prueba"},
        )
    ]


def test_catalogo_client_distingue_timeout_al_confirmar_inventario(
    monkeypatch,
):
    ventas_client = importlib.import_module("catalogo.ventas_client")

    class Client:
        def __init__(self, timeout):
            assert timeout == 5.0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            _ = args
            return False

        def get(self, url, headers):
            assert url.endswith("/interno/eventos/28/inventario/disponible")
            assert headers["Authorization"] == "Bearer jwt-de-prueba"
            raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(ventas_client.httpx, "Client", Client)

    with pytest.raises(ventas_client.VentasTimeoutError):
        ventas_client.confirmar_inventario_disponible(28, "jwt-de-prueba")
