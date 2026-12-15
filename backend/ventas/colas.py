from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from .database import SessionLocal
from .models import ConfiguracionColaEvento, OperacionCompra, SolicitudColaEvento


ESTADOS_ACTIVOS = ("esperando", "habilitado", "comprando")


class ColaConflictError(Exception):
    pass


class ColaSaturadaError(ColaConflictError):
    pass


def _ahora(ahora=None):
    instante = ahora or datetime.now(timezone.utc)
    return instante.replace(tzinfo=timezone.utc) if instante.tzinfo is None else instante.astimezone(timezone.utc)


def _bloquear_evento(session, evento_id):
    if session.get_bind().dialect.name == "postgresql":
        session.execute(text("SELECT pg_advisory_xact_lock(74104, :evento_id)"), {"evento_id": evento_id})


def _evento_cancelado(session, evento_id):
    return session.execute(
        text("""
            SELECT evento_id
            FROM cancelaciones_evento
            WHERE evento_id = :evento_id
        """),
        {"evento_id": evento_id},
    ).scalar_one_or_none() is not None

def _configuracion(session, evento_id):
    return session.get(ConfiguracionColaEvento, evento_id)


def _vencer_y_promover(session, evento_id, ahora):
    if _evento_cancelado(session, evento_id):
        return None
    configuracion = _configuracion(session, evento_id)
    if configuracion is None or not configuracion.habilitada:
        return configuracion
    solicitudes = session.scalars(
        select(SolicitudColaEvento)
        .where(SolicitudColaEvento.evento_id == evento_id)
        .order_by(SolicitudColaEvento.secuencia)
        .with_for_update()
    ).all()
    for solicitud in solicitudes:
        vencimiento = solicitud.vence_en
        if vencimiento is not None and vencimiento.tzinfo is None:
            vencimiento = vencimiento.replace(tzinfo=timezone.utc)
        if solicitud.estado in ("habilitado", "comprando") and vencimiento and vencimiento <= ahora:
            solicitud.estado = "vencido"
            solicitud.finalizada_en = ahora
    ocupando = sum(s.estado in ("habilitado", "comprando") for s in solicitudes)
    for solicitud in solicitudes:
        if ocupando >= configuracion.capacidad_simultanea:
            break
        if solicitud.estado == "esperando":
            solicitud.estado = "habilitado"
            solicitud.turno_otorgado_en = ahora
            solicitud.vence_en = ahora + timedelta(seconds=configuracion.duracion_turno_segundos)
            ocupando += 1
    return configuracion


def _serializar(solicitud, posicion=None):
    return {
        "id": solicitud.id,
        "evento_id": solicitud.evento_id,
        "operation_id": solicitud.operation_id,
        "estado": solicitud.estado,
        "posicion": posicion,
        "vence_en": solicitud.vence_en.isoformat() if solicitud.vence_en else None,
        "creada_en": solicitud.creada_en.isoformat(),
    }


def configurar_cola(evento_id, habilitada, capacidad_simultanea=1, maximo_pendientes=100, duracion_turno_segundos=600):
    with SessionLocal.begin() as session:
        _bloquear_evento(session, evento_id)
        if _evento_cancelado(session, evento_id):
            raise ColaConflictError('El evento fue cancelado')
        configuracion = _configuracion(session, evento_id)
        if configuracion is None:
            configuracion = ConfiguracionColaEvento(evento_id=evento_id)
            session.add(configuracion)
        configuracion.habilitada = habilitada
        configuracion.capacidad_simultanea = capacidad_simultanea
        configuracion.maximo_pendientes = maximo_pendientes
        configuracion.duracion_turno_segundos = duracion_turno_segundos
        _vencer_y_promover(session, evento_id, _ahora())
        return serializar_configuracion(configuracion)


def serializar_configuracion(configuracion):
    return {
        "evento_id": configuracion.evento_id,
        "habilitada": configuracion.habilitada,
        "capacidad_simultanea": configuracion.capacidad_simultanea,
        "maximo_pendientes": configuracion.maximo_pendientes,
        "duracion_turno_segundos": configuracion.duracion_turno_segundos,
    }


def consultar_configuracion(evento_id):
    with SessionLocal.begin() as session:
        _bloquear_evento(session, evento_id)
        configuracion = _vencer_y_promover(session, evento_id, _ahora())
        if configuracion is None:
            return {"evento_id": evento_id, "habilitada": False, "capacidad_simultanea": 1, "maximo_pendientes": 100, "duracion_turno_segundos": 600}
        return serializar_configuracion(configuracion)


