from conexion.conexionBD import cursor_bd


def resumen():
    with cursor_bd() as cur:
        cur.execute(
            "SELECT "
            "(SELECT COUNT(*) FROM usuarios) AS usuarios, "
            "(SELECT COUNT(*) FROM usuarios WHERE activo) AS usuarios_activos, "
            "(SELECT COUNT(*) FROM usuarios WHERE bloqueado_hasta > NOW()) AS bloqueados, "
            "(SELECT COUNT(*) FROM areas) AS areas, "
            "(SELECT COUNT(*) FROM areas WHERE activa) AS areas_activas, "
            "(SELECT COUNT(*) FROM accesos) AS accesos, "
            "(SELECT COUNT(*) FROM accesos WHERE concedido) AS concedidos, "
            "(SELECT COUNT(*) FROM accesos WHERE NOT concedido) AS denegados, "
            "(SELECT COUNT(*) FROM accesos WHERE concedido AND luz_hasta > NOW()) AS luces_activas, "
            "(SELECT COUNT(*) FROM solicitudes WHERE atendida IS NULL "
            " AND fecha > NOW() - INTERVAL 5 MINUTE) AS pendientes"
        )
        return cur.fetchone()


def estado_areas():
    """Estado actual de cada área: usuarios asignados, accesos y luz en vivo."""
    with cursor_bd() as cur:
        cur.execute(
            "SELECT a.id, a.nombre, a.activa, "
            "(SELECT COUNT(*) FROM usuario_area ua WHERE ua.area_id = a.id) AS usuarios, "
            "(SELECT COUNT(*) FROM accesos x WHERE x.area_id = a.id) AS accesos, "
            "EXISTS(SELECT 1 FROM accesos x WHERE x.area_id = a.id "
            " AND x.concedido AND x.luz_hasta > NOW()) AS luz_activa "
            "FROM areas a ORDER BY a.nombre"
        )
        return cur.fetchall()


def ultimos_movimientos(limite=8):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT x.fecha, u.nombre AS usuario, a.nombre AS area, "
            "x.concedido, x.detalle, COALESCE(x.luz_hasta > NOW(), 0) AS encendida "
            "FROM accesos x JOIN usuarios u ON u.id = x.usuario_id "
            "JOIN areas a ON a.id = x.area_id ORDER BY x.id DESC LIMIT %s",
            (limite,),
        )
        return cur.fetchall()


def listar():
    with cursor_bd() as cur:
        cur.execute("SELECT * FROM areas ORDER BY nombre")
        return cur.fetchall()


def buscar(area_id):
    with cursor_bd() as cur:
        cur.execute("SELECT * FROM areas WHERE id = %s", (area_id,))
        return cur.fetchone()


def guardar(area_id, nombre, descripcion, activa):
    with cursor_bd() as cur:
        if area_id:
            cur.execute(
                "UPDATE areas SET nombre = %s, descripcion = %s, activa = %s WHERE id = %s",
                (nombre, descripcion, activa, area_id),
            )
        else:
            cur.execute(
                "INSERT INTO areas (nombre, descripcion, activa) VALUES (%s, %s, %s)",
                (nombre, descripcion, activa),
            )


def tiene_registros(area_id):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT 1 FROM accesos WHERE area_id = %s UNION ALL "
            "SELECT 1 FROM solicitudes WHERE area_id = %s LIMIT 1",
            (area_id, area_id),
        )
        return cur.fetchone() is not None


def eliminar(area_id):
    with cursor_bd() as cur:
        cur.execute("DELETE FROM areas WHERE id = %s", (area_id,))
