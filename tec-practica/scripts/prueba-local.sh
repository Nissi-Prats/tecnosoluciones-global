#!/usr/bin/env bash
set -euo pipefail
salud=http://127.0.0.1:5000/health
medir() {
    curl -sS --max-time 10 -o /dev/null -w "$1 | HTTP %{http_code} | %{time_total} segundos\n" "$salud"
}
medir 'Una consulta de referencia'
echo 'Diez consultas al servidor propio, en cinco pares.'
for par in 1 2 3 4 5; do
    medir "Par $par, consulta A" &
    primera=$!
    medir "Par $par, consulta B" &
    segunda=$!
    wait "$primera"
    wait "$segunda"
done
