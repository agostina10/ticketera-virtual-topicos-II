import logging
import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Path, Query, Response
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.eventos import AsientoConfigurado, ZonaCapacidad
from app.autenticacion import (
    esquema_seguridad,
    requerir_roles,
)
from app.compras import SolicitudCompraAgrupada
from app.devoluciones import DecisionDevolucion, SolicitudDevolucion
from app.compras_core import procesar_compra_agrupada
from app.http_logging import install_http_request_logging

from .catalogo_client import (
    CatalogoForbiddenError,
    CatalogoTimeoutError,
    CatalogoUnavailableError,
    obtener_inicio_evento,
    validar_evento_publicado,
    validar_evento_gestionable,
    validar_evento_cancelable,
)
from .database import (
    InventarioConflictError,
    DevolucionConflictError,
    SessionLocal,
    consultar_devoluciones_cliente,
    consultar_devoluciones_pendientes,
    consultar_evento_de_compras_cliente,
    consultar_compras_cliente,
    consultar_saldo_cliente,
    reintegrar_evento_cancelado,
    consultar_compras_administrativas,
    contar_compras_cliente,
    consultar_disponibilidad_eventos,
    consultar_inventario_evento,
    consultar_inventario_disponible,
    decidir_devolucion,
    registrar_inventario_evento,
    solicitar_devolucion,
)
from .colas import (
    ColaConflictError,
    ColaSaturadaError,
    cancelar_solicitud,
    compra_ya_confirmada,
    configurar_cola,
    consultar_configuracion,
    consultar_solicitud,
    finalizar_turno_compra,
    ingresar_a_cola,
    reclamar_turno_para_compra,
)

logger = logging.getLogger("uvicorn.error").getChild("ventas")

app = FastAPI(
    title="Ticketera Virtual - Servicio de Ventas",
    version="1.0.0"
)
install_http_request_logging(app, "ventas")


class ConfiguracionCola(BaseModel):
    habilitada: bool
    capacidad_simultanea: int = Field(default=1, gt=0, le=100)
    maximo_pendientes: int = Field(default=100, gt=0, le=10_000)
    duracion_turno_segundos: int = Field(default=600, ge=60, le=3_600)


@app.get("/health")
def verificar_estado():
    return {
        "servicio": "ventas",
        "estado": "activo"
    }


@app.get("/eventos/{evento_id}/inventario")
def obtener_inventario(evento_id: int = Path(gt=0)):
    return consultar_inventario_evento(evento_id)


@app.get("/eventos/disponibilidad")
def obtener_disponibilidad_eventos(ids: list[int] = Query(...)):
    if not ids or len(ids) > 100 or any(evento_id <= 0 for evento_id in ids):
        raise HTTPException(
            status_code=422,
            detail="Se requieren entre 1 y 100 identificadores de evento positivos",
        )

    entradas_disponibles = consultar_disponibilidad_eventos(ids)
    return {
        "disponibilidad": {
            str(evento_id): cantidad > 0
            for evento_id, cantidad in entradas_disponibles.items()
        },
        "entradas_disponibles": {
            str(evento_id): cantidad
            for evento_id, cantidad in entradas_disponibles.items()
        },
    }


@app.get("/saldo/mio")
def obtener_mi_saldo(usuario=Depends(requerir_roles("cliente"))):
    return consultar_saldo_cliente(int(usuario["sub"]))

@app.get("/compras/mias")
def obtener_mis_compras(usuario=Depends(requerir_roles("cliente"))):
    return {"compras": consultar_compras_cliente(int(usuario["sub"]))}


@app.get("/interno/usuarios/{usuario_id}/compras", include_in_schema=False)
def obtener_compras_administrativas(
    usuario_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
):
    return {"compras": consultar_compras_administrativas(usuario_id)}


@app.get("/interno/usuarios/{usuario_id}/referencias", include_in_schema=False)
def consultar_referencias_usuario(
    usuario_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
):
    return {
        "usuario_id": usuario_id,
        "referencias": contar_compras_cliente(usuario_id),
    }


