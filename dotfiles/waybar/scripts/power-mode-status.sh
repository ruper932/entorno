#!/usr/bin/env bash
profile="$(powerprofilesctl get 2>/dev/null || echo unknown)"
wifi_ps="$(iw dev wlan0 get power_save 2>/dev/null | awk '{print $NF}')"
[[ "$wifi_ps" == "on" ]] && wifi_txt="activado" || wifi_txt="desactivado"

case "$profile" in
    power-saver) icon="󰌪"; name="Ahorro de energía" ;;
    performance) icon="󱐋"; name="Máximo rendimiento" ;;
    balanced)    icon="󰾅"; name="Equilibrado" ;;
    *)           icon="󰾆"; name="Desconocido" ;;
esac

printf '{"text":"%s","tooltip":"Modo: %s\\nAhorro Wi-Fi: %s","class":"%s","alt":"%s"}\n' \
    "$icon" "$name" "$wifi_txt" "$profile" "$profile"
