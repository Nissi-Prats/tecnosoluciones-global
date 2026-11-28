import os
import json
from datetime import datetime
from flask import Flask, request, redirect, url_for, session, render_template_string

app = Flask(__name__)
app.secret_key = "clave-secreta-tecnosoluciones-2026"

# Variables de referencia de la arquitectura AWS
RDS_HOST = os.getenv("RDS_HOST", "db-tecnosoluciones.us-east-2.rds.amazonaws.com")
CDN_URL = os.getenv("CDN_URL", "https://dl2iei6r910je.cloudfront.net")
LAMBDA_NAME = os.getenv("LAMBDA_NAME", "procesar-pedido-tecnosoluciones")

# Base de datos simulada en memoria
USUARIOS = {
    "admin@tecnosoluciones.mx": {"password": "admin123", "nombre": "Administrador Nissi", "rol": "Admin"},
    "cliente@tecnosoluciones.mx": {"password": "cliente123", "nombre": "Cliente Demo", "rol": "Cliente"}
}

PRODUCTOS = [
    {"id": 1, "nombre": "Laptop Dell Latitude 5440", "categoria": "Cómputo", "precio": 18500.00, "stock": 14, "imagen": "productos/Producto.png"},
    {"id": 2, "nombre": "Monitor LG UltraGear 27\"", "categoria": "Periféricos", "precio": 5400.00, "stock": 8, "imagen": "productos/Producto.png"},
    {"id": 3, "nombre": "Teclado Mecánico Logitech MX", "categoria": "Accesorios", "precio": 2300.00, "stock": 22, "imagen": "productos/Producto.png"}
]

PEDIDOS = [
    {"folio": "ORD-2026-001", "cliente": "Cliente Demo", "producto": "Laptop Dell Latitude 5440", "cantidad": 1, "total": 18500.00, "fecha": "2026-11-28 10:15", "estado": "Procesado por Lambda"}
]

