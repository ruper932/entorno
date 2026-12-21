#!/usr/bin/env bash
# wofi flotante que se cierra al hacer clic fuera.
# Uso: popup-wofi.sh [--dim] <argumentos de wofi>
# POPUP_OWNER: PID del script que abre el menú (se termina al hacer clic fuera).
dim=""
[[ "${1:-}" == "--dim" ]] && { dim="--dim"; shift; }

"$(dirname "$0")/popup-backdrop.py" "${POPUP_OWNER:-$PPID}" $dim >/dev/null 2>&1 &
bd=$!
sleep 0.05   # que la capa exista antes que wofi

wofi -D layer=overlay "$@"
rc=$?
kill "$bd" 2>/dev/null
exit $rc
