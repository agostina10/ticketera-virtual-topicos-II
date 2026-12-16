import os
from pathlib import Path
from dotenv import dotenv_values
from alembic.config import Config
from alembic import command
from sqlalchemy.engine import make_url

backend = Path(__file__).resolve().parent.parent / "backend"
variables = dotenv_values(backend / ".env")

servicios = {
    "gateway": "GATEWAY_DATABASE_URL",
    "catalogo": "CATALOGO_DATABASE_URL",
    "ventas": "VENTAS_DATABASE_URL",
}

for servicio, variable in servicios.items():
    url = variables.get(variable)

    if not url:
        raise RuntimeError(f"Falta configurar {variable}")

    conexion = make_url(url)

    if conexion.get_backend_name() != "postgresql":
        raise RuntimeError("Se requiere PostgreSQL")

    if conexion.database != f"ticketera_{servicio}":
        raise RuntimeError("Nombre de base de datos incorrecto")

    os.environ[variable] = url

for servicio in servicios:
    print(f"Aplicando migraciones de {servicio}...")
    config = Config(str(backend / servicio / "alembic.ini"))
    command.upgrade(config, "head")

print("Migraciones completadas correctamente.")