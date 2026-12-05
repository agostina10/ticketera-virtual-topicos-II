import os
from pathlib import Path

import pytest
from dotenv import dotenv_values
from sqlalchemy.engine import make_url


BASE_DIR = Path(__file__).resolve().parents[1]
ENV_TEST = BASE_DIR / ".env.test"

BASES_PERMITIDAS = {
    "GATEWAY_DATABASE_URL": "ticketera_gateway_test",
    "CATALOGO_DATABASE_URL": "ticketera_catalogo_test",
    "VENTAS_DATABASE_URL": "ticketera_ventas_test",
}

if not ENV_TEST.is_file():
    raise pytest.UsageError("No existe el archivo .env.test")

config = dotenv_values(ENV_TEST)

for variable, base_esperada in BASES_PERMITIDAS.items():
    url = config.get(variable)

    if not url:
        raise pytest.UsageError(
            f"Falta configurar {variable} en .env.test"
        )

    if make_url(url).database != base_esperada:
        raise pytest.UsageError(
            f"Base de datos no permitida para pruebas: {variable}"
        )

for variable, valor in config.items():
    if valor is not None:
        os.environ[variable] = valor

os.environ["DATABASE_URL"] = os.environ["VENTAS_DATABASE_URL"]