#!/usr/bin/env bash
set -euo pipefail
export AWS_REGION=us-east-2 AWS_DEFAULT_REGION=us-east-2 AWS_PAGER=""
pila=tec-practica
cuenta=$(aws sts get-caller-identity --query Account --output text)
marca=$(aws cloudformation describe-stacks --stack-name "$pila" \
    --query "Stacks[0].Tags[?Key=='Proyecto'].Value|[0]" --output text)
if [[ "$marca" != TecnoSoluciones-Practica ]]; then echo "Esta pila no corresponde a este paquete."; exit 1; fi
echo "Se borrarán en $cuenta la RDS (incluidos sus pedidos), la EC2 y los objetos del bucket de $pila."
echo "Termina la exposición y exporta primero lo que quieras conservar. Para restaurar todo MySQL, conserva antes una instantánea manual."
read -rp "Teclea BORRAR tec-practica para continuar: " confirmar
if [[ "$confirmar" != "BORRAR tec-practica" ]]; then echo "Operación cancelada."; exit 0; fi
bucket=$(aws cloudformation describe-stack-resource --stack-name "$pila" --logical-resource-id Archivos \
    --query 'StackResourceDetail.PhysicalResourceId' --output text 2>/dev/null || true)
if [[ -n "$bucket" && "$bucket" != None ]]; then
    if aws s3api head-bucket --bucket "$bucket" --expected-bucket-owner "$cuenta" 2>/dev/null; then
        aws s3 rm "s3://$bucket/" --recursive --only-show-errors
    fi
fi
aws cloudformation delete-stack --stack-name "$pila"
aws cloudformation wait stack-delete-complete --stack-name "$pila"
echo "Pila eliminada. La llave personal, presupuestos e instantáneas manuales quedan bajo tu control."
