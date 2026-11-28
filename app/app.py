import os
import json
import boto3
from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

# Variables de entorno conectadas a  infraestructura AWS
RDS_HOST = os.getenv("RDS_HOST", "db-tecnosoluciones.us-east-2.rds.amazonaws.com")
CDN_URL = os.getenv("CDN_URL", "https://dl2iei6r910je.cloudfront.net")
LAMBDA_NAME = os.getenv("LAMBDA_NAME", "procesar-pedido-tecnosoluciones")
AWS_REGION = os.getenv("AWS_REGION", "us-east-2")

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>TecnoSoluciones Global - Catálogo</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f4f6f9; color: #222; }
        .card { background: white; padding: 20px; border-radius: 8px; max-width: 600px; box-shadow: 0 2px 6px rgba(0,0,0,0.1); }
        button { background: #ff9900; color: #111; border: none; padding: 10px 16px; font-weight: bold; border-radius: 4px; cursor: pointer; }
        .badge { background: #e1ecf4; color: #39739d; padding: 4px 8px; border-radius: 4px; font-size: 12px; }
    </style>
</head>
<body>
    <div class="card">
        <span class="badge">AWS Cloud Architecture · us-east-2</span>
        <h1>TecnoSoluciones Global</h1>
        <p>Servidor activo detrás de <strong>alb-tecnosoluciones</strong>.</p>
        <p>CDN Activo: <code>{{ cdn_url }}</code></p>
        <p>Base de datos RDS: <code>{{ rds_host }}</code></p>
        <form action="/procesar-pedido" method="post">
            <button type="submit">Simular Pedido (Invocar Lambda)</button>
        </form>
    </div>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE, cdn_url=CDN_URL, rds_host=RDS_HOST)

@app.route("/health")
def health():
    return jsonify({"status": "healthy", "service": "tecnosoluciones-web"}), 200

@app.route("/procesar-pedido", methods=["POST"])
def procesar_pedido():
    try:
        client = boto3.client("lambda", region_name=AWS_REGION)
        response = client.invoke(
            FunctionName=LAMBDA_NAME,
            InvocationType="RequestResponse",
            Payload=json.dumps({"pedido_id": "ORD-2026-001", "cliente": "Nissi"})
        )
        resultado = json.loads(response["Payload"].read().decode("utf-8"))
        return jsonify({"mensaje": "Pedido enviado a Lambda", "respuesta_lambda": resultado})
    except Exception as e:
        return jsonify({"mensaje": "Simulación local ejecutada", "detalle": str(e)}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)