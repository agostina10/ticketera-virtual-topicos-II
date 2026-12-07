"""Motor interno de recomendaciones compuesto por el API Gateway.

No persiste preferencias ni accede a bases de Catálogo o Ventas. Sus datos se
obtienen exclusivamente mediante los contratos HTTP públicos ya existentes.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import HTTPException


HTTP_TIMEOUT_SECONDS = 5.0


@dataclass(frozen=True)
class Preferencias:
    categorias: Counter[str]
    ciudades: Counter[str]


@dataclass(frozen=True)
class Recomendacion:
    evento: dict[str, Any]
    motivo: str


def normalizar_texto(valor: Any) -> str:
    """Normaliza valores textuales para comparar categorías y ciudades."""
    return " ".join(str(valor or "").strip().casefold().split())


def _fecha_evento(valor: Any) -> datetime | None:
    if not isinstance(valor, str) or not valor.strip():
        return None
    try:
        fecha = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if fecha.tzinfo is None:
        return fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(timezone.utc)


def inferir_preferencias(
    compras: list[dict[str, Any]],
    eventos_publicados: list[dict[str, Any]],
) -> Preferencias:
    """Infiera categorías y ciudades desde compras vinculables al catálogo actual."""
    eventos_por_id = {
        evento["id"]: evento
        for evento in eventos_publicados
        if isinstance(evento, dict) and type(evento.get("id")) is int
    }
    categorias: Counter[str] = Counter()
    ciudades: Counter[str] = Counter()

    for compra in compras:
        if not isinstance(compra, dict) or type(compra.get("evento_id")) is not int:
            continue
        evento = eventos_por_id.get(compra["evento_id"])
        if evento is None:
            continue
        categoria = normalizar_texto(evento.get("categoria"))
        ciudad = normalizar_texto(evento.get("ciudad"))
        if categoria:
            categorias[categoria] += 1
        if ciudad:
            ciudades[ciudad] += 1

    return Preferencias(categorias=categorias, ciudades=ciudades)


def es_elegible(
    evento: dict[str, Any],
    eventos_comprados: set[int],
    disponibilidad: dict[str, bool],
    ahora: datetime,
) -> bool:
    """Determina si un evento puede recomendarse sin asumir disponibilidad."""
    evento_id = evento.get("id")
    fecha = _fecha_evento(evento.get("fecha"))
    if type(evento_id) is not int or fecha is None:
        return False
    if evento.get("estado") not in (None, "publicado"):
        return False
    if evento_id in eventos_comprados or fecha <= ahora:
        return False
    return disponibilidad.get(str(evento_id)) is True


def _motivo(evento: dict[str, Any], preferencias: Preferencias) -> tuple[int, str]:
    categoria = normalizar_texto(evento.get("categoria"))
    ciudad = normalizar_texto(evento.get("ciudad"))
    coincide_categoria = bool(categoria and categoria in preferencias.categorias)
    coincide_ciudad = bool(ciudad and ciudad in preferencias.ciudades)
    puntaje = int(coincide_categoria) + int(coincide_ciudad)
    if coincide_categoria and coincide_ciudad:
        return puntaje, "Coincide con categorías y ciudades de tus compras anteriores"
    if coincide_categoria:
        return puntaje, "Coincide con categorías de tus compras anteriores"
    if coincide_ciudad:
        return puntaje, "Coincide con ciudades de tus compras anteriores"
    return puntaje, "Evento próximo disponible"


def rankear_recomendaciones(
    eventos_publicados: list[dict[str, Any]],
    compras: list[dict[str, Any]],
    disponibilidad: dict[str, bool],
    ahora: datetime | None = None,
) -> list[Recomendacion]:
    """Filtra y ordena recomendaciones de modo estable, sin I/O ni estado global."""
    ahora = ahora or datetime.now(timezone.utc)
    if ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=timezone.utc)
    else:
        ahora = ahora.astimezone(timezone.utc)

    preferencias = inferir_preferencias(compras, eventos_publicados)
    eventos_comprados = {
        compra["evento_id"]
        for compra in compras
        if isinstance(compra, dict) and type(compra.get("evento_id")) is int
    }
    candidatas: list[tuple[int, datetime, int, dict[str, Any], str]] = []

    for evento in eventos_publicados:
        if not isinstance(evento, dict):
            continue
        if not es_elegible(evento, eventos_comprados, disponibilidad, ahora):
            continue
        fecha = _fecha_evento(evento["fecha"])
        puntaje, motivo = _motivo(evento, preferencias)
        candidatas.append((-puntaje, fecha, evento["id"], dict(evento), motivo))

    candidatas.sort(key=lambda candidata: candidata[:3])
    return [
        Recomendacion(evento=evento, motivo=motivo)
        for _, _, _, evento, motivo in candidatas
    ]


def _json_objeto(respuesta: httpx.Response, servicio: str) -> dict[str, Any]:
    try:
        contenido = respuesta.json()
    except ValueError as error:
        raise HTTPException(
            status_code=503,
            detail=f"El servicio de {servicio} devolvió una respuesta inválida",
        ) from error
    if not isinstance(contenido, dict):
        raise HTTPException(
            status_code=503,
            detail=f"El servicio de {servicio} devolvió una respuesta inválida",
        )
    return contenido


def _consultar(
    cliente: httpx.Client,
    url: str,
    servicio: str,
    *,
    token: str | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    try:
        respuesta = cliente.get(
            url,
            headers={"Authorization": f"Bearer {token}"} if token else None,
            params=params,
        )
    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=504,
            detail=f"El servicio de {servicio} tardó demasiado en responder",
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=503,
            detail=f"El servicio de {servicio} no está disponible",
        ) from error

    if respuesta.status_code >= 500:
        raise HTTPException(
            status_code=504 if respuesta.status_code == 504 else 503,
            detail=f"El servicio de {servicio} no está disponible",
        )
    if respuesta.status_code != 200:
        raise HTTPException(
            status_code=503,
            detail=f"El servicio de {servicio} no confirmó la consulta",
        )
    return _json_objeto(respuesta, servicio)


def consultar_catalogo_publicado(catalogo_url: str) -> list[dict[str, Any]]:
    with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS) as cliente:
        contenido = _consultar(cliente, f"{catalogo_url.rstrip('/')}/eventos", "Catálogo")
    eventos = contenido.get("eventos")
    if not isinstance(eventos, list) or not all(isinstance(evento, dict) for evento in eventos):
        raise HTTPException(503, "El servicio de Catálogo devolvió eventos inválidos")
    return eventos


def consultar_historial_propio(ventas_url: str, token: str) -> list[dict[str, Any]]:
    with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS) as cliente:
        contenido = _consultar(
            cliente,
            f"{ventas_url.rstrip('/')}/compras/mias",
            "Ventas",
            token=token,
        )
    compras = contenido.get("compras")
    if not isinstance(compras, list) or not all(isinstance(compra, dict) for compra in compras):
        raise HTTPException(503, "El servicio de Ventas devolvió un historial inválido")
    return compras


def consultar_disponibilidad_consolidada(
    ventas_url: str,
    evento_ids: list[int],
) -> dict[str, bool]:
    if not evento_ids:
        return {}
    with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS) as cliente:
        contenido = _consultar(
            cliente,
            f"{ventas_url.rstrip('/')}/eventos/disponibilidad",
            "Ventas",
            params={"ids": evento_ids},
        )
    disponibilidad = contenido.get("disponibilidad")
    if not isinstance(disponibilidad, dict):
        raise HTTPException(503, "El servicio de Ventas devolvió disponibilidad inválida")
    if any(type(disponibilidad.get(str(evento_id))) is not bool for evento_id in evento_ids):
        raise HTTPException(503, "Ventas no devolvió la disponibilidad de todos los eventos")
    return disponibilidad


def recomponer_recomendaciones(
    catalogo_url: str,
    ventas_url: str,
    token: str,
    ahora: datetime | None = None,
) -> list[Recomendacion]:
    """Consulta los propietarios HTTP y recompone recomendaciones sin caché."""
    eventos = consultar_catalogo_publicado(catalogo_url)
    compras = consultar_historial_propio(ventas_url, token)
    ids = [evento["id"] for evento in eventos if type(evento.get("id")) is int]
    disponibilidad = consultar_disponibilidad_consolidada(ventas_url, ids)
    return rankear_recomendaciones(eventos, compras, disponibilidad, ahora)