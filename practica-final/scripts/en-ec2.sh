#!/usr/bin/env bash
set -euo pipefail
umask 077
source /etc/tec-practica/infra.env
export AWS_REGION
trabajo="$HOME/tec-tienda"
secretos="$HOME/.tec-practica"
mkdir -p "$trabajo" "$secretos"
chmod 700 "$secretos"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if ! command -v docker >/dev/null; then sudo dnf install -y docker; fi
sudo systemctl enable --now docker
aws s3 cp "s3://$S3_BUCKET/instalar/tienda.tar.gz" "$tmp/tienda.tar.gz" --only-show-errors
tar -xzf "$tmp/tienda.tar.gz" -C "$trabajo"
cd "$trabajo"
# El contexto debe ser legible por el usuario sin privilegios dentro de la imagen.
chmod -R a+rX app db
curl -fsSL --retry 3 https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem -o "$secretos/rds.pem"
chmod 644 "$secretos/rds.pem"
azar() { python3 -c 'import secrets; print(secrets.token_hex(24))'; }
for secreto in db-app sesion admin-web; do
    if [[ ! -s "$secretos/$secreto" ]]; then azar >"$secretos/$secreto"; fi
done
app_clave=$(cat "$secretos/db-app")
admin_clave=$(cat "$secretos/admin-web")
cat >"$secretos/web.env" <<VALORES
TEC_MODO=aws
AWS_REGION=$AWS_REGION
RDS_HOST=$RDS_HOST
S3_BUCKET=$S3_BUCKET
LAMBDA_NAME=$LAMBDA_NAME
DB_USER=tec_app
DB_PASSWORD=$app_clave
SESION_CLAVE=$(cat "$secretos/sesion")
RDS_CA=/certificados/rds.pem
VALORES
echo "Construyendo la imagen de la tienda."
# Registrar cada compilación con etiqueta propia permite recuperar el contenedor previo.
etiqueta="tec-web:$(date -u +%Y%m%d%H%M%S)"
sudo docker build -t "$etiqueta" .
read -rsp "Contraseña de RDS que elegiste en CloudShell: " maestra
echo
printf 'DB_USER=tecadmin\nDB_PASSWORD=%s\nAPP_DB_PASSWORD=%s\nADMIN_CLAVE=%s\n' \
    "$maestra" "$app_clave" "$admin_clave" >"$tmp/alta.env"
unset maestra app_clave admin_clave
cert="$secretos/rds.pem:/certificados/rds.pem:ro"
sudo docker run --rm --env-file "$secretos/web.env" --env-file "$tmp/alta.env" -v "$cert" \
    -w /tienda/app "$etiqueta" python gestionar.py aws
rm -f "$tmp/alta.env"
anterior=""
if sudo docker container inspect tec-web >/dev/null 2>&1; then
    anterior="tec-previo-$(date +%s)"
    sudo docker stop tec-web >/dev/null
    sudo docker rename tec-web "$anterior"
fi
listo=false
if sudo docker run -d --name tec-web --restart unless-stopped --env-file "$secretos/web.env" \
    -v "$cert" -p 127.0.0.1:5000:5000 "$etiqueta" >/dev/null; then
    for intento in {1..25}; do
        if curl -fsS http://127.0.0.1:5000/health 2>/dev/null; then listo=true; break; fi
        sleep 2
    done
fi
echo
if [[ "$listo" != true ]]; then
    sudo docker logs --tail 20 tec-web 2>&1 || true
    sudo docker rm -f tec-web >/dev/null 2>&1 || true
    if [[ -n "$anterior" ]]; then sudo docker rename "$anterior" tec-web; sudo docker start tec-web >/dev/null; fi
    echo "Revisa la salida anterior. El inventario permanece en RDS."; exit 1
fi
if [[ -n "$anterior" ]]; then sudo docker rm "$anterior" >/dev/null; fi
echo "Tienda lista: http://localhost:8080"
echo "Cuenta del tablero: admin@tecno.example"
echo 'Para ver en privado su contraseña: cat ~/.tec-practica/admin-web'
