#!/usr/bin/env bash
set -euo pipefail
umask 077
export AWS_REGION=us-east-2 AWS_DEFAULT_REGION=us-east-2 AWS_PAGER=""
base=$(cd "$(dirname "$0")/.." && pwd)
pila=tec-practica
temporal=$(mktemp -d)
trap 'rm -rf "$temporal"' EXIT
cuenta=$(aws sts get-caller-identity --query Account --output text)
echo "Cuenta $cuenta · región $AWS_REGION · pila $pila"
if aws cloudformation describe-stacks --stack-name "$pila" >"$temporal/pila" 2>"$temporal/error"; then
    estado=$(python3 - "$temporal/pila" <<'PY'
import json,sys
p=json.load(open(sys.argv[1]))["Stacks"][0]
if {"Key":"Proyecto","Value":"TecnoSoluciones-Practica"} not in p.get("Tags",[]):
    sys.exit("El nombre ya pertenece a otro proyecto.")
print(p["StackStatus"])
PY
)
    case "$estado" in
        CREATE_COMPLETE|UPDATE_COMPLETE) echo "Se reutiliza la infraestructura del paquete." ;;
        *) echo "La pila está en $estado. Revisa CloudFormation > Eventos antes de continuar."; exit 1 ;;
    esac
else
    if ! grep -q 'does not exist' "$temporal/error"; then cat "$temporal/error" >&2; exit 1; fi
    aws ec2 describe-key-pairs --key-names tec-enrique --query 'KeyPairs[0].KeyName' --output text
    read -rp "IPv4 pública de TU computadora (sin /32): " ip
    cidr=$(python3 - "$ip" <<'PY'
import ipaddress,sys
try:
    a=ipaddress.IPv4Address(sys.argv[1].strip())
    if not a.is_global: raise ValueError()
    print(str(a)+"/32")
except ValueError:
    sys.exit("Abre https://checkip.amazonaws.com/ en la computadora donde usarás SSH y pega su IPv4 pública.")
PY
)
    read -rp "Correo donde quieres recibir la alerta de CPU: " correo
    if [[ ! "$correo" =~ ^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$ ]]; then echo "Correo inválido."; exit 1; fi
    read -rsp "Elige una contraseña de RDS de 16 a 50 letras y números: " clave
    echo
    if [[ ! "$clave" =~ ^[a-zA-Z0-9]{16,50}$ ]]; then echo "La contraseña debe tener de 16 a 50 letras y números."; exit 1; fi
    read -rsp "Repite la contraseña de RDS: " confirmar
    echo
    if [[ "$clave" != "$confirmar" ]]; then echo "Las contraseñas no coinciden."; exit 1; fi
    unset confirmar
    clase=""
    for opcion in db.t4g.micro db.t3.micro; do
        aws rds describe-orderable-db-instance-options --engine mysql --db-instance-class "$opcion" \
            --query "OrderableDBInstanceOptions[?StorageType=='gp3' && Vpc==\`true\`].EngineVersion" --output json >"$temporal/versiones"
        version=$(python3 - "$temporal/versiones" <<'PY'
import json,sys
vs={v for v in json.load(open(sys.argv[1])) if v.startswith("8.4.") and all(p.isdigit() for p in v.split("."))}
print(max(vs,key=lambda v:tuple(map(int,v.split("."))),default=""))
PY
)
        if [[ -n "$version" ]]; then clase="$opcion"; break; fi
    done
    if [[ -z "$clase" ]]; then echo "Tu región no ofrece la combinación MySQL 8.4, gp3 y micro consultada. Usa el recorrido local o un laboratorio admitido."; exit 1; fi
    echo "Se crearán una EC2 t3.micro, una IPv4 pública, RDS $clase con 20 GiB, S3, Lambda y una alarma."
    echo "Estos recursos pueden consumir créditos desde su creación. Conserva la contraseña de RDS para la instalación."
    read -rp "Para desplegar en la cuenta $cuenta escribe CREAR: " confirmar
    if [[ "$confirmar" != CREAR ]]; then exit 0; fi
    aws cloudformation deploy --stack-name "$pila" --template-file "$base/infra/tec.yml" \
        --capabilities CAPABILITY_IAM --tags Proyecto=TecnoSoluciones-Practica \
        --parameter-overrides Llave=tec-enrique "IpPermitida=$cidr" "Correo=$correo" \
        "ClaveDB=$clave" "ClaseDB=$clase" "VersionDB=$version" || {
        aws cloudformation describe-stack-events --stack-name "$pila" \
            --query "StackEvents[?ResourceStatus=='CREATE_FAILED'].[LogicalResourceId,ResourceStatusReason]" --output table || true
        exit 1
    }
    unset clave
fi
bucket=$(aws cloudformation describe-stacks --stack-name "$pila" --query "Stacks[0].Outputs[?OutputKey=='Bucket'].OutputValue|[0]" --output text)
tar --exclude=__pycache__ --exclude='*.pyc' -czf "$temporal/tienda.tar.gz" -C "$base" app db scripts/prueba-local.sh Dockerfile requirements.txt
aws s3 cp "$temporal/tienda.tar.gz" "s3://$bucket/instalar/tienda.tar.gz" --only-show-errors
aws s3 cp "$base/scripts/en-ec2.sh" "s3://$bucket/instalar/en-ec2.sh" --only-show-errors
aws s3 cp "$base/app/static/productos/" "s3://$bucket/productos/" --recursive --only-show-errors
aws cloudformation describe-stacks --stack-name "$pila" --query 'Stacks[0].Outputs[].[OutputKey,OutputValue]' --output table
ipweb=$(aws ec2 describe-instances --filters 'Name=tag:Name,Values=tec-web' 'Name=tag:aws:cloudformation:stack-name,Values=tec-practica' \
    'Name=instance-state-name,Values=running' --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
echo "En la terminal de TU computadora, desde la carpeta que contiene tec-enrique.pem:"
echo "ssh -i tec-enrique.pem -L 8080:127.0.0.1:5000 ec2-user@$ipweb"
echo "Después de entrar, ejecuta: tec-instalar"
