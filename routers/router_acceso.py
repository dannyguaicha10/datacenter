from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from controllers import acceso_controller
from controllers.auth_controller import login_requerido
from models import acceso_model

acceso = Blueprint("acceso", __name__, url_prefix="/acceso")


@acceso.before_request
@login_requerido
def proteger():
    if g.usuario["rol"] != "usuario":
        abort(403)


def area_o_403(area_id):
    area = acceso_model.area_permitida(g.usuario["id"], area_id)
    if not area:
        abort(403)
    return area


@acceso.route("/<int:area_id>/iniciar", methods=["POST"])
def iniciar(area_id):
    area = acceso_model.area_activa(area_id)
    if not area:
        abort(404)
    if not acceso_model.area_permitida(g.usuario["id"], area_id):
        acceso_model.registrar_sin_permiso(g.usuario["id"], area_id)
        flash(f"No tienes permiso para entrar a {area['nombre']}.", "error")
        return redirect(url_for("home.panel"))
    acceso_controller.iniciar(area_id)
    return redirect(url_for("acceso.validar", area_id=area_id))


@acceso.route("/<int:area_id>", methods=["GET", "POST"])
def validar(area_id):
    area = area_o_403(area_id)
    flujo = acceso_controller.flujo_vigente(area_id)
    if not flujo:
        flash("La solicitud venció. Pulsa Ingresar otra vez.", "error")
        return redirect(url_for("home.panel"))
    if request.method == "POST":
        if flujo["paso"] == "tarjeta":
            error = acceso_controller.validar_tarjeta(
                g.usuario["id"], area_id, request.form.get("tarjeta", "")
            )
        else:
            acceso_id, error = acceso_controller.validar_codigo(
                g.usuario["id"], area_id, request.form.get("codigo", "")
            )
            if acceso_id:
                return redirect(url_for("acceso.luz", acceso_id=acceso_id))
        if error:
            flash(error, "error")
        return redirect(url_for("acceso.validar", area_id=area_id))
    solicitud = acceso_model.solicitud_pendiente(g.usuario["id"], area_id)
    return render_template("acceso.html", area=area, paso=flujo["paso"], solicitud=solicitud)


@acceso.route("/<int:area_id>/solicitar", methods=["POST"])
def solicitar(area_id):
    area_o_403(area_id)
    flujo = acceso_controller.flujo_vigente(area_id)
    # Solo puede pedir código quien ya validó su tarjeta
    if not flujo or flujo["paso"] != "codigo":
        abort(403)
    acceso_model.solicitar_codigo(g.usuario["id"], area_id)
    return redirect(url_for("acceso.validar", area_id=area_id))


@acceso.route("/luz/<int:acceso_id>")
def luz(acceso_id):
    datos = acceso_model.luz(acceso_id, g.usuario["id"])
    if not datos:
        abort(404)
    return render_template("luz.html", datos=datos)