def ingresar_a_cola(cliente_id, evento_id, operation_id, ahora=None):
    ahora = _ahora(ahora)
    try:
        with SessionLocal.begin() as session:
            _bloquear_evento(session, evento_id)
            if _evento_cancelado(session, evento_id):
                raise ColaConflictError('El evento fue cancelado')
            configuracion = _vencer_y_promover(session, evento_id, ahora)
            if configuracion is None or not configuracion.habilitada:
                raise ColaConflictError("La cola no está habilitada para este evento")
            existente = session.scalar(select(SolicitudColaEvento).where(
                SolicitudColaEvento.cliente_id == cliente_id,
                SolicitudColaEvento.operation_id == operation_id,
            ).with_for_update())
            if existente is not None:
                if existente.evento_id != evento_id:
                    raise ColaConflictError("operation_id ya fue utilizado para otro evento")
                return _estado_en_sesion(session, existente)
            pendientes = session.scalar(select(func.count()).select_from(SolicitudColaEvento).where(
                SolicitudColaEvento.evento_id == evento_id,
                SolicitudColaEvento.estado == "esperando",
            ))
            if pendientes >= configuracion.maximo_pendientes:
                raise ColaSaturadaError("La cola del evento alcanzó su capacidad máxima")
            secuencia = (session.scalar(select(func.coalesce(func.max(SolicitudColaEvento.secuencia), 0)).where(SolicitudColaEvento.evento_id == evento_id)) or 0) + 1
            solicitud = SolicitudColaEvento(evento_id=evento_id, cliente_id=cliente_id, operation_id=operation_id, secuencia=secuencia, estado="esperando", creada_en=ahora)
            session.add(solicitud)
            session.flush()
            _vencer_y_promover(session, evento_id, ahora)
            return _estado_en_sesion(session, solicitud)
    except IntegrityError as error:
        raise ColaConflictError("No se pudo registrar la solicitud de cola") from error


def _estado_en_sesion(session, solicitud):
    posicion = None
    if solicitud.estado == "esperando":
        posicion = session.scalar(select(func.count()).select_from(SolicitudColaEvento).where(
            SolicitudColaEvento.evento_id == solicitud.evento_id,
            SolicitudColaEvento.estado == "esperando",
            SolicitudColaEvento.secuencia <= solicitud.secuencia,
        ))
    return _serializar(solicitud, posicion)


def consultar_solicitud(cliente_id, solicitud_id, ahora=None):
    with SessionLocal.begin() as session:
        solicitud = session.get(SolicitudColaEvento, solicitud_id)
        if solicitud is None or solicitud.cliente_id != cliente_id:
            raise LookupError("Solicitud de cola no encontrada")
        _bloquear_evento(session, solicitud.evento_id)
        _vencer_y_promover(session, solicitud.evento_id, _ahora(ahora))
        session.flush()
        session.refresh(solicitud)
        return _estado_en_sesion(session, solicitud)


def cancelar_solicitud(cliente_id, solicitud_id, ahora=None):
    with SessionLocal.begin() as session:
        solicitud = session.get(SolicitudColaEvento, solicitud_id)
        if solicitud is None or solicitud.cliente_id != cliente_id:
            raise LookupError("Solicitud de cola no encontrada")
        _bloquear_evento(session, solicitud.evento_id)
        _vencer_y_promover(session, solicitud.evento_id, _ahora(ahora))
        session.refresh(solicitud)
        if solicitud.estado not in ("esperando", "habilitado"):
            raise ColaConflictError("La solicitud no puede cancelarse en su estado actual")
        solicitud.estado = "cancelado"
        solicitud.finalizada_en = _ahora(ahora)
        _vencer_y_promover(session, solicitud.evento_id, _ahora(ahora))
        return _serializar(solicitud)


def reclamar_turno_para_compra(cliente_id, evento_id, ahora=None):
    with SessionLocal.begin() as session:
        _bloquear_evento(session, evento_id)
        if _evento_cancelado(session, evento_id):
            raise ColaConflictError('El evento fue cancelado')
        configuracion = _vencer_y_promover(session, evento_id, _ahora(ahora))
        if configuracion is None or not configuracion.habilitada:
            return None
        solicitud = session.scalar(select(SolicitudColaEvento).where(
            SolicitudColaEvento.evento_id == evento_id,
            SolicitudColaEvento.cliente_id == cliente_id,
            SolicitudColaEvento.estado == "habilitado",
        ).order_by(SolicitudColaEvento.secuencia).with_for_update())
        if solicitud is None:
            raise ColaConflictError("Necesitás un turno habilitado para comprar este evento")
        solicitud.estado = "comprando"
        return solicitud.id


def compra_ya_confirmada(cliente_id, operation_id):
    with SessionLocal() as session:
        return session.scalar(select(OperacionCompra.id).where(
            OperacionCompra.cliente_id == cliente_id,
            OperacionCompra.operation_id == operation_id,
        )) is not None


def finalizar_turno_compra(solicitud_id, confirmada, ahora=None):
    if solicitud_id is None:
        return
    with SessionLocal.begin() as session:
        solicitud = session.get(SolicitudColaEvento, solicitud_id)
        if solicitud is None:
            return
        _bloquear_evento(session, solicitud.evento_id)
        session.refresh(solicitud)
        if _evento_cancelado(session, solicitud.evento_id):
            return
        if solicitud.estado == "comprando":
            solicitud.estado = "comprado" if confirmada else "habilitado"
            if confirmada:
                solicitud.finalizada_en = _ahora(ahora)
        _vencer_y_promover(session, solicitud.evento_id, _ahora(ahora))