@app.post("/devoluciones", status_code=201)
def solicitar_devolucion_cliente(
    response: Response,
    solicitud: SolicitudDevolucion,
    usuario=Depends(requerir_roles("cliente")),
):
    cliente_id = int(usuario["sub"])

    logger.info(
        "Solicitud de devolución recibida: cliente_id=%s compras=%s",
        cliente_id,
        solicitud.compra_ids,
    )

    try:
        evento_id = consultar_evento_de_compras_cliente(
            cliente_id,
            solicitud.compra_ids,
        )
        inicio_evento = obtener_inicio_evento(evento_id)

        estado, devolucion = solicitar_devolucion(
            cliente_id,
            solicitud.operation_id,
            solicitud.compra_ids,
            solicitud.motivo,
            inicio_evento,
        )

        logger.info(
            "Solicitud de devolución procesada: cliente_id=%s evento_id=%s estado=%s",
            cliente_id,
            evento_id,
            estado,
        )

    except CatalogoTimeoutError as error:
        logger.warning(
            "Devolución no procesada: timeout de Catálogo cliente_id=%s",
            cliente_id,
        )
        raise HTTPException(status_code=504, detail=str(error)) from error

    except CatalogoUnavailableError as error:
        logger.warning(
            "Devolución no procesada: Catálogo no disponible cliente_id=%s",
            cliente_id,
        )
        raise HTTPException(status_code=503, detail=str(error)) from error

    except (LookupError, ValueError, DevolucionConflictError) as error:
        logger.warning(
            "Solicitud de devolución rechazada: cliente_id=%s motivo=%s",
            cliente_id,
            str(error),
        )
        raise HTTPException(status_code=409, detail=str(error)) from error

    if estado == "idempotente":
        response.status_code = 200
        return {
            "mensaje": "Solicitud de devolución existente devuelta",
            "devolucion": devolucion,
        }

    return {
        "mensaje": "Solicitud de devolución registrada",
        "devolucion": devolucion,
    }


@app.get("/devoluciones/mias")
def obtener_mis_devoluciones(usuario=Depends(requerir_roles("cliente"))):
    return {"devoluciones": consultar_devoluciones_cliente(int(usuario["sub"]))}


@app.get("/administrador/devoluciones")
def obtener_devoluciones_pendientes(usuario=Depends(requerir_roles("administrador"))):
    return {"devoluciones": consultar_devoluciones_pendientes()}


@app.patch("/administrador/devoluciones/{devolucion_id}")
def decidir_devolucion_administrativa(
    solicitud: DecisionDevolucion,
    devolucion_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
):
    administrador_id = int(usuario["sub"])

    logger.info(
        "Decisión de devolución: administrador_id=%s devolucion_id=%s decision=%s",
        administrador_id,
        devolucion_id,
        solicitud.decision,
    )

    try:
        devolucion = decidir_devolucion(
            devolucion_id,
            administrador_id,
            solicitud.decision,
            solicitud.motivo,
        )

        logger.info(
            "Devolución resuelta correctamente: administrador_id=%s devolucion_id=%s decision=%s",
            administrador_id,
            devolucion_id,
            solicitud.decision,
        )

    except (LookupError, DevolucionConflictError) as error:
        logger.warning(
            "Error al resolver devolución: administrador_id=%s devolucion_id=%s motivo=%s",
            administrador_id,
            devolucion_id,
            str(error),
        )
        raise HTTPException(status_code=409, detail=str(error)) from error

    return {"mensaje": "Devolución resuelta", "devolucion": devolucion}


@app.post("/compras", status_code=201)
def comprar_entrada(
    response: Response,
    solicitud: SolicitudCompraAgrupada,
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_seguridad),
):
    try:
        validar_evento_publicado(
            solicitud.evento_id,
            credenciales.credentials,
        )
    except CatalogoTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except CatalogoUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except LookupError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    turno_id = None
    confirmada = False
    try:
        if not compra_ya_confirmada(int(usuario["sub"]), solicitud.operation_id):
            turno_id = reclamar_turno_para_compra(
                int(usuario["sub"]),
                solicitud.evento_id,
            )
        asiento_ids = solicitud.asiento_ids
        if asiento_ids is None and solicitud.asiento_id is not None:
            asiento_ids = [solicitud.asiento_id]
        cantidad = solicitud.cantidad
        if solicitud.zona_id is not None and cantidad is None:
            cantidad = 1
        estado, compra = procesar_compra_agrupada(
            SessionLocal,
            int(usuario["sub"]),
            solicitud.operation_id,
            solicitud.evento_id,
            asiento_ids,
            solicitud.zona_id,
            cantidad,
            usar_saldo=solicitud.usar_saldo,
            aplicar_saldo=aplicar_saldo_compra,
            medio_pago=solicitud.medio_pago,
            validar_publicacion=lambda: validar_evento_publicado(
                solicitud.evento_id,
                credenciales.credentials,
            ),
        )
        logger.info(
            "Resultado de compra: cliente_id=%s evento_id=%s estado=%s",
            usuario["sub"],
            solicitud.evento_id,
            estado,
        )
        confirmada = True

    except CatalogoTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error

    except CatalogoUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    except (LookupError, ValueError, ColaConflictError) as error:
        logger.warning(
            "Compra rechazada: cliente_id=%s evento_id=%s motivo=%s",
            usuario["sub"],
            solicitud.evento_id,
            str(error),
        )
        raise HTTPException(status_code=409, detail=str(error)) from error

    finally:
        finalizar_turno_compra(turno_id, confirmada)

    if estado == "idempotente":
        response.status_code = 200
        return {
            "mensaje": "Compra existente devuelta",
            "compra": compra,
        }

    return {
        "mensaje": "Compra registrada correctamente",
        "compra": compra,
    }

@app.get("/eventos/{evento_id}/cola")
def obtener_configuracion_cola(evento_id: int = Path(gt=0)):
    return consultar_configuracion(evento_id)


