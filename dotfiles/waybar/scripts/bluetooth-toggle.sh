#!/usr/bin/env bash

controller="$(bluetoothctl list | awk 'NR==1 {print $2}')"

if [[ -z "$controller" ]]; then
    notify-send "Bluetooth" "No se encontró ningún adaptador"
    exit 1
fi

powered="$(bluetoothctl show "$controller" | awk -F': ' '/Powered:/ {print $2}')"

if [[ "$powered" == "yes" ]]; then
    bluetoothctl power off
    notify-send "Bluetooth" "Desactivado"
else
    rfkill_status="$(rfkill list bluetooth 2>/dev/null)"

    if grep -q "Soft blocked: yes" <<< "$rfkill_status"; then
        rfkill unblock bluetooth
    fi

    bluetoothctl power on
    notify-send "Bluetooth" "Activado"
fi

pkill -RTMIN+8 waybar
