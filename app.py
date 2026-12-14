import os
from datetime import timedelta

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, g, render_template, request, session
from flask_wtf.csrf import CSRFError, CSRFProtect

load_dotenv()

from models import usuario_model  # noqa: E402
from routers.router_acceso import acceso  # noqa: E402
from routers.router_admin import admin  # noqa: E402
from routers.router_auth import auth  # noqa: E402
from routers.router_home import home  # noqa: E402

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ["SECRET_KEY"],
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
)
CSRFProtect(app)
app.jinja_env.filters["colorpos"] = lambda texto, n: sum(map(ord, texto or "")) % n

app.register_blueprint(auth)
app.register_blueprint(home)
app.register_blueprint(admin)
app.register_blueprint(acceso)


@app.before_request
def cargar_usuario():
    g.usuario = None
    if request.endpoint != "static" and "usuario_id" in session:
        g.usuario = usuario_model.buscar_por_id(session["usuario_id"])


def pagina_error(codigo, mensaje):
    g.setdefault("usuario", None)
    return render_template("error.html", codigo=codigo, mensaje=mensaje), codigo


@app.errorhandler(403)
def prohibido(_):
    return pagina_error(403, "No tienes permiso para ver esta página.")


@app.errorhandler(404)
def no_encontrado(_):
    return pagina_error(404, "La página no existe.")


@app.errorhandler(CSRFError)
def formulario_vencido(_):
    return pagina_error(400, "El formulario venció. Vuelve a cargar la página.")


@app.errorhandler(mysql.connector.Error)
def error_bd(error):
    app.logger.error("Error de base de datos: %s", error)
    return pagina_error(503, "No se pudo conectar con la base de datos.")
