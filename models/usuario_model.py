from conexion.conexionBD import cursor_bd

MAX_INTENTOS = 5
MINUTOS_BLOQUEO = 5


def buscar_por_usuario(usuario):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT *, COALESCE(bloqueado_hasta > NOW(), 0) AS bloqueado "
            "FROM usuarios WHERE usuario = %s",
            (usuario,),
        )
        return cur.fetchone()


def buscar_por_id(usuario_id):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT id, nombre, usuario, rol FROM usuarios WHERE id = %s AND activo",
            (usuario_id,),
        )
        return cur.fetchone()


def registrar_fallo(usuario_id):
    # MySQL aplica las asignaciones de izquierda a derecha
    with cursor_bd() as cur:
        cur.execute(
            "UPDATE usuarios SET intentos_fallidos = intentos_fallidos + 1, "
            "bloqueado_hasta = IF(intentos_fallidos >= %s, NOW() + INTERVAL %s MINUTE, NULL), "
            "intentos_fallidos = IF(intentos_fallidos >= %s, 0, intentos_fallidos) "
            "WHERE id = %s",
            (MAX_INTENTOS, MINUTOS_BLOQUEO, MAX_INTENTOS, usuario_id),
        )


def limpiar_fallos(usuario_id):
    with cursor_bd() as cur:
        cur.execute(
            "UPDATE usuarios SET intentos_fallidos = 0, bloqueado_hasta = NULL WHERE id = %s",
            (usuario_id,),
        )


def guardar_admin(nombre, usuario, clave_cifrada):
    with cursor_bd() as cur:
        cur.execute(
            "INSERT INTO usuarios (nombre, usuario, clave, rol) VALUES (%s, %s, %s, 'admin')",
            (nombre, usuario, clave_cifrada),
        )


def listar():
    with cursor_bd() as cur:
        cur.execute(
            "SELECT u.id, u.nombre, u.usuario, u.rol, u.tarjeta, u.activo, "
            "GROUP_CONCAT(a.nombre ORDER BY a.nombre SEPARATOR ', ') AS areas "
            "FROM usuarios u "
            "LEFT JOIN usuario_area ua ON ua.usuario_id = u.id "
            "LEFT JOIN areas a ON a.id = ua.area_id "
            "GROUP BY u.id ORDER BY u.nombre"
        )
        return cur.fetchall()


def buscar_para_editar(usuario_id):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT id, nombre, usuario, rol, tarjeta, activo FROM usuarios WHERE id = %s",
            (usuario_id,),
        )
        cuenta = cur.fetchone()
        if cuenta:
            cur.execute("SELECT area_id FROM usuario_area WHERE usuario_id = %s", (usuario_id,))
            cuenta["areas"] = [fila["area_id"] for fila in cur.fetchall()]
        return cuenta


def guardar(usuario_id, datos, clave_cifrada, areas):
    """Guarda el usuario y sus áreas en una sola transacción."""
    campos = (datos["nombre"], datos["usuario"], datos["rol"], datos["tarjeta"], datos["activo"])
    with cursor_bd() as cur:
        if usuario_id:
            cur.execute(
                "UPDATE usuarios SET nombre = %s, usuario = %s, rol = %s, tarjeta = %s, "
                "activo = %s WHERE id = %s",
                campos + (usuario_id,),
            )
            if clave_cifrada:
                cur.execute(
                    "UPDATE usuarios SET clave = %s, intentos_fallidos = 0, "
                    "bloqueado_hasta = NULL WHERE id = %s",
                    (clave_cifrada, usuario_id),
                )
        else:
            cur.execute(
                "INSERT INTO usuarios (nombre, usuario, rol, tarjeta, activo, clave) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                campos + (clave_cifrada,),
            )
            usuario_id = cur.lastrowid
        cur.execute("DELETE FROM usuario_area WHERE usuario_id = %s", (usuario_id,))
        for area_id in areas:
            cur.execute(
                "INSERT INTO usuario_area (usuario_id, area_id) VALUES (%s, %s)",
                (usuario_id, area_id),
            )


def tiene_registros(usuario_id):
    with cursor_bd() as cur:
        cur.execute("SELECT 1 FROM accesos WHERE usuario_id = %s UNION ALL "
            "SELECT 1 FROM solicitudes WHERE usuario_id = %s LIMIT 1",
            (usuario_id, usuario_id),)
        return cur.fetchone() is not None


def eliminar(usuario_id):
    with cursor_bd() as cur:
        cur.execute("DELETE FROM usuarios WHERE id = %s", (usuario_id,))
