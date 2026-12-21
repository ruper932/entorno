#!/usr/bin/env bash

controller="$(bluetoothctl list | awk 'NR==1 {print $2}')"

if [[ -z "$controller" ]]; then
    printf '{"text":"󰂲","tooltip":"Adaptador Bluetooth no encontrado","class":"unavailable"}\n'
    exit 0
fi

powered="$(bluetoothctl show "$controller" | awk -F': ' '/Powered:/ {print $2}')"
connected="$(bluetoothctl devices Connected | wc -l)"

if [[ "$powered" == "yes" ]]; then
    if (( connected > 0 )); then
        printf '{"text":"󰂱 %s","tooltip":"Bluetooth activo — %s dispositivo(s) conectado(s)","class":"connected"}\n' "$connected" "$connected"
    else
        printf '{"text":"󰂯","tooltip":"Bluetooth activo — sin conexiones","class":"on"}\n'
    fi
else
    printf '{"text":"󰂲","tooltip":"Bluetooth apagado","class":"off"}\n'
fi
