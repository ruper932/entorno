#!/usr/bin/env bash
# Cambia el modo de uso: saver | balanced | performance
#  - Perfil de CPU/plataforma (power-profiles-daemon)
#  - Ahorro de energía de la tarjeta Wi-Fi (NetworkManager)
#  - Efectos de Hyprland (blur y animaciones) en modo ahorro

set -u
mode="${1:-}"
IFACE="wlan0"

case "$mode" in
    saver)       profile="power-saver"; wifi_ps=3; fx=false; label="Ahorro de energía" ;;
    balanced)    profile="balanced";    wifi_ps=2; fx=true;  label="Equilibrado" ;;
    performance) profile="performance"; wifi_ps=2; fx=true;  label="Máximo rendimiento" ;;
    *) echo "uso: $0 saver|balanced|performance" >&2; exit 1 ;;
esac

errors=()

powerprofilesctl set "$profile" || errors+=("perfil de CPU")

# 802-11-wireless.powersave: 2 = desactivado, 3 = activado
con="$(nmcli -t -f NAME,DEVICE connection show --active | awk -F: -v d="$IFACE" '$2==d {print $1; exit}')"
if [[ -n "$con" ]]; then
    if nmcli connection modify "$con" 802-11-wireless.powersave "$wifi_ps" 2>/dev/null; then
        nmcli device reapply "$IFACE" >/dev/null 2>&1 || nmcli connection up "$con" >/dev/null 2>&1 \
            || errors+=("Wi-Fi")
    else
        errors+=("Wi-Fi")
    fi
fi

hyprctl --batch "keyword decoration:blur:enabled $fx ; keyword animations:enabled $fx" >/dev/null 2>&1

pkill -RTMIN+9 waybar 2>/dev/null

if (( ${#errors[@]} )); then
    notify-send -a "Energía" "Modo: $label" "No se pudo aplicar: ${errors[*]}"
else
    notify-send -a "Energía" "Modo: $label"
fi
