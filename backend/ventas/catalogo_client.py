import os

import httpx


CATALOGO_URL = os.getenv(
    "CATALOGO_URL",
    "http://127.0.0.1:8002"
).rstrip("/")


class CatalogoTimeoutError(Exception):
    pass


class CatalogoUnavailableError(Exception):
    pass


class CatalogoForbiddenError(Exception):
    pass


def validar_evento_publicado(evento_id: int, token: str) -> None:
    url = (
        f"{CATALOGO_URL.rstrip('/')}/interno/"
        f"eventos/{evento_id}/publicacion"
    )

    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
            )
    except httpx.TimeoutException as error:
        raise CatalogoTimeoutError(
            "El servicio de Catálogo tardó demasiado en responder"
        ) from error
    except httpx.RequestError as error:
        raise CatalogoUnavailableError(
            "El servicio de Catálogo no está disponible"
        ) from error

    if respuesta.status_code == 404:
        raise LookupError("Evento no encontrado")

    if respuesta.status_code != 200:
        raise CatalogoUnavailableError(
            "El servicio de Catálogo devolvió un error"
        )

    try:
        datos = respuesta.json()
    except ValueError as error:
        raise CatalogoUnavailableError(
            "El servicio de Catálogo devolvió una respuesta inválida"
        ) from error

    if (
        not isinstance(datos, dict)
        or datos.get("evento_id") != evento_id
        or type(datos.get("publicado")) is not bool
    ):
        raise CatalogoUnavailableError(
            "El servicio de Catálogo devolvió una respuesta inválida"
        )

    if not datos["publicado"]:
        raise LookupError("El evento no está publicado")


def validar_evento_gestionable(evento_id: int, token: str) -> None:
    url = f"{CATALOGO_URL}/interno/eventos/{evento_id}/gestion"

    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
            )
    except httpx.TimeoutException as error:
        raise CatalogoTimeoutError(
            "El servicio de Catálogo tardó demasiado en responder"
        ) from error
    except httpx.RequestError as error:
        raise CatalogoUnavailableError(
            "El servicio de Catálogo no está disponible"
        ) from error

    if respuesta.status_code == 404:
        raise LookupError("El borrador del evento no está disponible")
    if respuesta.status_code == 403:
        raise CatalogoForbiddenError(
            "El evento pertenece a otro organizador"
        )
    if respuesta.status_code != 204:
        raise CatalogoUnavailableError(
            "El servicio de Catálogo no pudo autorizar la gestión del evento"
        )
