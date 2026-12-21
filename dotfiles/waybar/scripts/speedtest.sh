#!/usr/bin/env bash
# Prueba rápida de velocidad contra Cloudflare (sin dependencias extra)
set -u
notify-send -a "Velocidad" "Prueba de velocidad" "Midiendo…"

ping_ms="$(ping -c 5 -i 0.3 1.1.1.1 2>/dev/null | awk -F/ '/rtt/ {printf "%.0f", $5}')"
down="$(curl -s -o /dev/null --max-time 30 -w '%{speed_download}' 'https://speed.cloudflare.com/__down?bytes=25000000' \
        | awk '{printf "%.1f", $1*8/1e6}')"
up="$(head -c 5000000 /dev/urandom | curl -s -o /dev/null --max-time 30 -w '%{speed_upload}' --data-binary @- \
        https://speed.cloudflare.com/__up | awk '{printf "%.1f", $1*8/1e6}')"

notify-send -a "Velocidad" "Prueba de velocidad" \
    "󰇚  Bajada: ${down:-?} Mbps\n󰕒  Subida: ${up:-?} Mbps\n󰓅  Ping: ${ping_ms:-?} ms"
