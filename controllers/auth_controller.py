from functools import wraps

from flask import abort, flash, g, redirect, session, url_for
from werkzeug.security import check_password_hash

from models import usuario_model


def iniciar_sesion(usuario, clave):
    """Devuelve (True, "") o (False, mensaje de error)."""
    usuario = usuario.strip()
    if not usuario or not clave:
        return False, "Escribe tu usuario y tu clave."
    if len(usuario) > 30 or len(clave) > 128:
        return False, "Usuario o clave incorrectos."

    cuenta = usuario_model.buscar_por_usuario(usuario)
    if not cuenta or not cuenta["activo"]:
        return False, "Usuario o clave incorrectos."
    if cuenta["bloqueado"]:
        return False, "Demasiados intentos. Espera unos minutos."
    if not check_password_hash(cuenta["clave"], clave):
        usuario_model.registrar_fallo(cuenta["id"])
        return False, "Usuario o clave incorrectos."

    usuario_model.limpiar_fallos(cuenta["id"])
    session.clear()
    session.permanent = True
    session["usuario_id"] = cuenta["id"]
    return True, ""


def login_requerido(vista):
    @wraps(vista)
    def protegida(*args, **kwargs):
        if not g.usuario:
            flash("Primero inicia sesión.", "error")
            return redirect(url_for("auth.login"))
        return vista(*args, **kwargs)

    return protegida


def admin_requerido(vista):
    @wraps(vista)
    @login_requerido
    def protegida(*args, **kwargs):
        if g.usuario["rol"] != "admin":
            abort(403)
        return vista(*args, **kwargs)

    return protegida
