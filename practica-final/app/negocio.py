import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ES_MYSQL = os.environ.get("TEC_MODO", "local") == "aws"


class Regla(ValueError):
    """Acción que el usuario puede corregir."""


def conectar():
    if ES_MYSQL:
        import pymysql
        return pymysql.connect(
            host=os.environ["RDS_HOST"], user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"], database="tecnosoluciones",
            charset="utf8mb4", autocommit=False, connect_timeout=8,
            read_timeout=18, write_timeout=18, cursorclass=pymysql.cursors.DictCursor,
            ssl_ca=os.environ.get("RDS_CA", "/certificados/rds.pem"),
            ssl_verify_cert=True, ssl_verify_identity=True,
        )
    ruta = Path(os.environ.get("TEC_SQLITE", "datos/tienda.sqlite"))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(ruta, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


@contextmanager
def sesion(escritura=False):
    db = conectar()
    try:
        if escritura and not ES_MYSQL:
            db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def ejecutar(db, sql, valores=()):
    cur = db.cursor()
    try:
        cur.execute(sql.replace("?", "%s") if ES_MYSQL else sql, valores)
        return cur
    except Exception:
        cur.close()
        raise


def cambio(db, sql, valores=()):
    cur = ejecutar(db, sql, valores)
    try:
        return cur.rowcount
    finally:
        cur.close()


def filas(db, sql, valores=()):
    cur = ejecutar(db, sql, valores)
    try:
        return [dict(x) for x in cur.fetchall()]
    finally:
        cur.close()


def uno(db, sql, valores=()):
    lista = filas(db, sql, valores)
    return lista[0] if lista else None


def consultar(sql, valores=()):
    with sesion() as db:
        return filas(db, sql, valores)


def hash_clave(clave):
    sal = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), 600_000)
    return sal + ":" + digest.hex()


def comprobar_clave(clave, guardado):
    sal, digest = guardado.split(":", 1)
    real = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), 600_000)
    return hmac.compare_digest(real.hex(), digest)


def inicializar(admin_clave):
    with sesion() as db:
        for archivo in ["esquema.sql", "datos.sql"]:
            sql = (RAIZ / "db" / archivo).read_text(encoding="utf-8")
            if archivo == "datos.sql" and not ES_MYSQL:
                sql = sql.replace("INSERT IGNORE INTO", "INSERT OR IGNORE INTO")
            for orden in sql.split(";"):
                if orden.strip():
                    cambio(db, orden)
        if not uno(db, "SELECT id FROM usuarios WHERE correo=?", ("admin@tecno.example",)):
            nuevo_usuario(db, "Administración", "admin@tecno.example", admin_clave, "admin")


def es_duplicado(error):
    if isinstance(error, sqlite3.IntegrityError):
        return getattr(error, "sqlite_errorname", "") in {
            "SQLITE_CONSTRAINT_UNIQUE", "SQLITE_CONSTRAINT_PRIMARYKEY"
        }
    return bool(error.args and error.args[0] == 1062)


def nuevo_usuario(db, nombre, correo, clave, rol="cliente"):
    nombre, correo = nombre.strip(), correo.strip().lower()
    if not 1 <= len(nombre) <= 80 or len(correo) > 160 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
        raise Regla("Revisa el nombre y el correo.")
    if not 10 <= len(clave) <= 128:
        raise Regla("Usa una contraseña de 10 a 128 caracteres.")
    try:
        cambio(db, "INSERT INTO usuarios (id,nombre,correo,clave_hash,rol) VALUES (?,?,?,?,?)",
               (uuid.uuid4().hex, nombre, correo, hash_clave(clave), rol))
    except Exception as error:
        if es_duplicado(error):
            raise Regla("Este correo ya está registrado.") from error
        raise


def catalogo(sucursal):
    return consultar("""SELECT p.sku,p.nombre,p.imagen,p.precio_centavos,i.existencias
        FROM inventario i JOIN productos p ON p.sku=i.sku
        WHERE i.sucursal_id=? ORDER BY p.sku""", (sucursal,))


def validar_previo(previo, usuario, sucursal, sku, cantidad):
    if (previo["usuario_id"], previo["sucursal_id"], previo["sku"], previo["cantidad"]) != (usuario, sucursal, sku, cantidad):
        raise Regla("Este folio corresponde a otra operación.")
    return previo["folio"]


def pedido_previo(db, folio):
    return uno(db, """SELECT p.folio,p.usuario_id,p.sucursal_id,d.sku,d.cantidad
        FROM pedidos p JOIN detalle_pedido d ON d.folio=p.folio WHERE p.folio=?""", (folio,))


