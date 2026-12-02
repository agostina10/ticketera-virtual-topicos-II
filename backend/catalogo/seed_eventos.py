from sqlalchemy import select

from app.eventos import ZonaCapacidad

from .models import Evento

SessionLocal = None

EVENTOS = [
    {"nombre": "Acordes de ciudad", "ciudad": "CABA", "categoria": "Música", "fecha": "2027-06-06T20:30:00", "lugar": "Centro Cultural Kirchner", "precio": 380, "imagen": "imagenes/acordes-de-ciudad.png", "modalidad": "numerada"},
    {"nombre": "El misterio del telón", "ciudad": "CABA", "categoria": "Teatro", "fecha": "2027-05-23T21:00:00", "lugar": "Teatro San Martín", "precio": 420, "imagen": "imagenes/el-misterio-del-telon.png", "modalidad": "numerada"},
    {"nombre": "Historias de familia", "ciudad": "La Plata", "categoria": "Comedia", "fecha": "2027-03-06T20:00:00", "lugar": "Teatro Argentino", "precio": 320, "imagen": "imagenes/historias-de-familia.png", "modalidad": "general"},
    {"nombre": "Jazz bajo las estrellas", "ciudad": "La Plata", "categoria": "Jazz", "fecha": "2027-02-24T21:00:00", "lugar": "Anfiteatro Plaza Moreno", "precio": 390, "imagen": "imagenes/jazz-bajo-las-estrellas.png", "modalidad": "numerada"},
    {"nombre": "Melodías frente al mar", "ciudad": "Mar del Plata", "categoria": "Música", "fecha": "2027-03-20T19:30:00", "lugar": "Parque de los Niños", "precio": 360, "imagen": "imagenes/melodias-frente-al-mar.png", "modalidad": "general"},
    {"nombre": "El último acto", "ciudad": "Mar del Plata", "categoria": "Teatro", "fecha": "2027-03-27T21:00:00", "lugar": "Teatro Colón", "precio": 300, "imagen": "imagenes/el-ultimo-acto.png", "modalidad": "numerada"},
    {"nombre": "Rock en las sierras", "ciudad": "Córdoba", "categoria": "Rock", "fecha": "2027-04-10T20:30:00", "lugar": "Anfiteatro Ferreyra", "precio": 450, "imagen": "imagenes/rock-en-las-sierras.png", "modalidad": "general"},
    {"nombre": "Una noche de enredos", "ciudad": "Villa Carlos Paz", "categoria": "Comedia", "fecha": "2027-05-02T21:30:00", "lugar": "Teatro del Lago", "precio": 280, "imagen": "imagenes/una-noche-de-enredos.png", "modalidad": "numerada"},
    {"nombre": "Noches de folklore", "ciudad": "Córdoba", "categoria": "Música", "fecha": "2027-04-24T20:00:00", "lugar": "Museo Nacional Estancia Jesuítica", "precio": 250, "imagen": "imagenes/noches-de-folklore.png", "modalidad": "general"},
    {"nombre": "Risas sin control", "ciudad": "Villa Carlos Paz", "categoria": "Comedia", "fecha": "2027-05-09T22:00:00", "lugar": "Teatro Coral", "precio": 330, "imagen": "imagenes/risas-sin-control.png", "modalidad": "numerada"},
    {"nombre": "Ritmos de verano", "ciudad": "Villa Carlos Paz", "categoria": "Música", "fecha": "2027-05-16T21:00:00", "lugar": "Complejo del Centro", "precio": 400, "imagen": "imagenes/ritmos-de-verano.png", "modalidad": "general"},
    {"nombre": "Secretos del escenario", "ciudad": "Córdoba", "categoria": "Teatro", "fecha": "2027-04-17T20:30:00", "lugar": "Teatro Rivera Indarte", "precio": 290, "imagen": "imagenes/secretos-del-escenario.png", "modalidad": "numerada"},
    {"nombre": "Sinfonía de medianoche", "ciudad": "La Plata", "categoria": "Música", "fecha": "2027-03-13T23:00:00", "lugar": "Auditorio del Bosque", "precio": 350, "imagen": "imagenes/sinfonia-de-medianoche.png", "modalidad": "numerada"},
    {"nombre": "Tango entre luces", "ciudad": "CABA", "categoria": "Tango", "fecha": "2027-05-30T20:30:00", "lugar": "Casa de la Música", "precio": 410, "imagen": "imagenes/tango-entre-luces.png", "modalidad": "numerada"},
    {"nombre": "Verano a puro rock", "ciudad": "Mar del Plata", "categoria": "Rock", "fecha": "2027-04-03T21:00:00", "lugar": "Espacio Polideportivo", "precio": 470, "imagen": "imagenes/verano-a-puro-rock.png", "modalidad": "general"},
    {
        "nombre": "Ritmos de Buenos Aires",
        "ciudad": "CABA",
        "categoria": "Música en vivo",
        "fecha": "2027-03-20T20:30:00",
        "lugar": "Centro Cultural Kirchner",
        "precio": 390,
        "imagen": "imagenes/ritmos-de-buenos-aires.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Jazz en la ciudad",
        "ciudad": "CABA",
        "categoria": "Jazz",
        "fecha": "2027-03-27T21:00:00",
        "lugar": "Bebop Club",
        "precio": 350,
        "imagen": "imagenes/jazz-en-la-ciudad.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Rock urbano",
        "ciudad": "CABA",
        "categoria": "Rock",
        "fecha": "2027-04-03T20:30:00",
        "lugar": "Teatro Vorterix",
        "precio": 450,
        "imagen": "imagenes/rock-urbano.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Festival de las luces",
        "ciudad": "CABA",
        "categoria": "Festivales",
        "fecha": "2027-04-10T18:00:00",
        "lugar": "Parque de la Ciudad",
        "precio": 480,
        "imagen": "imagenes/festival-de-las-luces.png",
        "modalidad": "general",
    },
    {
        "nombre": "Entre acordes",
        "ciudad": "La Plata",
        "categoria": "Música en vivo",
        "fecha": "2027-04-17T20:30:00",
        "lugar": "Teatro Argentino",
        "precio": 320,
        "imagen": "imagenes/entre-acordes.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Noches de jazz",
        "ciudad": "La Plata",
        "categoria": "Jazz",
        "fecha": "2027-04-24T21:00:00",
        "lugar": "Jazz Club La Plata",
        "precio": 280,
        "imagen": "imagenes/noches-de-jazz.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Rock bajo el cielo",
        "ciudad": "La Plata",
        "categoria": "Rock",
        "fecha": "2027-05-01T20:30:00",
        "lugar": "Plaza Moreno",
        "precio": 420,
        "imagen": "imagenes/rock-bajo-el-cielo.png",
        "modalidad": "general",
    },
    {
        "nombre": "Festival de primavera",
        "ciudad": "La Plata",
        "categoria": "Festivales",
        "fecha": "2027-05-08T18:00:00",
        "lugar": "Pasaje Dardo Rocha",
        "precio": 350,
        "imagen": "imagenes/festival-de-primavera.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Melodías serranas",
        "ciudad": "Córdoba",
        "categoria": "Música en vivo",
        "fecha": "2027-05-15T20:30:00",
        "lugar": "Plaza de la Música",
        "precio": 300,
        "imagen": "imagenes/melodias-serranas.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Jazz entre montañas",
        "ciudad": "Córdoba",
        "categoria": "Jazz",
        "fecha": "2027-05-22T21:00:00",
        "lugar": "Teatro del Libertador",
        "precio": 380,
        "imagen": "imagenes/jazz-entre-montanas.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Ecos del rock",
        "ciudad": "Córdoba",
        "categoria": "Rock",
        "fecha": "2027-05-29T20:30:00",
        "lugar": "Quality Espacio",
        "precio": 450,
        "imagen": "imagenes/ecos-del-rock.png",
        "modalidad": "general",
    },
    {
        "nombre": "Festival de las sierras",
        "ciudad": "Córdoba",
        "categoria": "Festivales",
        "fecha": "2027-06-05T18:00:00",
        "lugar": "Parque Sarmiento",
        "precio": 490,
        "imagen": "imagenes/festival-de-las-sierras.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Canciones frente al mar",
        "ciudad": "Mar del Plata",
        "categoria": "Música en vivo",
        "fecha": "2027-06-12T20:30:00",
        "lugar": "Teatro Auditorium",
        "precio": 350,
        "imagen": "imagenes/canciones-frente-al-mar.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Jazz al atardecer",
        "ciudad": "Mar del Plata",
        "categoria": "Jazz",
        "fecha": "2027-06-19T21:00:00",
        "lugar": "Club TRI",
        "precio": 320,
        "imagen": "imagenes/jazz-al-atardecer.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Rock en la costa",
        "ciudad": "Mar del Plata",
        "categoria": "Rock",
        "fecha": "2027-06-26T20:30:00",
        "lugar": "MUTE",
        "precio": 430,
        "imagen": "imagenes/rock-en-la-costa.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Festival del mar",
        "ciudad": "Mar del Plata",
        "categoria": "Festivales",
        "fecha": "2027-07-03T18:00:00",
        "lugar": "Parque Camet",
        "precio": 500,
        "imagen": "imagenes/festival-del-mar.png",
        "modalidad": "general",
    },
    {
        "nombre": "Una noche de canciones",
        "ciudad": "Villa Carlos Paz",
        "categoria": "Música en vivo",
        "fecha": "2027-07-10T20:30:00",
        "lugar": "Teatro Luxor",
        "precio": 250,
        "imagen": "imagenes/una-noche-de-canciones.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Jazz junto al lago",
        "ciudad": "Villa Carlos Paz",
        "categoria": "Jazz",
        "fecha": "2027-07-17T21:00:00",
        "lugar": "Anfiteatro Municipal",
        "precio": 290,
        "imagen": "imagenes/jazz-junto-al-lago.png",
        "modalidad": "general",
    },
    {
        "nombre": "Guitarras en vivo",
        "ciudad": "Villa Carlos Paz",
        "categoria": "Rock",
        "fecha": "2027-07-24T20:30:00",
        "lugar": "Teatro del Lago",
        "precio": 400,
        "imagen": "imagenes/guitarras-en-vivo.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
    {
        "nombre": "Festival de verano",
        "ciudad": "Villa Carlos Paz",
        "categoria": "Festivales",
        "fecha": "2027-07-31T18:00:00",
        "lugar": "Parque Temático",
        "precio": 450,
        "imagen": "imagenes/festival-de-verano.png",
        "modalidad": "numerada",
        "distribucion": "3x8",
    },
]


def _registrar_inventario(evento_id, asientos, zonas):
    from ventas.database import registrar_inventario_evento

    return registrar_inventario_evento(evento_id, asientos, zonas)


def _hay_inventario_disponible(evento_id):
    from ventas.database import consultar_inventario_disponible

    return consultar_inventario_disponible(evento_id)


def cargar_eventos():
    session_factory = SessionLocal
    if session_factory is None:
        from .database import SessionLocal as session_factory

    creados = 0
    conservados = 0
    inventarios = 0

    for datos in EVENTOS:
        capacidad = 24 if datos["modalidad"] == "numerada" else 100
        with session_factory.begin() as session:
            existente = session.execute(
                select(Evento).where(
                    Evento.nombre == datos["nombre"],
                    Evento.fecha == datos["fecha"],
                )
            ).scalars().first()
            if existente:
                conservados += 1
                evento = existente
            else:
                evento = Evento(
                    nombre=datos["nombre"],
                    descripcion=f"{datos['categoria']} en {datos['ciudad']}.",
                    fecha=datos["fecha"],
                    lugar=datos["lugar"],
                    organizador_id=1,
                    ciudad=datos["ciudad"],
                    categoria=datos["categoria"],
                    precio=datos["precio"],
                    imagen=datos["imagen"],
                    capacidad=capacidad,
                    modalidad=datos["modalidad"],
                    estado="borrador",
                )
                session.add(evento)
                session.flush()
                creados += 1

            evento.descripcion = f"{datos['categoria']} en {datos['ciudad']}."
            evento.lugar = datos["lugar"]
            evento.ciudad = datos["ciudad"]
            evento.categoria = datos["categoria"]
            evento.precio = datos["precio"]
            evento.imagen = datos["imagen"]
            evento.capacidad = capacidad
            evento.modalidad = datos["modalidad"]
            evento_id = evento.id

        if datos["modalidad"] == "numerada":
            asientos = [f"A{numero}" for numero in range(1, capacidad + 1)]
            zonas = []
        else:
            asientos = []
            zonas = [ZonaCapacidad(nombre="General", capacidad=capacidad)]

        _registrar_inventario(evento_id, asientos, zonas)
        inventarios += 1
        disponible = _hay_inventario_disponible(evento_id)

        if not disponible:
            if evento.estado == "borrador":
                raise RuntimeError(
                    f"El evento {datos['nombre']} no tiene inventario disponible."
                )
            continue

        if evento.estado == "borrador":
            with session_factory.begin() as session:
                evento = session.get(Evento, evento_id)
                if evento is not None and evento.estado == "borrador":
                    evento.estado = "publicado"

    return {
        "creados": creados,
        "conservados": conservados,
        "inventarios_preparados": inventarios,
    }


if __name__ == "__main__":
    print(cargar_eventos())
