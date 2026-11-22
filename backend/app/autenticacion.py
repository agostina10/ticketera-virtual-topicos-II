from .usuarios import RolUsuario


def validar_rol(rol):
    if rol in RolUsuario._value2member_map_:
        return "Rol válido"
    else:
        return "Rol no válido"