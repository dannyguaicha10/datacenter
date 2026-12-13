from getpass import getpass

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

from models import usuario_model  # noqa: E402

nombre = input("Nombre completo: ").strip()
usuario = input("Usuario: ").strip()
clave = getpass("Clave (mínimo 8 caracteres, no se ve al escribir): ")

if not nombre or not 3 <= len(usuario) <= 30 or not 8 <= len(clave) <= 128:
    raise SystemExit("Datos no válidos: usuario de 3 a 30 caracteres y clave de 8 o más.")
if usuario_model.buscar_por_usuario(usuario):
    raise SystemExit("Ese usuario ya existe.")

usuario_model.guardar_admin(nombre, usuario, generate_password_hash(clave))
print("Administrador creado.")
