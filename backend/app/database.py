
import sqlite3


def conectar():
    conexion = sqlite3.connect("ticketera.db")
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

        # Agregar la columna si la tabla ya existía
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
