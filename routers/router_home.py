from flask import Blueprint, g, redirect, render_template, url_for

from controllers.auth_controller import login_requerido
from models import acceso_model, area_model

home = Blueprint("home", __name__)


@home.route("/")
def portada():
    return redirect(url_for("auth.login"))


@home.route("/panel")
@login_requerido
def panel():
    if g.usuario["rol"] == "admin":
        return render_template(
            "panel_admin.html",
            resumen=area_model.resumen(),
            areas=area_model.estado_areas(),
            movimientos=area_model.ultimos_movimientos(),
        )
    return render_template("panel_usuario.html", areas=acceso_model.areas_con_permiso(g.usuario["id"]))
