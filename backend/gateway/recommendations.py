"""Motor interno de recomendaciones compuesto por el API Gateway.

No persiste preferencias ni accede a bases de Catálogo o Ventas. Sus datos se
obtienen exclusivamente mediante los contratos HTTP públicos ya existentes.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
import logging
from time import perf_counter
from typing import Any

import httpx
from fastapi import HTTPException

from .recommendation_cache import (
    CATALOGO_TTL_SECONDS,
    RECOMENDACIONES_TTL_SECONDS,
    Cache,
    InMemoryCache,
    catalogo_cache_key,
    normalizar_limite,
    recommendations_cache_key,
    recommendations_cache_prefix,
)


HTTP_TIMEOUT_SECONDS = 5.0
try:
    from .fakeredis_cache import FakeRedisCache
    RECOMMENDATION_CACHE: Cache = FakeRedisCache()
    logging.getLogger("uvicorn.error").info("Cache provider: FakeRedis")
except ImportError:
    RECOMMENDATION_CACHE: Cache = InMemoryCache()
    logging.getLogger("uvicorn.error").warning("Cache provider: InMemoryCache")

_logger = logging.getLogger("uvicorn.error")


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

    for compra in compras_activas(compras):
        if type(compra.get("evento_id")) is not int:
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


def compras_activas(compras: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Conserva solo asignaciones vigentes para preferencias y exclusión."""
    return [
        compra
        for compra in compras
        if isinstance(compra, dict) and compra.get("activa") is True
    ]


def eventos_con_compras_activas(compras: list[dict[str, Any]]) -> set[int]:
    """Devuelve eventos con al menos una entrada vigente del cliente."""
    return {
        compra["evento_id"]
        for compra in compras_activas(compras)
        if type(compra.get("evento_id")) is int
    }


def es_elegible(
    evento: dict[str, Any],
    eventos_comprados: set[int],
    disponibilidad: dict[str, int | bool],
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
    cantidad = disponibilidad.get(str(evento_id))
    if type(cantidad) is int:
        return cantidad > 0
    return cantidad is True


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
    disponibilidad: dict[str, int | bool],
    ahora: datetime | None = None,
) -> list[Recomendacion]:
    """Filtra y ordena recomendaciones de modo estable, sin I/O ni estado global."""
    ahora = ahora or datetime.now(timezone.utc)
    if ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=timezone.utc)
    else:
        ahora = ahora.astimezone(timezone.utc) 

    preferencias = inferir_preferencias(compras, eventos_publicados)

    if not preferencias.categorias:
        return []

    eventos_comprados = eventos_con_compras_activas(compras)
    candidatas: list[tuple[int, datetime, int, dict[str, Any], str]] = [] 
    for evento in eventos_publicados:
        if not isinstance(evento, dict):
            continue

        categoria = normalizar_texto(evento.get("categoria"))

        if categoria not in preferencias.categorias:
            continue

        if not es_elegible(evento, eventos_comprados, disponibilidad, ahora):
            continue

        fecha = _fecha_evento(evento["fecha"])
        puntaje, motivo = _motivo(evento, preferencias)
        evento_recomendado = dict(evento)
        cantidad = disponibilidad[str(evento["id"])]
        evento_recomendado["disponible"] = cantidad > 0
        if type(cantidad) is int and not isinstance(cantidad, bool):
            evento_recomendado["entradas_disponibles"] = cantidad
        candidatas.append((-puntaje, fecha, evento["id"], evento_recomendado, motivo))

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


def consultar_catalogo_cacheado(
    catalogo_url: str,
    cache: Cache = RECOMMENDATION_CACHE,
) -> list[dict[str, Any]]:
    key = catalogo_cache_key()
    try:
        cached = cache.get(key)
        if cached is not None:
            if isinstance(cached, list) and all(isinstance(evento, dict) for evento in cached):
                return [dict(evento) for evento in cached]
            cache.invalidate(key)
            _logger.info("recommendation_cache event=invalid cache_type=catalog duration_ms=0.00")
    except Exception:
        _logger.warning("recommendation_cache event=error cache_type=catalog duration_ms=0.00")

    eventos = consultar_catalogo_publicado(catalogo_url)
    try:
        cache.set(key, [dict(evento) for evento in eventos], CATALOGO_TTL_SECONDS)
    except Exception:
        _logger.warning("recommendation_cache event=error cache_type=catalog duration_ms=0.00")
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
) -> dict[str, int]:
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
    entradas_disponibles = contenido.get("entradas_disponibles")
    if not isinstance(disponibilidad, dict) or not isinstance(entradas_disponibles, dict):
        raise HTTPException(503, "El servicio de Ventas devolvió disponibilidad inválida")
    if any(
        type(disponibilidad.get(str(evento_id))) is not bool
        or type(entradas_disponibles.get(str(evento_id))) is not int
        or entradas_disponibles[str(evento_id)] < 0
        or disponibilidad[str(evento_id)] is not (entradas_disponibles[str(evento_id)] > 0)
        for evento_id in evento_ids
    ):
        raise HTTPException(503, "Ventas no devolvió la disponibilidad de todos los eventos")
    return entradas_disponibles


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


