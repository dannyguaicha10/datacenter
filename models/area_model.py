from conexion.conexionBD import cursor_bd


def areas_de_usuario(usuario_id):
    with cursor_bd() as cur:
        cur.execute(
            "SELECT a.id, a.nombre, a.descripcion FROM areas a "
            "JOIN usuario_area ua ON ua.area_id = a.id "
            "WHERE ua.usuario_id = %s AND a.activa ORDER BY a.nombre",
            (usuario_id,),
        )
        return cur.fetchall()


def resumen():
    with cursor_bd() as cur:
        cur.execute(
            "SELECT (SELECT COUNT(*) FROM usuarios) AS usuarios, "
            "(SELECT COUNT(*) FROM areas) AS areas, "
            "(SELECT COUNT(*) FROM accesos) AS accesos"
        )
        return cur.fetchone()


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
        cur.execute("SELECT 1 FROM accesos WHERE area_id = %s LIMIT 1", (area_id,))
        return cur.fetchone() is not None


def eliminar(area_id):
    with cursor_bd() as cur:
        cur.execute("DELETE FROM areas WHERE id = %s", (area_id,))
