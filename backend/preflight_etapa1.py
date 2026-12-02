from pathlib import Path
from datetime import datetime

from catalogo.seed_eventos import EVENTOS


CIUDADES = {"CABA", "La Plata", "Mar del Plata", "Córdoba", "Villa Carlos Paz"}
CATEGORIAS = {
    "Música",
    "Música en vivo",
    "Teatro",
    "Comedia",
    "Jazz",
    "Rock",
    "Festivales",
    "Tango",
}
IMAGENES = Path(__file__).resolve().parent.parent / "mockups" / "imagenes"
AFICHES_ESPERADOS = {
    "Acordes de ciudad": ("CABA", "Música", "2027-06-06"),
    "El misterio del telón": ("CABA", "Teatro", "2027-05-23"),
    "Historias de familia": ("La Plata", "Comedia", "2027-03-06"),
    "Jazz bajo las estrellas": ("La Plata", "Jazz", "2027-02-24"),
    "Melodías frente al mar": ("Mar del Plata", "Música", "2027-03-20"),
    "El último acto": ("Mar del Plata", "Teatro", "2027-03-27"),
    "Rock en las sierras": ("Córdoba", "Rock", "2027-04-10"),
    "Una noche de enredos": ("Villa Carlos Paz", "Comedia", "2027-05-02"),
    "Noches de folklore": ("Córdoba", "Música", "2027-04-24"),
    "Risas sin control": ("Villa Carlos Paz", "Comedia", "2027-05-09"),
    "Ritmos de verano": ("Villa Carlos Paz", "Música", "2027-05-16"),
    "Secretos del escenario": ("Córdoba", "Teatro", "2027-04-17"),
    "Sinfonía de medianoche": ("La Plata", "Música", "2027-03-13"),
    "Tango entre luces": ("CABA", "Tango", "2027-05-30"),
    "Verano a puro rock": ("Mar del Plata", "Rock", "2027-04-03"),
}
AFICHES_NUEVOS = {
    "Ritmos de Buenos Aires": (
        "CABA", "Música en vivo", "2027-03-20", "ritmos-de-buenos-aires.png"
    ),
    "Jazz en la ciudad": (
        "CABA", "Jazz", "2027-03-27", "jazz-en-la-ciudad.png"
    ),
    "Rock urbano": (
        "CABA", "Rock", "2027-04-03", "rock-urbano.png"
    ),
    "Festival de las luces": (
        "CABA", "Festivales", "2027-04-10", "festival-de-las-luces.png"
    ),
    "Entre acordes": (
        "La Plata", "Música en vivo", "2027-04-17", "entre-acordes.png"
    ),
    "Noches de jazz": (
        "La Plata", "Jazz", "2027-04-24", "noches-de-jazz.png"
    ),
    "Rock bajo el cielo": (
        "La Plata", "Rock", "2027-05-01", "rock-bajo-el-cielo.png"
    ),
    "Festival de primavera": (
        "La Plata", "Festivales", "2027-05-08", "festival-de-primavera.png"
    ),
    "Melodías serranas": (
        "Córdoba", "Música en vivo", "2027-05-15", "melodias-serranas.png"
    ),
    "Jazz entre montañas": (
        "Córdoba", "Jazz", "2027-05-22", "jazz-entre-montanas.png"
    ),
    "Ecos del rock": (
        "Córdoba", "Rock", "2027-05-29", "ecos-del-rock.png"
    ),
    "Festival de las sierras": (
        "Córdoba", "Festivales", "2027-06-05", "festival-de-las-sierras.png"
    ),
    "Canciones frente al mar": (
        "Mar del Plata",
        "Música en vivo",
        "2027-06-12",
        "canciones-frente-al-mar.png",
    ),
    "Jazz al atardecer": (
        "Mar del Plata", "Jazz", "2027-06-19", "jazz-al-atardecer.png"
    ),
    "Rock en la costa": (
        "Mar del Plata", "Rock", "2027-06-26", "rock-en-la-costa.png"
    ),
    "Festival del mar": (
        "Mar del Plata", "Festivales", "2027-07-03", "festival-del-mar.png"
    ),
    "Una noche de canciones": (
        "Villa Carlos Paz",
        "Música en vivo",
        "2027-07-10",
        "una-noche-de-canciones.png",
    ),
    "Jazz junto al lago": (
        "Villa Carlos Paz", "Jazz", "2027-07-17", "jazz-junto-al-lago.png"
    ),
    "Guitarras en vivo": (
        "Villa Carlos Paz", "Rock", "2027-07-24", "guitarras-en-vivo.png"
    ),
    "Festival de verano": (
        "Villa Carlos Paz",
        "Festivales",
        "2027-07-31",
        "festival-de-verano.png",
    ),
}


def ejecutar():
    errores = []
    nombres = set()

    if len(EVENTOS) != 35:
        errores.append(f"Se esperaban 35 eventos y se encontraron {len(EVENTOS)}")

    for evento in EVENTOS:
        nombre = evento["nombre"]
        if nombre in nombres:
            errores.append(f"Nombre duplicado: {nombre}")
        nombres.add(nombre)

        if evento["ciudad"] not in CIUDADES:
            errores.append(f"Ciudad inválida: {nombre} -> {evento['ciudad']}")
        if evento["categoria"] not in CATEGORIAS:
            errores.append(f"Categoría inválida: {nombre} -> {evento['categoria']}")
        esperado = AFICHES_ESPERADOS.get(nombre)
        if esperado is None:
            esperado = AFICHES_NUEVOS.get(nombre)
        if esperado is None:
            errores.append(f"Evento sin afiche esperado: {nombre}")
        else:
            fecha = datetime.fromisoformat(evento["fecha"]).date().isoformat()
            actual = (evento["ciudad"], evento["categoria"], fecha)
            if actual != esperado[:3]:
                errores.append(
                    f"Metadatos no coinciden con el afiche: {nombre} -> {actual}"
                )
            if len(esperado) == 4 and Path(evento["imagen"]).name != esperado[3]:
                errores.append(f"Imagen no coincide con el afiche: {nombre}")
        if not 150 <= float(evento["precio"]) <= 500:
            errores.append(f"Precio fuera de rango: {nombre} -> {evento['precio']}")

        archivo = IMAGENES / Path(evento["imagen"]).name
        if not archivo.exists():
            errores.append(f"Falta afiche: {archivo}")

    if set(nombres) != set(AFICHES_ESPERADOS) | set(AFICHES_NUEVOS):
        errores.append("Los 35 títulos del seed no coinciden exactamente con los afiches")

    print("Preflight Etapa I")
    print(f"Eventos: {len(EVENTOS)}")
    print("Ciudades: " + ", ".join(sorted({e['ciudad'] for e in EVENTOS})))
    print("Categorías: " + ", ".join(sorted({e['categoria'] for e in EVENTOS})))
    print("Precios: " + ", ".join(str(e["precio"]) for e in EVENTOS))
    if errores:
        print("Errores:")
        for error in errores:
            print("- " + error)
        return 1

    print("Resultado: todos los datos y afiches pasan la prevalidación.")
    return 0


if __name__ == "__main__":
    raise SystemExit(ejecutar())
