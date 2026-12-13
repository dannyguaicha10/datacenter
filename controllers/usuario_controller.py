import re

from mysql.connector import IntegrityError
from werkzeug.security import generate_password_hash

from models import area_model, usuario_model


def leer_formulario(form):
    return {
        "nombre": " ".join(form.get("nombre", "").split()),
        "usuario": form.get("usuario", "").strip(),
        "rol": form.get("rol", "usuario"),
        "tarjeta": form.get("tarjeta", "").strip().upper() or None,
        "activo": "activo" in form,
        "areas": [int(a) for a in form.getlist("areas") if a.isdecimal()],
    }


def validar(usuario_id, datos, clave, admin_actual):
    if not 3 <= len(datos["nombre"]) <= 80:
        return "El nombre debe tener entre 3 y 80 caracteres."
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,30}", datos["usuario"]):
        return "Usuario: de 3 a 30 letras, números, punto o guion, sin espacios."
    if datos["rol"] not in ("admin", "usuario"):
        return "Rol no válido."
    if datos["tarjeta"] and not re.fullmatch(r"[A-Z0-9-]{4,30}", datos["tarjeta"]):
        return "Tarjeta: de 4 a 30 letras, números o guiones."
    if datos["rol"] == "usuario" and not datos["tarjeta"]:
        return "Un usuario necesita código de tarjeta."
    if not usuario_id and not clave:
        return "Escribe una clave."
    if clave and not 8 <= len(clave) <= 128:
        return "La clave debe tener entre 8 y 128 caracteres."
    if usuario_id == admin_actual and (datos["rol"] != "admin" or not datos["activo"]):
        return "No puedes desactivarte ni quitarte el rol de administrador."
    return ""


def guardar(usuario_id, datos, clave, admin_actual):
    error = validar(usuario_id, datos, clave, admin_actual)
    if error:
        return error
    validas = {a["id"] for a in area_model.listar()}
    areas = set(datos["areas"]) & validas if datos["rol"] == "usuario" else set()
    try:
        usuario_model.guardar(
            usuario_id, datos, generate_password_hash(clave) if clave else None, areas
        )
    except IntegrityError:
        return "Ese usuario o esa tarjeta ya están registrados."
    return ""


def eliminar(usuario_id, admin_actual):
    if usuario_id == admin_actual:
        return "No puedes eliminar tu propia cuenta."
    if usuario_model.tiene_registros(usuario_id):
        return "Este usuario tiene registros de acceso. Desactívalo en lugar de eliminarlo."
    usuario_model.eliminar(usuario_id)
    return ""
