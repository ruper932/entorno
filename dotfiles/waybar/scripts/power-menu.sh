#!/usr/bin/env bash
# Menú flotante de apagado (botón físico de encendido / XF86PowerOff)

set -u
STYLE_FILE="$HOME/.config/waybar/menus/wofi.css"

# Pulsar el botón otra vez cierra el menú
pkill -x wofi && exit 0
export POPUP_OWNER=$$

choice="$(printf '%s\n' \
    "󰐥  Apagar" \
    "󰤄  Suspender" \
    "󰒲  Hibernar" \
    "󰜉  Reiniciar" \
    "󰈆  Cancelar" |
    "$HOME/.config/waybar/scripts/popup-wofi.sh" --dim --dmenu --prompt "Energía" \
        --width 300 --height 235 --location center \
        --allow-images false --allow-markup false \
        --insensitive --hide-scroll --no-actions \
        --hide-search \
        --style "$STYLE_FILE" --cache-file /dev/null)"

case "$choice" in
    *Apagar)    systemctl poweroff ;;
    *Suspender) systemctl suspend ;;
    *Hibernar)
        systemctl hibernate 2>/tmp/hibernate-error-$UID.log ||
            notify-send -u critical "Hibernar" "No se pudo hibernar: $(head -1 /tmp/hibernate-error-$UID.log)"
        ;;
    *Reiniciar) systemctl reboot ;;
esac
