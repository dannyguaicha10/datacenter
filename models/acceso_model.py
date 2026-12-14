import secrets

from conexion.conexionBD import cursor_bd

MINUTOS_CODIGO = 1
MINUTOS_LUZ = 1
MAX_FALLOS = 5
MINUTOS_BLOQUEO = 5
MINUTOS_SOLICITUD = 5
SIN_PERMISO = "Sin permiso para el área"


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
        codigo_id = cur.lastrowid
        cur.execute(
            "UPDATE solicitudes SET atendida = NOW() "
            "WHERE usuario_id = %s AND area_id = %s AND atendida IS NULL",
            (usuario_id, area_id),
        )
    return codigo_id


def codigo_vigente(codigo_id):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT c.codigo AS numero, u.nombre AS usuario, a.nombre AS area, "
            "TIMESTAMPDIFF(SECOND, NOW(), c.expira) AS segundos "
            "FROM codigos c JOIN usuarios u ON u.id = c.usuario_id "
            "JOIN areas a ON a.id = c.area_id "
            "WHERE c.id = %s AND NOT c.usado AND c.expira > NOW()",
            (codigo_id,),
        )
        return cur.fetchone()


def areas_con_permiso(usuario_id):
    """Todas las áreas activas, marcando cuáles puede usar el usuario."""
    with cursor_bd() as cur:
        cur.execute(
            "SELECT a.id, a.nombre, a.descripcion, ua.usuario_id IS NOT NULL AS permitida "
            "FROM areas a LEFT JOIN usuario_area ua "
            "ON ua.area_id = a.id AND ua.usuario_id = %s "
            "WHERE a.activa ORDER BY a.id",
            (usuario_id,),
        )
        return cur.fetchall()


def area_activa(area_id):
    with cursor_bd() as cur:
        cur.execute("SELECT id, nombre FROM areas WHERE id = %s AND activa", (area_id,))
        return cur.fetchone()


def registrar_sin_permiso(usuario_id, area_id):
    with cursor_bd() as cur:
        _registrar(cur, usuario_id, area_id, False, SIN_PERMISO)


def solicitar_codigo(usuario_id, area_id):
    """Crea la solicitud si no hay otra pendiente y reciente."""
    with cursor_bd() as cur:
        _bloquear_fila(cur, usuario_id)
        if not _pendiente(cur, usuario_id, area_id):
            cur.execute(
                "INSERT INTO solicitudes (usuario_id, area_id) VALUES (%s, %s)",
                (usuario_id, area_id),
            )


def _pendiente(cur, usuario_id, area_id):
    cur.execute(
        "SELECT fecha FROM solicitudes WHERE usuario_id = %s AND area_id = %s "
        "AND atendida IS NULL AND fecha > NOW() - INTERVAL %s MINUTE "
        "ORDER BY id DESC LIMIT 1",
        (usuario_id, area_id, MINUTOS_SOLICITUD),
    )
    return cur.fetchone()


def solicitud_pendiente(usuario_id, area_id):
    with cursor_bd() as cur:
        return _pendiente(cur, usuario_id, area_id)


def solicitudes_pendientes():
    with cursor_bd() as cur:
        cur.execute(
            "SELECT s.usuario_id, s.area_id, s.fecha, u.nombre AS usuario, a.nombre AS area "
            "FROM solicitudes s JOIN usuarios u ON u.id = s.usuario_id "
            "JOIN areas a ON a.id = s.area_id "
            "JOIN usuario_area ua ON ua.usuario_id = s.usuario_id AND ua.area_id = s.area_id "
            "WHERE s.atendida IS NULL AND u.activo AND a.activa "
            "AND s.fecha > NOW() - INTERVAL %s MINUTE ORDER BY s.id",
            (MINUTOS_SOLICITUD,),
        )
        return cur.fetchall()


def _construir_filtros(filtros, alias_fecha):
    filtros = filtros or {}
    condiciones, valores = ["1=1"], []
    if filtros.get("usuario"):
        condiciones.append("u.nombre LIKE %s")
        valores.append(f"%{filtros['usuario']}%")
    if filtros.get("area_id"):
        condiciones.append("a.id = %s")
        valores.append(filtros["area_id"])
    if filtros.get("desde"):
        condiciones.append(f"{alias_fecha} >= %s")
        valores.append(filtros["desde"])
    if filtros.get("hasta"):
        condiciones.append(f"{alias_fecha} < %s + INTERVAL 1 DAY")
        valores.append(filtros["hasta"])
    return " AND ".join(condiciones), valores


def historial_solicitudes(filtros=None):
    where, valores = _construir_filtros(filtros, "s.fecha")
    with cursor_bd() as cur:
        cur.execute(
            "SELECT s.fecha, s.atendida, u.nombre AS usuario, a.nombre AS area "
            "FROM solicitudes s JOIN usuarios u ON u.id = s.usuario_id "
            f"JOIN areas a ON a.id = s.area_id WHERE {where} ORDER BY s.id DESC LIMIT 100",
            valores,
        )
        return cur.fetchall()


def _bloqueado(cur, usuario_id):
    cur.execute(
        "SELECT COUNT(*) AS fallos FROM accesos WHERE usuario_id = %s AND NOT concedido "
        "AND detalle <> %s AND fecha > NOW() - INTERVAL %s MINUTE",
        (usuario_id, SIN_PERMISO, MINUTOS_BLOQUEO),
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


def registros(filtros=None):
    where, valores = _construir_filtros(filtros, "x.fecha")
    with cursor_bd() as cur:
        cur.execute(
            "SELECT x.fecha, u.nombre AS usuario, a.nombre AS area, x.concedido, x.detalle, "
            "COALESCE(x.luz_hasta > NOW(), 0) AS encendida "
            "FROM accesos x JOIN usuarios u ON u.id = x.usuario_id "
            f"JOIN areas a ON a.id = x.area_id WHERE {where} ORDER BY x.id DESC LIMIT 100",
            valores,
        )
        return cur.fetchall()
