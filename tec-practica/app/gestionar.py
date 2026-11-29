import getpass
import os
import sys
from pathlib import Path
import secrets

import negocio as n


def local():
    carpeta = Path(os.environ.get("TEC_DATOS", "datos")).resolve()
    carpeta.mkdir(parents=True, exist_ok=True)
    os.environ["TEC_SQLITE"] = str(carpeta / "tienda.sqlite")
    clave = carpeta / "sesion.key"
    if not clave.exists():
        fd = os.open(clave, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as ar:
            ar.write(secrets.token_hex(32))
    os.environ["SESION_CLAVE"] = clave.read_text().strip()
    nueva = not Path(os.environ["TEC_SQLITE"]).exists()
    # Si un inicio previo quedó a medias, comprueba si ya existe el administrador.
    if not nueva:
        with n.sesion() as db:
            tabla = n.uno(db, "SELECT name FROM sqlite_master WHERE type='table' AND name='usuarios'")
            nueva = not tabla or not n.uno(db,"SELECT id FROM usuarios WHERE correo=?",("admin@tecno.example",))
    pwd = getpass.getpass("Elige contraseña local para admin@tecno.example (10 o más caracteres): ") if nueva else ""
    if nueva and not 10 <= len(pwd) <= 128:
        raise SystemExit("Vuelve a ejecutar y usa entre 10 y 128 caracteres.")
    n.inicializar(pwd)
    from app import app
    print("Tienda local: http://127.0.0.1:8080", flush=True)
    app.run(host="127.0.0.1",port=8080,debug=False,use_reloader=False)


def iniciar_aws():
    if not n.ES_MYSQL:
        raise SystemExit("Se requiere TEC_MODO=aws.")
    n.inicializar(os.environ["ADMIN_CLAVE"])
    clave = os.environ["APP_DB_PASSWORD"]
    with n.sesion() as db:
        n.cambio(db, "CREATE USER IF NOT EXISTS 'tec_app'@? IDENTIFIED BY ?", ("%", clave))
        n.cambio(db, "ALTER USER 'tec_app'@? IDENTIFIED BY ?", ("%", clave))
        n.cambio(db, "GRANT SELECT, INSERT, UPDATE ON tecnosoluciones.* TO 'tec_app'@?", ("%",))
    print("Tablas y catálogo preparados.")


if __name__=="__main__":
    if sys.argv[1:] == ["local"]:
        local()
    elif sys.argv[1:] == ["aws"]:
        iniciar_aws()
    else:
        raise SystemExit("Uso: python app/gestionar.py local|aws")