def registrar_pedido(usuario, sucursal, sku, cantidad, folio, calcular):
    if not re.fullmatch(r"[0-9a-f]{32}", folio) or not 1 <= cantidad <= 1000:
        raise Regla("Revisa el folio y la cantidad.")
    try:
        with sesion(escritura=True) as db:
            previo = pedido_previo(db, folio)
            if previo:
                return validar_previo(previo, usuario, sucursal, sku, cantidad)
            prod = uno(db, "SELECT precio_centavos FROM productos WHERE sku=?", (sku,))
            if not prod:
                raise Regla("Producto inexistente.")
            precio = prod["precio_centavos"]
            total = calcular(precio, cantidad)
            if type(total) is not int or total != precio * cantidad:
                raise RuntimeError("El importe recibido no coincide con el pedido.")
            fecha = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            cambio(db, "INSERT INTO pedidos (folio,usuario_id,sucursal_id,fecha_utc,total_centavos) VALUES (?,?,?,?,?)",
                   (folio, usuario, sucursal, fecha, total))
            n = cambio(db, """UPDATE inventario SET existencias=existencias-?
                WHERE sucursal_id=? AND sku=? AND existencias>=?""", (cantidad,sucursal,sku,cantidad))
            if n != 1:
                raise Regla("Existencias insuficientes en esta sucursal.")
            cambio(db, "INSERT INTO detalle_pedido (folio,sku,cantidad,precio_centavos) VALUES (?,?,?,?)",
                   (folio, sku, cantidad, precio))
    except Exception as error:
        if not es_duplicado(error):
            raise
        with sesion() as db:
            previo = pedido_previo(db, folio)
            if previo:
                return validar_previo(previo, usuario, sucursal, sku, cantidad)
        raise
    return folio


def guardar_producto(sku, nombre, precio, imagen):
    if not re.fullmatch(r"[A-Z0-9-]{2,24}", sku) or not 1 <= len(nombre) <= 90 or not 1 <= precio <= 2_000_000:
        raise Regla("Revisa el SKU, nombre y precio (máximo $20,000).")
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.(png|jpg|jpeg|webp)", imagen) or len(imagen)>120:
        raise Regla("Usa un nombre de imagen válido de la carpeta productos.")
    with sesion() as db:
        if uno(db,"SELECT sku FROM productos WHERE sku=?", (sku,)):
            cambio(db,"UPDATE productos SET nombre=?,precio_centavos=?,imagen=? WHERE sku=?", (nombre,precio,imagen,sku))
        else:
            cambio(db,"INSERT INTO productos (sku,nombre,precio_centavos,imagen) VALUES (?,?,?,?)", (sku,nombre,precio,imagen))
            for s in filas(db,"SELECT id FROM sucursales"):
                cambio(db,"INSERT INTO inventario (sucursal_id,sku,existencias) VALUES (?,?,0)",(s["id"],sku))


def ajustar_stock(sucursal, sku, nuevo):
    if not 0 <= nuevo <= 1_000_000:
        raise Regla("La existencia debe estar entre 0 y 1,000,000.")
    with sesion() as db:
        if not uno(db,"SELECT sku FROM inventario WHERE sucursal_id=? AND sku=?", (sucursal,sku)):
            raise Regla("La combinación de sucursal y producto no existe.")
        cambio(db,"UPDATE inventario SET existencias=? WHERE sucursal_id=? AND sku=?", (nuevo,sucursal,sku))


def ventas(usuario=None):
    sql = """SELECT p.folio,p.fecha_utc,s.nombre AS sucursal,pr.nombre AS producto,
        d.cantidad,d.precio_centavos,p.total_centavos FROM pedidos p
        JOIN detalle_pedido d ON p.folio=d.folio JOIN productos pr ON pr.sku=d.sku
        JOIN sucursales s ON s.id=p.sucursal_id"""
    if usuario:
        return consultar(sql+" WHERE p.usuario_id=? ORDER BY p.fecha_utc DESC,p.folio", (usuario,))
    return consultar(sql+" ORDER BY p.fecha_utc DESC,p.folio")


def existencias():
    return consultar("""SELECT s.nombre AS sucursal,p.nombre AS producto,p.sku,i.existencias
        FROM inventario i JOIN sucursales s ON s.id=i.sucursal_id
        JOIN productos p ON p.sku=i.sku ORDER BY s.nombre,p.sku""")
