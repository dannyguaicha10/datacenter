from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from controllers import area_controller, usuario_controller
from controllers.auth_controller import admin_requerido
from models import acceso_model, area_model, usuario_model

admin = Blueprint("admin", __name__, url_prefix="/admin")


@admin.before_request
@admin_requerido
def proteger():
    """Todas las rutas de este módulo exigen ser administrador."""


def resultado(error, exito, destino):
    flash(error or exito, "error" if error else "ok")
    return redirect(url_for(destino))


@admin.route("/areas")
def areas():
    return render_template("areas.html", areas=area_model.listar())


@admin.route("/areas/nueva", methods=["GET", "POST"])
@admin.route("/areas/<int:area_id>", methods=["GET", "POST"])
def area_form(area_id=None):
    area = area_model.buscar(area_id) if area_id else {"activa": True}
    if not area:
        abort(404)
    if request.method == "POST":
        area = area_controller.leer_formulario(request.form)
        error = area_controller.guardar(area_id, area)
        if not error:
            return resultado("", "Área guardada.", "admin.areas")
        flash(error, "error")
    return render_template("area_form.html", area=area, nueva=not area_id)


@admin.route("/areas/<int:area_id>/eliminar", methods=["POST"])
def area_eliminar(area_id):
    return resultado(area_controller.eliminar(area_id), "Área eliminada.", "admin.areas")


@admin.route("/usuarios")
def usuarios():
    return render_template("usuarios.html", usuarios=usuario_model.listar())


@admin.route("/usuarios/nuevo", methods=["GET", "POST"])
@admin.route("/usuarios/<int:usuario_id>", methods=["GET", "POST"])
def usuario_form(usuario_id=None):
    if usuario_id:
        cuenta = usuario_model.buscar_para_editar(usuario_id)
    else:
        cuenta = {"rol": "usuario", "activo": True, "areas": []}
    if not cuenta:
        abort(404)
    if request.method == "POST":
        cuenta = usuario_controller.leer_formulario(request.form)
        error = usuario_controller.guardar(
            usuario_id, cuenta, request.form.get("clave", ""), g.usuario["id"]
        )
        if not error:
            return resultado("", "Usuario guardado.", "admin.usuarios")
        flash(error, "error")
    return render_template(
        "usuario_form.html", cuenta=cuenta, nuevo=not usuario_id, areas=area_model.listar()
    )


@admin.route("/usuarios/<int:usuario_id>/eliminar", methods=["POST"])
def usuario_eliminar(usuario_id):
    error = usuario_controller.eliminar(usuario_id, g.usuario["id"])
    return resultado(error, "Usuario eliminado.", "admin.usuarios")


@admin.route("/codigo", methods=["GET", "POST"])
def codigo():
    permisos = acceso_model.permisos()
    if request.method == "POST":
        elegido = request.form.get("permiso", "")
        # Solo se acepta un par usuario-área que exista de verdad
        for p in permisos:
            if elegido == f"{p['usuario_id']}-{p['area_id']}":
                session["codigo_id"] = acceso_model.crear_codigo(p["usuario_id"], p["area_id"])
                break
        else:
            flash("Elige un usuario y un área de la lista.", "error")
        return redirect(url_for("admin.codigo"))
    generado = None
    if "codigo_id" in session:
        generado = acceso_model.codigo_vigente(session["codigo_id"])
    return render_template(
        "codigo.html",
        permisos=permisos,
        generado=generado,
        solicitudes=acceso_model.solicitudes_pendientes(),
    )


@admin.route("/solicitudes")
def solicitudes():
    """Fragmento que la pantalla del administrador consulta cada pocos segundos."""
    return render_template("_solicitudes.html", solicitudes=acceso_model.solicitudes_pendientes())


@admin.route("/registros")
def registros():
    filtros = {
        "usuario": request.args.get("usuario", "").strip(),
        "area_id": request.args.get("area_id", "").strip(),
        "desde": request.args.get("desde", "").strip(),
        "hasta": request.args.get("hasta", "").strip(),
    }
    return render_template(
        "registros.html",
        registros=acceso_model.registros(filtros),
        solicitudes=acceso_model.historial_solicitudes(filtros),
        areas=area_model.listar(),
        filtros=filtros,
    )