@app.put("/administrador/eventos/{evento_id}/cola")
def actualizar_configuracion_cola(
    configuracion: ConfiguracionCola,
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
):
    _ = usuario
    return configurar_cola(
        evento_id,
        configuracion.habilitada,
        configuracion.capacidad_simultanea,
        configuracion.maximo_pendientes,
        configuracion.duracion_turno_segundos,
    )


@app.post("/eventos/{evento_id}/cola", status_code=201)
def ingresar_cola_evento(
    operation_id: str = Query(min_length=1),
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("cliente")),
):
    try:
        solicitud = ingresar_a_cola(int(usuario["sub"]), evento_id, operation_id)
    except ColaSaturadaError as error:
        raise HTTPException(status_code=429, detail=str(error)) from error
    except ColaConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return {"solicitud": solicitud}


@app.get("/colas/{solicitud_id}")
def obtener_estado_cola(
    solicitud_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("cliente")),
):
    try:
        return {"solicitud": consultar_solicitud(int(usuario["sub"]), solicitud_id)}
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.delete("/colas/{solicitud_id}")
def cancelar_cola_evento(
    solicitud_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("cliente")),
):
    try:
        return {"solicitud": cancelar_solicitud(int(usuario["sub"]), solicitud_id)}
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ColaConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


# Registro de inventario de eventos

class SolicitudInventario(BaseModel):
    asientos: list[str] = Field(default_factory=list)
    zonas: list[ZonaCapacidad] = Field(default_factory=list)
    asientos_detallados: list[AsientoConfigurado] | None = None


@app.post(
    "/interno/eventos/{evento_id}/inventario",
    status_code=201,
    include_in_schema=False,
    dependencies=[
        Depends(requerir_roles("event_owner", "administrador")),
    ],
)
def crear_inventario(
    response: Response,
    solicitud: SolicitudInventario,
    evento_id: int = Path(gt=0),
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_seguridad),
):
    try:
        validar_evento_gestionable(
            evento_id,
            credenciales.credentials,
        )
    except CatalogoTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except CatalogoUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except CatalogoForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    try:
        if solicitud.asientos_detallados is None:
            resultado = registrar_inventario_evento(
                evento_id,
                solicitud.asientos,
                solicitud.zonas,
            )
        else:
            resultado = registrar_inventario_evento(
                evento_id,
                solicitud.asientos,
                solicitud.zonas,
                asientos_detallados=solicitud.asientos_detallados,
            )
    except InventarioConflictError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    if resultado == "idempotente":
        response.status_code = 200

    return {
        "mensaje": "Inventario registrado correctamente",
        "evento_id": evento_id,
    }


@app.get(
    "/interno/eventos/{evento_id}/inventario/disponible",
    include_in_schema=False,
    dependencies=[
        Depends(requerir_roles("event_owner", "administrador")),
    ],
)
def verificar_inventario_disponible(
    evento_id: int = Path(gt=0),
):
    return {
        "evento_id": evento_id,
        "disponible": consultar_inventario_disponible(evento_id),
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)


import os
import httpx
from .database import eliminar_inventario_sin_compras

@app.delete("/interno/eventos/{evento_id}/inventario", status_code=204, include_in_schema=False)
def eliminar_inventario(evento_id: int = Path(gt=0), usuario=Depends(requerir_roles("event_owner", "administrador")), credenciales=Depends(esquema_seguridad)):
    url = os.getenv("CATALOGO_URL", "http://127.0.0.1:8002").rstrip("/")
    try:
        r = httpx.get(f"{url}/interno/eventos/{evento_id}/eliminacion", headers={"Authorization": f"Bearer {credenciales.credentials}"}, timeout=5)
    except httpx.RequestError as error: raise HTTPException(503, "Catálogo no disponible") from error
    if r.status_code != 200: raise HTTPException(403, "Eliminación no autorizada")
    if not eliminar_inventario_sin_compras(evento_id): raise HTTPException(409, "Existen compras asociadas")
    return Response(status_code=204)


@app.post(
    "/interno/eventos/{evento_id}/cancelacion",
    include_in_schema=False,
)
def cancelar_evento_ventas(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
    credenciales=Depends(esquema_seguridad),
):
    try:
        validar_evento_cancelable(
            evento_id, credenciales.credentials
        )
        resultado = reintegrar_evento_cancelado(
            evento_id, int(usuario["sub"])
        )
    except CatalogoForbiddenError as error:
        raise HTTPException(403, str(error)) from error
    except CatalogoTimeoutError as error:
        raise HTTPException(504, str(error)) from error
    except CatalogoUnavailableError as error:
        raise HTTPException(503, str(error)) from error
    except (LookupError, ValueError, DevolucionConflictError) as error:
        raise HTTPException(409, str(error)) from error

    logger.info(
        "Reintegro por cancelacion: evento_id=%s administrador_id=%s",
        evento_id,
        usuario["sub"],
    )

    return resultado

from .database import aplicar_saldo_compra
