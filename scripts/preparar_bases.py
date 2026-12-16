from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

backend = Path(__file__).resolve().parent.parent / "backend"
variables = dotenv_values(backend / ".env")

servicios = {
    "GATEWAY_DATABASE_URL": "ticketera_gateway",
    "CATALOGO_DATABASE_URL": "ticketera_catalogo",
    "VENTAS_DATABASE_URL": "ticketera_ventas",
}

for variable, nombre in servicios.items():
    valor = variables.get(variable)

    if not valor:
        raise RuntimeError(f"Falta configurar {variable}")

    url = make_url(valor)

    if url.get_backend_name() != "postgresql":
        raise RuntimeError("Se requiere PostgreSQL")

    if url.database != nombre:
        raise RuntimeError(f"Base incorrecta: {nombre}")

    with psycopg.connect(
        host=url.host or "localhost",
        port=url.port or 5432,
        user=url.username,
        password=url.password,
        dbname="postgres",
        autocommit=True,
    ) as conexion:

        with conexion.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (nombre,),
            )

            if cursor.fetchone():
                print(f"Base existente: {nombre}")
            else:
                cursor.execute(
                    sql.SQL("CREATE DATABASE {}").format(
                        sql.Identifier(nombre)
                    )
                )
                print(f"Base creada: {nombre}")

print("Preparacion de bases completada.")