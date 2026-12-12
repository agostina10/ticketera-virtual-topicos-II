from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from sqlalchemy import func, select, update


def test_desactivaciones_concurrentes_conservan_un_administrador_activo_postgresql():
    """La garantía se verifica contra ticketera_gateway_test y sesiones reales."""
    from gateway import database
    from gateway.models import Usuario

    base_id = uuid4().int % 1_000_000_000 + 1_000_000_000
    administrador_a = base_id
    administrador_b = base_id + 1
    estados_originales = ()

    with database.SessionLocal.begin() as session:
        estados_originales = tuple(
            session.execute(
                select(Usuario.id, Usuario.activo)
                .where(Usuario.rol == "administrador")
                .order_by(Usuario.id)
            ).all()
        )
        session.execute(
            update(Usuario)
            .where(Usuario.rol == "administrador", Usuario.activo.is_(True))
            .values(activo=False)
        )
        session.add_all([
            Usuario(
                id=administrador_a,
                nombre="Administrador concurrente A",
                email=f"admin-concurrente-a-{base_id}@administrador.tkt.com",
                rol="administrador",
                contrasena_hash="hash-prueba-concurrencia",
                activo=True,
            ),
            Usuario(
                id=administrador_b,
                nombre="Administrador concurrente B",
                email=f"admin-concurrente-b-{base_id}@administrador.tkt.com",
                rol="administrador",
                contrasena_hash="hash-prueba-concurrencia",
                activo=True,
            ),
        ])

    barrera = Barrier(2)

    def desactivar(administrador_actor, administrador_objetivo):
        barrera.wait(timeout=10)
        try:
            database.actualizar_estado_usuario(
                administrador_objetivo,
                False,
                administrador_actor,
            )
            return "desactivado"
        except ValueError as error:
            return str(error)

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(executor.map(
                lambda argumentos: desactivar(*argumentos),
                (
                    (administrador_a, administrador_b),
                    (administrador_b, administrador_a),
                ),
            ))

        assert resultados.count("desactivado") == 1
        assert sum(
            "al menos un administrador activo" in resultado
            for resultado in resultados
        ) == 1
        with database.SessionLocal() as session:
            administradores_activos = session.scalar(
                select(func.count())
                .select_from(Usuario)
                .where(
                    Usuario.id.in_((administrador_a, administrador_b)),
                    Usuario.activo.is_(True),
                )
            )
        assert administradores_activos == 1
    finally:
        with database.SessionLocal.begin() as session:
            session.query(Usuario).filter(
                Usuario.id.in_((administrador_a, administrador_b))
            ).delete(synchronize_session=False)
            for usuario_id, activo in estados_originales:
                session.execute(
                    update(Usuario)
                    .where(Usuario.id == usuario_id)
                    .values(activo=activo)
                )