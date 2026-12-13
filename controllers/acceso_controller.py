import re
import time

from flask import session

from models import acceso_model

SEGUNDOS_FLUJO = 180
BLOQUEADO = "Demasiados intentos fallidos. Espera 5 minutos."


def iniciar(area_id):
    session["flujo"] = {"area": area_id, "paso": "tarjeta", "inicio": time.time()}


def flujo_vigente(area_id):
    """Devuelve el flujo solo si es de esta área y no ha vencido."""
    flujo = session.get("flujo")
    if not flujo or flujo["area"] != area_id or time.time() - flujo["inicio"] > SEGUNDOS_FLUJO:
        session.pop("flujo", None)
        return None
    return flujo


def tarjeta_valida(usuario_id, tarjeta):
    """Punto único de validación: sirve para el teclado y, luego, para el lector RFID."""
    registrada = acceso_model.tarjeta_de(usuario_id)
    return bool(registrada) and tarjeta.strip().upper() == registrada


def validar_tarjeta(usuario_id, area_id, tarjeta):
    estado = acceso_model.revisar_tarjeta(usuario_id, area_id, tarjeta_valida(usuario_id, tarjeta))
    if estado == "ok":
        session["flujo"] = {**session["flujo"], "paso": "codigo"}
        return ""
    return BLOQUEADO if estado == "bloqueado" else "La tarjeta no es correcta."


def validar_codigo(usuario_id, area_id, codigo):
    """Devuelve (id del acceso, mensaje de error)."""
    codigo = codigo.strip()
    if not re.fullmatch(r"[0-9]{4}", codigo):
        return None, "El código tiene 4 dígitos."
    estado, acceso_id = acceso_model.usar_codigo(usuario_id, area_id, codigo)
    if estado == "ok":
        session.pop("flujo", None)
        return acceso_id, ""
    return None, BLOQUEADO if estado == "bloqueado" else "Código incorrecto o vencido."
