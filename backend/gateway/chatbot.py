import json
import os
import unicodedata
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


router = APIRouter(prefix="/chatbot", tags=["Chatbot"])

CATALOGO_URL = os.getenv(
    "CATALOGO_URL", "http://127.0.0.1:8002"
).rstrip("/")

VENTAS_URL = os.getenv(
    "VENTAS_URL", "http://127.0.0.1:8003"
).rstrip("/")

OLLAMA_URL = os.getenv(
    "OLLAMA_URL", "http://127.0.0.1:11434"
).rstrip("/")

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL", "qwen2.5-coder:3b"
)


class ConsultaChatbot(BaseModel):
    mensaje: str = Field(default="", max_length=500)
    ciudad: str | None = None
    categoria: str | None = None
    fecha: str | None = None


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFKD", str(texto or "").lower().strip()
    )
    return "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )


def evento_futuro(evento):
    try:
        fecha = datetime.fromisoformat(
            evento["fecha"].replace("Z", "+00:00")
        )

        if fecha.tzinfo is None:
            fecha = fecha.astimezone()

        return fecha > datetime.now(timezone.utc)

    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def obtener_eventos_disponibles():
    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(
                f"{CATALOGO_URL}/eventos"
            )
            respuesta.raise_for_status()

            eventos = [
                evento
                for evento in respuesta.json()["eventos"]
                if evento_futuro(evento)
                and evento.get("estado", "publicado") == "publicado"
            ]

            disponibilidad = {}

            for inicio in range(0, len(eventos), 100):
                grupo = eventos[inicio:inicio + 100]

                respuesta = cliente.get(
                    f"{VENTAS_URL}/eventos/disponibilidad",
                    params=[
                        ("ids", evento["id"])
                        for evento in grupo
                    ]
                )
                respuesta.raise_for_status()

                disponibilidad.update(
                    respuesta.json()["entradas_disponibles"]
                )

            resultado = []

            for evento in eventos:
                cantidad = disponibilidad[str(evento["id"])]

                if type(cantidad) is not int or cantidad < 0:
                    raise ValueError("Disponibilidad inválida")

                if cantidad > 0:
                    resultado.append({
                        **evento,
                        "disponible": True,
                        "entradas_disponibles": cantidad
                    })

            return resultado

    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=504,
            detail="La consulta de eventos tardó demasiado."
        ) from error

    except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
        raise HTTPException(
            status_code=503,
            detail="No pudimos consultar los eventos disponibles."
        ) from error


def interpretar_mensaje(mensaje, ciudades, categorias):
    prompt = (
        "Interpretá una consulta de búsqueda de eventos. "
        "Respondé únicamente con un objeto JSON con las claves "
        "ciudad, categoria y fecha. "
        "Usá null cuando el usuario no indique un dato. "
        "La fecha debe tener formato YYYY-MM-DD. "
        "No inventes ciudades, categorías ni eventos. "
        f"Ciudades permitidas: {json.dumps(ciudades, ensure_ascii=False)}. "
        f"Categorías permitidas: {json.dumps(categorias, ensure_ascii=False)}. "
        f"Consulta del usuario: {json.dumps(mensaje, ensure_ascii=False)}"
    )

    try:
        respuesta = httpx.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {
                    "temperature": 0,
                    "num_predict": 150
                }
            },
            timeout=120.0
        )

        respuesta.raise_for_status()

        datos = json.loads(
            respuesta.json()["response"]
        )

        if not isinstance(datos, dict):
            raise ValueError("Respuesta inválida")

        return datos

    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=503,
            detail=(
                "El asistente de inteligencia artificial "
                "no está disponible. Podés utilizar las "
                "opciones de búsqueda."
            )
        )


def validar_opcion(valor, opciones):
    if not valor:
        return None

    return next(
        (
            opcion for opcion in opciones
            if normalizar(opcion) == normalizar(valor)
        ),
        None
    )


@router.post("/consultar")
def consultar_chatbot(consulta: ConsultaChatbot):
    eventos = obtener_eventos_disponibles()

    ciudades = sorted({
        evento["ciudad"] for evento in eventos
        if evento.get("ciudad")
    })

    categorias = sorted({
        evento["categoria"] for evento in eventos
        if evento.get("categoria")
    })

    ciudad = consulta.ciudad
    categoria = consulta.categoria
    fecha = consulta.fecha

    if consulta.mensaje.strip():
        interpretacion = interpretar_mensaje(
            consulta.mensaje,
            ciudades,
            categorias
        )

        ciudad = interpretacion.get("ciudad") or ciudad
        categoria = interpretacion.get("categoria") or categoria
        fecha = interpretacion.get("fecha") or fecha

    ciudad = validar_opcion(ciudad, ciudades)
    categoria = validar_opcion(categoria, categorias)

    if fecha:
        try:
            fecha = datetime.strptime(
                fecha, "%Y-%m-%d"
            ).date().isoformat()
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=422,
                detail="La fecha indicada no es válida."
            )

    if not eventos:
        return {
            "mensaje": "Por el momento no hay eventos disponibles.",
            "paso": "resultados",
            "opciones": [],
            "eventos": []
        }

    if not ciudad:
        return {
            "mensaje": "¡Hola! ¿En qué ciudad buscás eventos?",
            "paso": "ciudad",
            "opciones": ciudades,
            "eventos": []
        }

    eventos_ciudad = [
        evento for evento in eventos
        if normalizar(evento["ciudad"]) == normalizar(ciudad)
    ]

    categorias_ciudad = sorted({
        evento["categoria"]
        for evento in eventos_ciudad
    })

    if not categoria:
        return {
            "mensaje": f"¿Qué tipo de evento te gustaría disfrutar en {ciudad}?",
            "paso": "categoria",
            "ciudad": ciudad,
            "fecha": fecha,
            "opciones": categorias_ciudad,
            "eventos": []
        }

    resultados = [
        evento for evento in eventos_ciudad
        if normalizar(evento["categoria"]) == normalizar(categoria)
        and (
            not fecha
            or evento["fecha"].startswith(fecha)
        )
    ]

    resultados.sort(
        key=lambda evento: evento["fecha"]
    )

    return {
        "mensaje": (
            f"Encontré {len(resultados)} eventos para vos."
            if resultados else
            "No encontré eventos que coincidan con tu búsqueda."
        ),
        "paso": "resultados",
        "ciudad": ciudad,
        "categoria": categoria,
        "fecha": fecha,
        "opciones": [],
        "total": len(resultados),
        "eventos": resultados
    }