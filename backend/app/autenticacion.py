from fastapi import Depends, HTTPException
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
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_seguridad)
):
    return verificar_token(credenciales.credentials)


def requerir_roles(*roles_permitidos):
    def verificar_permisos(usuario=Depends(obtener_usuario_actual)):
        if usuario["rol"] not in roles_permitidos:
            raise HTTPException(
                status_code=403,
                detail="No tiene permisos para realizar esta acción"
            )

        return usuario

    return verificar_permisos