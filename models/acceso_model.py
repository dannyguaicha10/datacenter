import secrets

from conexion.conexionBD import cursor_bd

MINUTOS_CODIGO = 1
MINUTOS_LUZ = 1
MAX_FALLOS = 5
MINUTOS_BLOQUEO = 5


def area_permitida(usuario_id, area_id):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT a.id, a.nombre FROM areas a JOIN usuario_area ua ON ua.area_id = a.id "
            "WHERE ua.usuario_id = %s AND a.id = %s AND a.activa",
            (usuario_id, area_id),
        )
        return cur.fetchone()


def tarjeta_de(usuario_id):
    with cursor_bd() as cur:
        cur.execute("SELECT tarjeta FROM usuarios WHERE id = %s", (usuario_id,))
        fila = cur.fetchone()
        return fila["tarjeta"] if fila else None


def permisos():
    """Pares usuario-área a los que se les puede generar un código."""
    with cursor_bd() as cur:
        cur.execute(
            "SELECT u.id AS usuario_id, u.nombre AS usuario, a.id AS area_id, a.nombre AS area "
            "FROM usuario_area ua JOIN usuarios u ON u.id = ua.usuario_id "
            "JOIN areas a ON a.id = ua.area_id "
            "WHERE u.activo AND u.rol = 'usuario' AND a.activa ORDER BY u.nombre, a.nombre"
        )
        return cur.fetchall()


def crear_codigo(usuario_id, area_id):
    codigo = f"{secrets.randbelow(10000):04d}"
    with cursor_bd() as cur:
        # Un código nuevo anula los anteriores del mismo usuario y área
        cur.execute(
            "UPDATE codigos SET usado = TRUE WHERE usuario_id = %s AND area_id = %s",
            (usuario_id, area_id),
        )
        cur.execute(
            "INSERT INTO codigos (usuario_id, area_id, codigo, expira) "
            "VALUES (%s, %s, %s, NOW() + INTERVAL %s MINUTE)",
            (usuario_id, area_id, codigo, MINUTOS_CODIGO),
        )
    return codigo


def _bloqueado(cur, usuario_id):
    cur.execute(
        "SELECT COUNT(*) AS fallos FROM accesos WHERE usuario_id = %s AND NOT concedido "
        "AND fecha > NOW() - INTERVAL %s MINUTE",
        (usuario_id, MINUTOS_BLOQUEO),
    )
    return cur.fetchone()["fallos"] >= MAX_FALLOS


def _registrar(cur, usuario_id, area_id, concedido, detalle):
    cur.execute(
        "INSERT INTO accesos (usuario_id, area_id, concedido, detalle, luz_hasta) "
        "VALUES (%s, %s, %s, %s, IF(%s, NOW() + INTERVAL %s MINUTE, NULL))",
        (usuario_id, area_id, concedido, detalle, concedido, MINUTOS_LUZ),
    )
    return cur.lastrowid


def _bloquear_fila(cur, usuario_id):
    # Evita que varios intentos simultáneos se salten el límite
    cur.execute("SELECT id FROM usuarios WHERE id = %s FOR UPDATE", (usuario_id,))
    cur.fetchone()


def revisar_tarjeta(usuario_id, area_id, correcta):
    """Devuelve "bloqueado", "mal" u "ok"."""
    with cursor_bd() as cur:
        _bloquear_fila(cur, usuario_id)
        if _bloqueado(cur, usuario_id):
            return "bloqueado"
        if not correcta:
            _registrar(cur, usuario_id, area_id, False, "Tarjeta incorrecta")
            return "mal"
        return "ok"


def usar_codigo(usuario_id, area_id, codigo):
    """Consume el código. Devuelve (estado, id del acceso)."""
    with cursor_bd() as cur:
        _bloquear_fila(cur, usuario_id)
        if _bloqueado(cur, usuario_id):
            return "bloqueado", None
        cur.execute(
            "UPDATE codigos SET usado = TRUE WHERE usuario_id = %s AND area_id = %s "
            "AND codigo = %s AND NOT usado AND expira > NOW()",
            (usuario_id, area_id, codigo),
        )
        if cur.rowcount != 1:
            _registrar(cur, usuario_id, area_id, False, "Código incorrecto o vencido")
            return "mal", None
        return "ok", _registrar(cur, usuario_id, area_id, True, "Acceso concedido")


def luz(acceso_id, usuario_id):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT a.nombre, GREATEST(TIMESTAMPDIFF(SECOND, NOW(), x.luz_hasta), 0) AS segundos "
            "FROM accesos x JOIN areas a ON a.id = x.area_id "
            "WHERE x.id = %s AND x.usuario_id = %s AND x.concedido",
            (acceso_id, usuario_id),
        )
        return cur.fetchone()


def registros():
    with cursor_bd() as cur:
        cur.execute(
            "SELECT x.fecha, u.nombre AS usuario, a.nombre AS area, x.concedido, x.detalle, "
            "COALESCE(x.luz_hasta > NOW(), 0) AS encendida "
            "FROM accesos x JOIN usuarios u ON u.id = x.usuario_id "
            "JOIN areas a ON a.id = x.area_id ORDER BY x.id DESC LIMIT 100"
        )
        return cur.fetchall()
