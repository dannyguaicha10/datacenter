import os
from contextlib import contextmanager

import mysql.connector


@contextmanager
def cursor_bd():
    """Entrega un cursor; confirma los cambios si todo sale bien y cierra la conexión."""
    conexion = mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "datacenter_db"),
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
        time_zone="-05:00",  # hora de Ecuador, también en la nube
    )
    try:
        if conexion.is_connected():
            print("Conexión exitosa a la BD")
        cursor = conexion.cursor(dictionary=True)
        yield cursor
        conexion.commit()
        cursor.close()
    finally:
        conexion.close()