BASE_HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>TecnoSoluciones Global - Comercio Electrónico</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 0; background: #f4f6f9; color: #222; }
        header { background: #232f3e; color: white; padding: 15px 30px; display: flex; justify-content: space-between; align-items: center; }
        header a { color: #ff9900; text-decoration: none; margin-left: 15px; font-weight: bold; }
        .container { max-width: 960px; margin: 30px auto; padding: 0 20px; }
        .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.08); margin-bottom: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }
        .badge { background: #e1ecf4; color: #39739d; padding: 4px 8px; border-radius: 4px; font-size: 12px; }
        .btn { background: #ff9900; color: #111; border: none; padding: 8px 14px; font-weight: bold; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }
        .btn-sec { background: #e2e8f0; color: #1e293b; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { border-bottom: 1px solid #ddd; padding: 10px; text-align: left; }
        th { background: #f8fafc; }
        input, select { width: 100%; padding: 8px; margin: 6px 0 12px; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; }
        .alert { background: #dcfce7; color: #166534; padding: 10px; border-radius: 4px; margin-bottom: 15px; }
    </style>
</head>
<body>
<header>
    <div><strong>TecnoSoluciones Global</strong> <span class="badge">AWS Cloud Architecture · us-east-2</span></div>
    <nav>
        <a href="/">Catálogo e Inventario</a>
        <a href="/ventas">Ventas y Pedidos</a>
        {% if session.get('usuario') %}
            <a href="/admin">Administrar Productos</a>
            <a href="/logout">Salir ({{ session['usuario'] }})</a>
        {% else %}
            <a href="/login">Iniciar Sesión / Registro</a>
        {% endif %}
    </nav>
</header>
<div class="container">
    {% if mensaje %}<div class="alert">{{ mensaje }}</div>{% endif %}
    {{ contenido | safe }}
</div>
</body>
</html>
"""

@app.route("/")
def index():
    cards = ""
    for p in PRODUCTOS:
        cards += f"""
        <div class="card">
            <span class="badge">{p['categoria']}</span>
            <h3>{p['nombre']}</h3>
            <p><strong>Precio:</strong> ${p['precio']:,.2f} MXN</p>
            <p><strong>Inventario disponible:</strong> {p['stock']} unidades</p>
            <p><small>Ruta S3/CDN: <code>{CDN_URL}/{p['imagen']}</code></small></p>
            <form action="/pedido/{p['id']}" method="post">
                <button class="btn" type="submit">Comprar 1 unidad (Lambda)</button>
            </form>
        </div>
        """
    contenido = f"""
    <div class="card">
        <h2>Catálogo de Productos e Inventario en Tiempo Real</h2>
        <p>Conectado a arquitectura distribuida (RDS: <code>{RDS_HOST}</code> | CDN: <code>{CDN_URL}</code>)</p>
    </div>
    <div class="grid">{cards}</div>
    """
    return render_template_string(BASE_HTML, contenido=contenido, mensaje=request.args.get("msg"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        accion = request.form.get("accion")
        correo = request.form.get("correo", "").strip()
        password = request.form.get("password", "").strip()
        if accion == "registro":
            nombre = request.form.get("nombre", "Nuevo Usuario").strip()
            USUARIOS[correo] = {"password": password, "nombre": nombre, "rol": "Cliente"}
            session["usuario"] = nombre
            return redirect(url_for("index", msg=f"Usuario {nombre} registrado e iniciado correctamente."))
        user = USUARIOS.get(correo)
        if user and user["password"] == password:
            session["usuario"] = user["nombre"]
            return redirect(url_for("index", msg=f"Bienvenido, {user['nombre']}."))
        return render_template_string(BASE_HTML, contenido=FORM_LOGIN, mensaje="Credenciales incorrectas.")
    return render_template_string(BASE_HTML, contenido=FORM_LOGIN)

FORM_LOGIN = """
<div class="grid">
    <div class="card">
        <h3>Iniciar Sesión</h3>
        <form method="post">
            <input type="hidden" name="accion" value="login">
            <label>Correo electrónico:</label>
            <input type="email" name="correo" value="admin@tecnosoluciones.mx" required>
            <label>Contraseña:</label>
            <input type="password" name="password" value="admin123" required>
            <button class="btn" type="submit">Ingresar</button>
        </form>
    </div>
    <div class="card">
        <h3>Registrar Nuevo Cliente</h3>
        <form method="post">
            <input type="hidden" name="accion" value="registro">
            <label>Nombre completo:</label>
            <input type="text" name="nombre" placeholder="Ej. Laura Pérez" required>
            <label>Correo electrónico:</label>
            <input type="email" name="correo" placeholder="laura@correo.com" required>
            <label>Contraseña:</label>
            <input type="password" name="password" required>
            <button class="btn btn-sec" type="submit">Crear Cuenta</button>
        </form>
    </div>
</div>
"""

@app.route("/logout")
def logout():
    session.pop("usuario", None)
    return redirect(url_for("index", msg="Sesión cerrada."))

@app.route("/pedido/<int:prod_id>", methods=["POST"])
def registrar_pedido(prod_id):
    prod = next((p for p in PRODUCTOS if p["id"] == prod_id), None)
    if not prod or prod["stock"] <= 0:
        return redirect(url_for("index", msg="Sin existencias disponibles."))
    prod["stock"] -= 1
    folio = f"ORD-2026-00{len(PEDIDOS) + 1}"
    cliente = session.get("usuario", "Cliente Invitado")
    PEDIDOS.append({
        "folio": folio,
        "cliente": cliente,
        "producto": prod["nombre"],
        "cantidad": 1,
        "total": prod["precio"],
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "estado": f"Procesado ({LAMBDA_NAME})"
    })
    return redirect(url_for("ventas", msg=f"Pedido {folio} registrado e inventario actualizado."))

@app.route("/ventas")
def ventas():
    filas = ""
    total_ingresos = sum(p["total"] for p in PEDIDOS)
    for ped in PEDIDOS:
        filas += f"<tr><td>{ped['folio']}</td><td>{ped['fecha']}</td><td>{ped['cliente']}</td><td>{ped['producto']}</td><td>${ped['total']:,.2f}</td><td><span class='badge'>{ped['estado']}</span></td></tr>"
    contenido = f"""
    <div class="card">
        <h2>Consulta de Información de Ventas y Pedidos</h2>
        <p><strong>Total de pedidos registrados:</strong> {len(PEDIDOS)} | <strong>Ingresos acumulados:</strong> ${total_ingresos:,.2f} MXN</p>
        <table>
            <thead><tr><th>Folio</th><th>Fecha</th><th>Cliente</th><th>Producto</th><th>Total</th><th>Estado</th></tr></thead>
            <tbody>{filas}</tbody>
        </table>
    </div>
    """
    return render_template_string(BASE_HTML, contenido=contenido, mensaje=request.args.get("msg"))

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("usuario"):
        return redirect(url_for("login", msg="Inicia sesión para administrar productos."))
    if request.method == "POST":
        nuevo_id = len(PRODUCTOS) + 1
        PRODUCTOS.append({
            "id": nuevo_id,
            "nombre": request.form["nombre"],
            "categoria": request.form["categoria"],
            "precio": float(request.form["precio"]),
            "stock": int(request.form["stock"]),
            "imagen": request.form["imagen"] or "productos/Producto.png"
        })
        return redirect(url_for("index", msg="Producto agregado al catálogo e inventario."))
    contenido = """
    <div class="card">
        <h2>Administración Básica de Productos</h2>
        <form method="post">
            <label>Nombre del producto:</label>
            <input type="text" name="nombre" placeholder="Ej. SSD Kingston NV2 1TB" required>
            <label>Categoría:</label>
            <select name="categoria"><option>Cómputo</option><option>Periféricos</option><option>Accesorios</option><option>Almacenamiento</option></select>
            <label>Precio (MXN):</label>
            <input type="number" step="0.01" name="precio" placeholder="1450.00" required>
            <label>Stock inicial:</label>
            <input type="number" name="stock" value="10" required>
            <label>Ruta de imagen en Bucket S3 / CloudFront:</label>
            <input type="text" name="imagen" value="productos/Producto.png">
            <button class="btn" type="submit">Guardar Producto</button>
        </form>
    </div>
    """
    return render_template_string(BASE_HTML, contenido=contenido)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)