#!/usr/bin/env bash
# Menú flotante de Wi-Fi (wofi + nmcli)

set -u

STYLE_FILE="$HOME/.config/waybar/menus/wofi.css"
IFACE="wlan0"

pkill -x wofi && exit 0
export POPUP_OWNER=$$

menu() {
    "$HOME/.config/waybar/scripts/popup-wofi.sh" --dmenu --prompt "${1:-Wi-Fi}" \
        --width 360 --height "${2:-420}" \
        --location top_right --xoffset -230 --yoffset 6 \
        --allow-images false --allow-markup false \
        --insensitive --hide-scroll --no-actions \
        --style "$STYLE_FILE" --cache-file /dev/null "${@:3}"
}

notify() { notify-send -a "Wi-Fi" "Wi-Fi" "$1"; }

signal_icon() {
    local s=$1
    if   (( s >= 75 )); then echo "󰤨"
    elif (( s >= 50 )); then echo "󰤥"
    elif (( s >= 25 )); then echo "󰤢"
    else                     echo "󰤟"; fi
}

connect() {
    local ssid="$1" security="$2" pass

    if nmcli -t -f NAME connection show | grep -Fxq "$ssid"; then
        nmcli connection up id "$ssid" >/dev/null 2>&1 \
            && notify "Conectado a $ssid" && return
    fi

    if [[ -n "$security" && "$security" != "--" ]]; then
        pass="$(menu "Contraseña de $ssid" 70 --password)" || return
        [[ -z "$pass" ]] && return
        nmcli device wifi connect "$ssid" password "$pass" ifname "$IFACE" >/dev/null 2>&1
    else
        nmcli device wifi connect "$ssid" ifname "$IFACE" >/dev/null 2>&1
    fi \
        && notify "Conectado a $ssid" \
        || notify "No se pudo conectar a $ssid"
}

network_actions() {
    local ssid="$1" choice
    choice="$(printf '%s\n' "󰖪  Desconectar" "󰆴  Olvidar red" "󰈆  Cancelar" | menu "$ssid" 170)"
    case "$choice" in
        *Desconectar*) nmcli device disconnect "$IFACE" >/dev/null && notify "Desconectado de $ssid" ;;
        *Olvidar*)     nmcli connection delete id "$ssid" >/dev/null && notify "Red olvidada: $ssid" ;;
    esac
}

radio="$(nmcli radio wifi)"
declare -A SSID_OF SEC_OF ACTIVE_OF SEEN
lines=()

if [[ "$radio" == "enabled" ]]; then
    lines+=("󰖪  Desactivar Wi-Fi" "󰑓  Buscar redes")
    # -e no: sin escapar ':'; el SSID va al final para poder contener ':'
    while IFS=: read -r inuse signal security ssid; do
        [[ -z "$ssid" ]] && continue
        [[ -n "${SEEN[$ssid]:-}" ]] && continue
        SEEN["$ssid"]=1
        lock=""; [[ -n "$security" && "$security" != "--" ]] && lock="  󰌾"
        mark=""; [[ "$inuse" == "*" ]] && mark="  ✓"
        line="$(signal_icon "$signal")  $ssid$lock$mark"
        SSID_OF["$line"]="$ssid"; SEC_OF["$line"]="$security"
        [[ "$inuse" == "*" ]] && ACTIVE_OF["$line"]=1
        lines+=("$line")
    done < <(nmcli -t -e no -f IN-USE,SIGNAL,SECURITY,SSID device wifi list ifname "$IFACE" --rescan no 2>/dev/null)
else
    lines+=("󰖩  Activar Wi-Fi")
fi
lines+=("󰛳  Configuración avanzada")

choice="$(printf '%s\n' "${lines[@]}" | menu)" || exit 0
[[ -z "$choice" ]] && exit 0

case "$choice" in
    *"Activar Wi-Fi")    nmcli radio wifi on  && notify "Wi-Fi activado" ;;
    *"Desactivar Wi-Fi") nmcli radio wifi off && notify "Wi-Fi desactivado" ;;
    *"Buscar redes")     notify "Buscando redes…"; nmcli device wifi rescan ifname "$IFACE" 2>/dev/null; sleep 3; exec "$0" ;;
    *"Configuración avanzada") nm-connection-editor & disown ;;
    *)
        ssid="${SSID_OF[$choice]:-}"
        [[ -z "$ssid" ]] && exit 0
        if [[ -n "${ACTIVE_OF[$choice]:-}" ]]; then
            network_actions "$ssid"
        else
            connect "$ssid" "${SEC_OF[$choice]}"
        fi
        ;;
esac
