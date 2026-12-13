from flask import Blueprint, g, render_template

from controllers.auth_controller import login_requerido
from models import area_model

home = Blueprint("home", __name__)


@home.route("/")
def portada():
    return render_template("portada.html")


@home.route("/panel")
@login_requerido
def panel():
    if g.usuario["rol"] == "admin":
        return render_template("panel_admin.html", resumen=area_model.resumen())
    return render_template("panel_usuario.html", areas=area_model.areas_de_usuario(g.usuario["id"]))