def recomponer_recomendaciones_cacheadas(
    catalogo_url: str,
    ventas_url: str,
    token: str,
    cliente_id: int,
    limite: int | None = None,
    ahora: datetime | None = None,
    cache: Cache = RECOMMENDATION_CACHE,
) -> list[Recomendacion]:
    """Obtiene recomendaciones y revalida historial/disponibilidad antes de responder."""
    limite_normalizado = normalizar_limite(limite)
    key = recommendations_cache_key(cliente_id, limite_normalizado)
    started_at = perf_counter()
    cached = None
    try:
        cached = cache.get(key)
        if cached is not None:
            if isinstance(cached, list) and all(isinstance(item, Recomendacion) for item in cached):
                _logger.info(
                    "recommendation_cache event=hit cache_type=recommendations duration_ms=%.2f",
                    (perf_counter() - started_at) * 1000,
                )
            else:
                cache.invalidate(key)
                cached = None
                _logger.info("recommendation_cache event=invalid cache_type=recommendations duration_ms=0.00")
    except Exception:
        cached = None
        _logger.warning("recommendation_cache event=error cache_type=recommendations duration_ms=0.00")

    if cached is not None:
        return _revalidar_recomendaciones(
            cached[:limite_normalizado],
            ventas_url,
            token,
            ahora,
        )

    eventos = consultar_catalogo_cacheado(catalogo_url, cache)
    compras = consultar_historial_propio(ventas_url, token)
    ids = [evento["id"] for evento in eventos if type(evento.get("id")) is int]
    disponibilidad = consultar_disponibilidad_consolidada(ventas_url, ids)
    resultado = rankear_recomendaciones(eventos, compras, disponibilidad, ahora)[:limite_normalizado]
    try:
        cache.set(key, resultado, RECOMENDACIONES_TTL_SECONDS)
    except Exception:
        _logger.warning("recommendation_cache event=error cache_type=recommendations duration_ms=0.00")
    _logger.info(
        "recommendation_cache event=miss cache_type=recommendations duration_ms=%.2f",
        (perf_counter() - started_at) * 1000,
    )
    return resultado


def _revalidar_recomendaciones(
    recomendaciones: list[Recomendacion],
    ventas_url: str,
    token: str,
    ahora: datetime | None,
) -> list[Recomendacion]:
    """Descarta recomendaciones cacheadas compradas, vencidas o ya agotadas."""
    compras = consultar_historial_propio(ventas_url, token)
    eventos_comprados = eventos_con_compras_activas(compras)
    ids = [
        recomendacion.evento["id"]
        for recomendacion in recomendaciones
        if type(recomendacion.evento.get("id")) is int
    ]
    disponibilidad = consultar_disponibilidad_consolidada(ventas_url, ids)
    instante = ahora or datetime.now(timezone.utc)
    if instante.tzinfo is None:
        instante = instante.replace(tzinfo=timezone.utc)
    else:
        instante = instante.astimezone(timezone.utc)
    resultado: list[Recomendacion] = []
    for recomendacion in recomendaciones:
        evento = recomendacion.evento
        if not es_elegible(evento, eventos_comprados, disponibilidad, instante):
            continue
        evento_revalidado = dict(evento)
        cantidad = disponibilidad[str(evento["id"])]
        evento_revalidado["disponible"] = cantidad > 0
        if type(cantidad) is int:
            evento_revalidado["entradas_disponibles"] = cantidad
        resultado.append(
            Recomendacion(evento=evento_revalidado, motivo=recomendacion.motivo)
        )
    return resultado


def invalidar_recomendaciones_cliente(
    cliente_id: int,
    cache: Cache = RECOMMENDATION_CACHE,
) -> int:
    try:
        return cache.invalidate_prefix(recommendations_cache_prefix(cliente_id))
    except Exception:
        _logger.warning("recommendation_cache event=error cache_type=recommendations duration_ms=0.00")
        return 0


def invalidar_cache_por_cambio_evento(cache: Cache = RECOMMENDATION_CACHE) -> int:
    removed = 0
    try:
        removed += int(cache.invalidate(catalogo_cache_key()))
        removed += cache.invalidate_prefix(recommendations_cache_prefix())
    except Exception:
        _logger.warning("recommendation_cache event=error cache_type=recommendations duration_ms=0.00")
    return removed