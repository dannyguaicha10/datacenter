from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from controllers.auth_controller import iniciar_sesion

auth = Blueprint("auth", __name__)


@auth.route("/login", methods=["GET", "POST"])
def login():
    if g.usuario:
        return redirect(url_for("home.panel"))
    if request.method == "POST":
        correcto, mensaje = iniciar_sesion(
            request.form.get("usuario", ""), request.form.get("clave", "")
        )
        if correcto:
            return redirect(url_for("home.panel"))
        flash(mensaje, "error")
    return render_template("login.html")


@auth.route("/salir", methods=["POST"])
def salir():
    session.clear()
    flash("Sesión cerrada.", "ok")
    return redirect(url_for("auth.login"))
