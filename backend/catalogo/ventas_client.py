import os

import httpx


VENTAS_URL = os.getenv(
    "VENTAS_URL",
    "http://127.0.0.1:8003",
).rstrip("/")


class VentasTimeoutError(Exception):
    pass


class VentasUnavailableError(Exception):
    pass


class InventarioNoDisponibleError(Exception):
    pass


def confirmar_inventario_disponible(evento_id: int, token: str) -> None:
    url = (
        f"{VENTAS_URL}/interno/eventos/{evento_id}/inventario/disponible"
    )

    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
            )
    except httpx.TimeoutException as error:
        raise VentasTimeoutError(
            "El servicio de Ventas tardó demasiado en responder"
        ) from error
    except httpx.RequestError as error:
        raise VentasUnavailableError(
            "El servicio de Ventas no está disponible"
        ) from error

    if respuesta.status_code != 200:
        if respuesta.status_code == 504:
            raise VentasTimeoutError(
                "El servicio de Ventas tardó demasiado en responder"
            )
        raise VentasUnavailableError(
            "El servicio de Ventas no pudo confirmar el inventario"
        )

    try:
        datos = respuesta.json()
    except ValueError as error:
        raise VentasUnavailableError(
            "El servicio de Ventas devolvió una respuesta inválida"
        ) from error

    if (
        not isinstance(datos, dict)
        or datos.get("evento_id") != evento_id
        or type(datos.get("disponible")) is not bool
    ):
        raise VentasUnavailableError(
            "El servicio de Ventas devolvió una respuesta inválida"
        )

    if not datos["disponible"]:
        raise InventarioNoDisponibleError(
            "El evento no tiene inventario disponible"
        )
