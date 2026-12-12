from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .usuarios import RolUsuario
from .seguridad import verificar_token


esquema_seguridad = HTTPBearer()


def validar_rol(rol):
    if rol in RolUsuario._value2member_map_:
        return "Rol válido"
    else:
        return "Rol no válido"


def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_seguridad),
    request: Request = None,
):
    usuario_token = verificar_token(credenciales.credentials)
    if request is None or request.app.title != "Ticketera Virtual - API Gateway":
        return usuario_token
    try:
        from gateway.database import obtener_usuario_vigente

        usuario_vigente = obtener_usuario_vigente(int(usuario_token["sub"]))
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail="No se pudo verificar el estado de la cuenta",
        ) from error

    if usuario_vigente is None:
        raise HTTPException(status_code=401, detail="La cuenta ya no existe")
    if not usuario_vigente["activo"]:
        raise HTTPException(status_code=403, detail="La cuenta está desactivada")

    usuario_token["rol"] = usuario_vigente["rol"]
    return usuario_token


def requerir_roles(*roles_permitidos):
    def verificar_permisos(usuario=Depends(obtener_usuario_actual)):
        if usuario["rol"] not in roles_permitidos:
            raise HTTPException(
                status_code=403,
                detail="No tiene permisos para realizar esta acción"
            )

        return usuario

    return verificar_permisos