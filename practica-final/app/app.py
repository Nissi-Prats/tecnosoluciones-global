import csv
import io
import json
import os
import secrets
import uuid
from decimal import Decimal, InvalidOperation
from functools import lru_cache, wraps

from flask import Flask, Response, abort, flash, jsonify, redirect, render_template, request, session, url_for

import negocio as n
from importe import handler

app = Flask(__name__)
app.secret_key = os.environ["SESION_CLAVE"]
app.config.update(MAX_CONTENT_LENGTH=24_000, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")


def dinero(centavos):
    return "${:,.2f}".format(Decimal(centavos) / 100)


app.jinja_env.filters["dinero"] = dinero


@app.before_request
def comprobar_formulario():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    if request.method == "POST" and not secrets.compare_digest(session["csrf"], request.form.get("csrf","")):
        abort(400, "La sesión del formulario venció. Recarga la página.")


@app.after_request
def cabeceras(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    if request.endpoint != "static":
        resp.headers["Cache-Control"] = "private, no-store"
    return resp


def acceso(admin=False):
    def decorar(func):
        @wraps(func)
        def interno(*args, **kwargs):
            if "uid" not in session:
                return redirect(url_for("login"))
            if admin and session.get("rol") != "admin":
                abort(403)
            return func(*args, **kwargs)
        return interno
    return decorar


@lru_cache(maxsize=2)
def servicio(identificador):
    import boto3
    from botocore.config import Config
    return boto3.client(identificador,region_name=os.environ.get("AWS_REGION","us-east-2"),
                        config=Config(signature_version="s3v4" if identificador=="s3" else "v4",
                                      connect_timeout=4, read_timeout=10, retries={"max_attempts":1}))


def imagen_producto(nombre):
    if n.ES_MYSQL:
        return servicio("s3").generate_presigned_url("get_object",Params={
            "Bucket":os.environ["S3_BUCKET"],"Key":"productos/"+nombre},ExpiresIn=900)
    return url_for("static",filename="productos/"+nombre)


def calcular(precio, cantidad):
    evento={"cantidad":cantidad,"precio_centavos":precio}
    if not n.ES_MYSQL:
        return handler(evento,None)["total_centavos"]
    respuesta=servicio("lambda").invoke(FunctionName=os.environ["LAMBDA_NAME"],
        InvocationType="RequestResponse",Payload=json.dumps(evento).encode("utf-8"))
    if respuesta.get("FunctionError"):
        raise RuntimeError("Lambda devolvió un error de función.")
    return json.load(respuesta["Payload"])["total_centavos"]


def pagina(vista, **contexto):
    return render_template("tienda.html",vista=vista,modo="AWS" if n.ES_MYSQL else "Local",
                           **contexto)


@app.get("/health")
def health():
    try:
        n.consultar("SELECT 1 AS disponible")
        return jsonify(status="healthy", servicio="tecnosoluciones-web", base="conectada")
    except Exception:
        app.logger.exception("Comprobación de base fallida")
        return jsonify(status="error",base="sin conexión"),503


@app.route("/registro", methods=["GET","POST"])
def registro():
    if request.method=="POST":
        try:
            with n.sesion() as db:
                n.nuevo_usuario(db,request.form.get("nombre",""),request.form.get("correo",""),request.form.get("clave",""))
            flash("Registro completo. Inicia sesión.")
            return redirect(url_for("login"))
        except n.Regla as error:
            return pagina("registro",error=str(error)),400
    return pagina("registro")


@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        correo=request.form.get("correo","").strip().lower()
        with n.sesion() as db:
            u=n.uno(db,"SELECT id,nombre,correo,clave_hash,rol FROM usuarios WHERE correo=?", (correo,))
        clave=request.form.get("clave","")
        if not u or len(clave)>128 or not n.comprobar_clave(clave,u["clave_hash"]):
            return pagina("login",error="Revisa el correo y la contraseña."),401
        session.clear()
        session.update(uid=u["id"],nombre=u["nombre"],rol=u["rol"],csrf=secrets.token_urlsafe(24))
        return redirect(url_for("catalogo"))
    return pagina("login")


@app.post("/salir")
def salir():
    session.clear()
    return redirect(url_for("login"))


@app.get("/")
@app.get("/catalogo")
@acceso()
def catalogo():
    sucursal=request.args.get("sucursal","CEN")
    tiendas=n.consultar("SELECT id,nombre FROM sucursales ORDER BY nombre")
    if sucursal not in {s["id"] for s in tiendas}:
        abort(404)
    items=n.catalogo(sucursal)
    for p in items:
        p.update(url=imagen_producto(p["imagen"]),folio=uuid.uuid4().hex)
    return pagina("catalogo",tiendas=tiendas,elegida=sucursal,productos=items)


@app.post("/procesar-pedido")
@acceso()
def procesar_pedido():
    suc=request.form.get("sucursal","")
    try:
        numero=int(request.form.get("cantidad",""))
    except ValueError:
        return pagina("error",error="Escribe una cantidad entera."),400
    try:
        folio=n.registrar_pedido(session["uid"],suc,request.form.get("sku",""),numero,
                                 request.form.get("folio",""),calcular)
        flash("Pedido guardado. Folio "+folio+".")
        return redirect(url_for("pedidos"))
    except n.Regla as error:
        return pagina("error",error=str(error)),409
    except Exception:
        app.logger.exception("No se pudo confirmar el pedido")
        return pagina("error",error="No se confirmó la operación. Revisa Mis pedidos antes de reintentar."),503


@app.get("/pedidos")
@acceso()
def pedidos():
    return pagina("pedidos",ventas=n.ventas(session["uid"]))


@app.route("/administrar",methods=["GET","POST"])
@acceso(admin=True)
def administrar():
    if request.method=="POST":
        try:
            if request.form.get("accion")=="stock":
                n.ajustar_stock(request.form["sucursal"],request.form["sku"],int(request.form["existencias"]))
            elif request.form.get("accion")=="producto":
                precio=Decimal(request.form["precio"])
                if not precio.is_finite() or not 0 < precio <= 20000 or precio*100 != (precio*100).to_integral_value():
                    raise n.Regla("Indica un precio válido con hasta dos decimales.")
                n.guardar_producto(request.form["sku"].strip().upper(),request.form["nombre"].strip(),
                                  int(precio*100),request.form["imagen"])
            else:
                abort(400)
            flash("Cambios guardados.")
        except n.Regla as error:
            flash(str(error))
        except (ValueError, InvalidOperation):
            flash("Revisa los valores numéricos.")
        return redirect(url_for("administrar"))
    return pagina("admin",tiendas=n.consultar("SELECT id,nombre FROM sucursales ORDER BY nombre"),
                  productos=n.consultar("SELECT sku,nombre FROM productos ORDER BY sku"))


@app.get("/tablero")
@acceso(admin=True)
def tablero():
    ventas=n.ventas()
    inv=n.existencias()
    totales={}
    por_producto={}
    for fila in inv:
        totales[fila["sucursal"]]=totales.get(fila["sucursal"],0)+fila["existencias"]
    for fila in ventas:
        por_producto[fila["producto"]]=por_producto.get(fila["producto"],0)+fila["total_centavos"]
    return pagina("tablero",ventas=ventas,inventario=inv,por_sucursal=totales,por_producto=por_producto,
                  maximo=max([1,*totales.values()]),total=sum(x["total_centavos"] for x in ventas))


@app.get("/csv/<tipo>")
@acceso(admin=True)
def exportar(tipo):
    buffer=io.StringIO(newline="")
    archivo=csv.writer(buffer)
    def texto_celda(valor):
        return "'"+valor if valor.lstrip().startswith(("=","+","-","@")) else valor
    if tipo=="ventas":
        archivo.writerow(["Folio","FechaUTC","Sucursal","Producto","Cantidad","PrecioUnitarioMXN","TotalMXN"])
        for f in n.ventas():
            archivo.writerow([f["folio"],f["fecha_utc"],f["sucursal"],texto_celda(f["producto"]),f["cantidad"],
                              f'{Decimal(f["precio_centavos"])/100:.2f}',f'{Decimal(f["total_centavos"])/100:.2f}'])
    elif tipo=="inventario":
        archivo.writerow(["Sucursal","Producto","SKU","Existencias"])
        for f in n.existencias():
            archivo.writerow([f["sucursal"],texto_celda(f["producto"]),f["sku"],f["existencias"]])
    else:
        abort(404)
    return Response(buffer.getvalue().encode("utf-8-sig"),content_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition":f'attachment; filename="{tipo}.csv"'})
