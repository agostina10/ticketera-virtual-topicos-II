

import os
import sqlite3


class EventoSinInventarioError(Exception):
    pass


def conectar():
    ruta_base = os.environ.get("TICKETERA_DB_PATH", "ticketera.db")
    conexion = sqlite3.connect(ruta_base, timeout=30)
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def crear_tabla_usuarios():
    conexion = conectar()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                rol TEXT NOT NULL,
                contrasena_hash TEXT
            )
        """)

        cursor.execute("PRAGMA table_info(usuarios)")
        columnas = [columna[1] for columna in cursor.fetchall()]

        if "contrasena_hash" not in columnas:
            cursor.execute("""
                ALTER TABLE usuarios
                ADD COLUMN contrasena_hash TEXT
            """)

        conexion.commit()

    finally:
        conexion.close()


def guardar_usuario(nombre, email, rol, contrasena_hash):
    conexion = conectar()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            INSERT INTO usuarios
            (nombre, email, rol, contrasena_hash)
            VALUES (?, ?, ?, ?)
        """, (nombre, email, rol, contrasena_hash))

        conexion.commit()

    finally:
        conexion.close()


def buscar_usuario_por_email(email):
    conexion = conectar()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT id, nombre, email, rol, contrasena_hash
            FROM usuarios
            WHERE email = ?
        """, (email,))

        return cursor.fetchone()

    finally:
        conexion.close()


def crear_tabla_eventos():
    conexion = conectar()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS eventos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                descripcion TEXT,
                fecha TEXT NOT NULL,
                lugar TEXT NOT NULL,
                organizador_id INTEGER NOT NULL,
                estado TEXT NOT NULL DEFAULT 'borrador',
                FOREIGN KEY (organizador_id) REFERENCES usuarios(id)
            )
        """)

        conexion.commit()

    finally:
        conexion.close()


def guardar_evento(nombre, descripcion, fecha, lugar, organizador_id):
    conexion = conectar()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            INSERT INTO eventos
            (nombre, descripcion, fecha, lugar, organizador_id, estado)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            nombre,
            descripcion,
            fecha,
            lugar,
            organizador_id,
            "borrador"
        ))

        conexion.commit()

        return cursor.lastrowid

    finally:
        conexion.close()


def eliminar_evento(evento_id):
    conexion = conectar()

    try:
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM eventos WHERE id = ?", (evento_id,))
        conexion.commit()

    finally:
        conexion.close()


def publicar_evento(evento_id, organizador_id):
    conexion = conectar()

    try:
        cursor = conexion.cursor()
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT estado
            FROM eventos
            WHERE id = ? AND organizador_id = ?
        """, (evento_id, organizador_id))
        evento = cursor.fetchone()

        if evento is None or evento[0] != "borrador":
            conexion.rollback()
            return False

        cursor.execute("""
            SELECT 1
            FROM asientos
            WHERE evento_id = ? AND estado = 'disponible'
            UNION ALL
            SELECT 1
            FROM zonas
            WHERE evento_id = ? AND disponible > 0
            LIMIT 1
        """, (evento_id, evento_id))

        if cursor.fetchone() is None:
            conexion.rollback()
            raise EventoSinInventarioError(
                "No se puede publicar un evento sin inventario disponible"
            )

        cursor.execute("""
            UPDATE eventos
            SET estado = 'publicado'
            WHERE id = ?
            AND organizador_id = ?
            AND estado = 'borrador'
        """, (evento_id, organizador_id))

        conexion.commit()

        return cursor.rowcount > 0

    finally:
        conexion.close()


def consultar_eventos_publicados():
    conexion = conectar()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT id, nombre, descripcion, fecha, lugar
            FROM eventos
            WHERE estado = 'publicado'
            ORDER BY fecha ASC
        """)

        eventos = cursor.fetchall()

        return [
            {
                "id": evento[0],
                "nombre": evento[1],
                "descripcion": evento[2],
                "fecha": evento[3],
                "lugar": evento[4]
            }
            for evento in eventos
        ]

    finally:
        conexion.close()


