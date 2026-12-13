from mysql.connector import IntegrityError

from models import area_model


def leer_formulario(form):
    return {
        "nombre": " ".join(form.get("nombre", "").split()),
        "descripcion": form.get("descripcion", "").strip(),
        "activa": "activa" in form,
    }


def guardar(area_id, datos):
    """Devuelve un mensaje de error, o "" si se guardó."""
    if not 3 <= len(datos["nombre"]) <= 60:
        return "El nombre debe tener entre 3 y 60 caracteres."
    if len(datos["descripcion"]) > 150:
        return "La descripción admite hasta 150 caracteres."
    try:
        area_model.guardar(area_id, **datos)
    except IntegrityError:
        return "Ya existe un área con ese nombre."
    return ""


def eliminar(area_id):
    if area_model.tiene_registros(area_id):
        return "Esta área tiene registros de acceso. Desactívala en lugar de eliminarla."
    area_model.eliminar(area_id)
    return ""