def crear_tablas_compra():
    conexion = conectar()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS asientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                evento_id INTEGER NOT NULL,
                nombre TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'disponible',
                UNIQUE (evento_id, nombre),
                CHECK (estado IN ('disponible', 'vendido')),
                FOREIGN KEY (evento_id) REFERENCES eventos(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS zonas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                evento_id INTEGER NOT NULL,
                nombre TEXT NOT NULL,
                disponibilidad_total INTEGER NOT NULL,
                disponible INTEGER NOT NULL,
                UNIQUE (evento_id, nombre),
                CHECK (disponibilidad_total >= 0),
                CHECK (disponible >= 0),
                CHECK (disponible <= disponibilidad_total),
                FOREIGN KEY (evento_id) REFERENCES eventos(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS compras (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                evento_id INTEGER NOT NULL,
                cliente_id INTEGER NOT NULL,
                tipo TEXT NOT NULL,
                asiento_id INTEGER,
                zona_id INTEGER,
                operation_id TEXT NOT NULL,
                UNIQUE (cliente_id, operation_id),
                UNIQUE (asiento_id),
                CHECK (tipo IN ('numerada', 'no_numerada')),
                CHECK (
                    (tipo = 'numerada' AND asiento_id IS NOT NULL AND zona_id IS NULL)
                    OR
                    (tipo = 'no_numerada' AND zona_id IS NOT NULL AND asiento_id IS NULL)
                ),
                FOREIGN KEY (evento_id) REFERENCES eventos(id),
                FOREIGN KEY (cliente_id) REFERENCES usuarios(id),
                FOREIGN KEY (asiento_id) REFERENCES asientos(id),
                FOREIGN KEY (zona_id) REFERENCES zonas(id)
            )
        """)

        conexion.commit()

    finally:
        conexion.close()


def registrar_inventario_evento(evento_id, asientos=None, zonas=None):
    conexion = conectar()

    try:
        cursor = conexion.cursor()
        cursor.execute("BEGIN")

        nombres_asientos = set()
        for nombre in asientos or []:
            nombre_normalizado = nombre.strip()
            if not nombre_normalizado:
                raise ValueError("Los nombres de asiento no pueden estar vacios")
            if nombre_normalizado in nombres_asientos:
                raise ValueError("No se permiten asientos duplicados")
            nombres_asientos.add(nombre_normalizado)
            cursor.execute("""
                INSERT INTO asientos (evento_id, nombre, estado)
                VALUES (?, ?, 'disponible')
            """, (evento_id, nombre_normalizado))

        nombres_zonas = set()
        for zona in zonas or []:
            nombre_normalizado = zona.nombre.strip()
            if not nombre_normalizado:
                raise ValueError("Los nombres de zona no pueden estar vacios")
            if nombre_normalizado in nombres_zonas:
                raise ValueError("No se permiten zonas duplicadas")
            nombres_zonas.add(nombre_normalizado)
            cursor.execute("""
                INSERT INTO zonas (
                    evento_id,
                    nombre,
                    disponibilidad_total,
                    disponible
                )
                VALUES (?, ?, ?, ?)
            """, (
                evento_id,
                nombre_normalizado,
                zona.capacidad,
                zona.capacidad
            ))

        conexion.commit()

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


def buscar_compra_idempotente(cliente_id, operation_id):
    conexion = conectar()

    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT id, evento_id, tipo, asiento_id, zona_id, operation_id
            FROM compras
            WHERE cliente_id = ? AND operation_id = ?
        """, (cliente_id, operation_id))
        fila = cursor.fetchone()

        if fila is None:
            return None

        return {
            "id": fila[0],
            "evento_id": fila[1],
            "tipo": fila[2],
            "asiento_id": fila[3],
            "zona_id": fila[4],
            "operation_id": fila[5]
        }

    finally:
        conexion.close()


def procesar_compra(
    cliente_id,
    operation_id,
    evento_id,
    asiento_id=None,
    zona_id=None
):
    conexion = conectar()

    try:
        cursor = conexion.cursor()
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT id, evento_id, tipo, asiento_id, zona_id, operation_id
            FROM compras
            WHERE cliente_id = ? AND operation_id = ?
        """, (cliente_id, operation_id))
        existente = cursor.fetchone()

        if existente:
            datos_coinciden = (
                existente[1] == evento_id
                and (
                    (asiento_id is not None and existente[2] == "numerada"
                     and existente[3] == asiento_id)
                    or
                    (zona_id is not None and existente[2] == "no_numerada"
                     and existente[4] == zona_id)
                )
            )

            if not datos_coinciden:
                raise ValueError("operation_id ya fue utilizado con datos diferentes")

            resultado = {
                "id": existente[0],
                "evento_id": existente[1],
                "tipo": existente[2],
                "asiento_id": existente[3],
                "zona_id": existente[4],
                "operation_id": existente[5],
                "idempotente": True
            }
            conexion.commit()
            return "idempotente", resultado

        cursor.execute("""
            SELECT estado
            FROM eventos
            WHERE id = ?
        """, (evento_id,))
        evento = cursor.fetchone()

        if evento is None:
            raise LookupError("Evento no encontrado")
        if evento[0] != "publicado":
            raise LookupError("El evento no esta publicado")

        if asiento_id is not None:
            cursor.execute("""
                UPDATE asientos
                SET estado = 'vendido'
                WHERE id = ? AND evento_id = ? AND estado = 'disponible'
            """, (asiento_id, evento_id))

            if cursor.rowcount != 1:
                raise LookupError("El asiento no esta disponible")

            cursor.execute("""
                INSERT INTO compras (
                    evento_id,
                    cliente_id,
                    tipo,
                    asiento_id,
                    zona_id,
                    operation_id
                )
                VALUES (?, ?, 'numerada', ?, NULL, ?)
            """, (
                evento_id,
                cliente_id,
                asiento_id,
                operation_id
            ))

            compra_id = cursor.lastrowid
            resultado = {
                "id": compra_id,
                "evento_id": evento_id,
                "tipo": "numerada",
                "asiento_id": asiento_id,
                "zona_id": None,
                "operation_id": operation_id,
                "idempotente": False
            }

        else:
            cursor.execute("""
                UPDATE zonas
                SET disponible = disponible - 1
                WHERE id = ? AND evento_id = ? AND disponible > 0
            """, (zona_id, evento_id))

            if cursor.rowcount != 1:
                raise LookupError("La zona no tiene disponibilidad")

            cursor.execute("""
                INSERT INTO compras (
                    evento_id,
                    cliente_id,
                    tipo,
                    asiento_id,
                    zona_id,
                    operation_id
                )
                VALUES (?, ?, 'no_numerada', NULL, ?, ?)
            """, (
                evento_id,
                cliente_id,
                zona_id,
                operation_id
            ))

            compra_id = cursor.lastrowid
            resultado = {
                "id": compra_id,
                "evento_id": evento_id,
                "tipo": "no_numerada",
                "asiento_id": None,
                "zona_id": zona_id,
                "operation_id": operation_id,
                "idempotente": False
            }

        conexion.commit()
        return "creada", resultado

    except (LookupError, ValueError):
        conexion.rollback()
        raise

    except sqlite3.IntegrityError as error:
        conexion.rollback()
        raise ValueError("No se pudo registrar la compra") from error

    finally:
        conexion.close()
