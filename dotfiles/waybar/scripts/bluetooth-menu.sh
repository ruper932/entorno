#!/usr/bin/env bash

set -u

BTCTL="bluetoothctl"
NOTIFY="notify-send"
SIGNAL=8

STYLE_FILE="$HOME/.config/waybar/menus/wofi.css"

pkill -x wofi && exit 0
export POPUP_OWNER=$$

controller="$("$BTCTL" list | awk 'NR == 1 { print $2 }')"

if [[ -z "$controller" ]]; then
    "$NOTIFY" "Bluetooth" "No se encontró ningún adaptador Bluetooth"
    exit 1
fi

wofi_menu() {
    "$HOME/.config/waybar/scripts/popup-wofi.sh" \
        --dmenu \
        --prompt "Bluetooth" \
        --width 330 \
        --height 300 \
        --location top_right \
        --xoffset -190 \
        --yoffset 6 \
        --orientation vertical \
        --allow-images false \
        --allow-markup false \
        --insensitive \
        --hide-scroll \
        --no-actions \
        --style "$STYLE_FILE" \
        --cache-file /dev/null
}

bt() {
    "$BTCTL" "$@" >/dev/null 2>&1
}

notify() {
    "$NOTIFY" "Bluetooth" "$1"
}

refresh_waybar() {
    pkill -RTMIN+"$SIGNAL" waybar 2>/dev/null || true
}

get_powered() {
    "$BTCTL" show "$controller" |
        awk -F': ' '/Powered:/ { print $2; exit }'
}

get_devices() {
    "$BTCTL" devices |
        sed -n 's/^Device \([0-9A-Fa-f:]*\) \(.*\)$/\1\t\2/p'
}

get_paired_devices() {
    "$BTCTL" devices Paired |
        sed -n 's/^Device \([0-9A-Fa-f:]*\) \(.*\)$/\1\t\2/p'
}

get_connected_devices() {
    "$BTCTL" devices Connected |
        sed -n 's/^Device \([0-9A-Fa-f:]*\) \(.*\)$/\1\t\2/p'
}

show_device_action_menu() {
    local device_line="$1"
    local mac
    local name
    local action

    mac="$(awk -F $'\t' '{ print $1 }' <<< "$device_line")"
    name="$(awk -F $'\t' '{ print $2 }' <<< "$device_line")"

    action="$(
        printf '%s\n' \
            "󰌷  Emparejar" \
            "󰖟  Conectar" \
            "󰂑  Confiar y conectar" \
            "󰂲  Desconectar" \
            "󰆴  Olvidar dispositivo" \
            "󰈆  Cancelar" |
        wofi_menu
    )"

    case "$action" in
        *"Emparejar"*)
            if bt pair "$mac"; then
                notify "Emparejado: $name"
            else
                notify "No se pudo emparejar: $name"
            fi
            ;;

        *"Conectar"*)
            if bt connect "$mac"; then
                notify "Conectado: $name"
            else
                notify "No se pudo conectar: $name"
            fi
            ;;

        *"Confiar y conectar"*)
            bt trust "$mac"

            if bt connect "$mac"; then
                notify "Conectado y marcado como confiable: $name"
            else
                notify "Marcado como confiable, pero no se pudo conectar: $name"
            fi
            ;;

        *"Desconectar"*)
            if bt disconnect "$mac"; then
                notify "Desconectado: $name"
            else
                notify "No se pudo desconectar: $name"
            fi
            ;;

        *"Olvidar dispositivo"*)
            if bt remove "$mac"; then
                notify "Dispositivo eliminado: $name"
            else
                notify "No se pudo eliminar: $name"
            fi
            ;;
    esac

    refresh_waybar
}

show_devices_menu() {
    local devices="$1"
    local selected

    if [[ -z "$devices" ]]; then
        notify "No hay dispositivos disponibles"
        return
    fi

    selected="$(
        printf '%s\n' "$devices" |
        wofi_menu
    )"

    [[ -z "$selected" ]] && return

    show_device_action_menu "$selected"
}

toggle_power() {
    local powered

    powered="$(get_powered)"

    if [[ "$powered" == "yes" ]]; then
        if bt power off; then
            notify "Bluetooth desactivado"
        else
            notify "No se pudo desactivar Bluetooth"
        fi

        refresh_waybar
        exit 0
    fi

    if rfkill list bluetooth 2>/dev/null | grep -q "Soft blocked: yes"; then
        rfkill unblock bluetooth
    fi

    if bt power on; then
        notify "Bluetooth activado"
    else
        notify "No se pudo activar Bluetooth"
    fi

    refresh_waybar
}

scan_devices() {
    local devices

    if [[ "$(get_powered)" != "yes" ]]; then
        if rfkill list bluetooth 2>/dev/null | grep -q "Soft blocked: yes"; then
            rfkill unblock bluetooth
        fi

        if ! bt power on; then
            notify "No se pudo activar Bluetooth"
            return
        fi

        sleep 1
    fi

    notify "Buscando dispositivos durante 20 segundos..."

    "$BTCTL" --timeout 20 scan on >/tmp/bluetooth-scan.log 2>&1

    devices="$(get_devices)"

    if [[ -z "$devices" ]]; then
        notify "No se encontraron dispositivos"
        return
    fi

    show_devices_menu "$devices"
}

show_connected_menu() {
    local devices

    devices="$(get_connected_devices)"

    if [[ -z "$devices" ]]; then
        notify "No hay dispositivos conectados"
        return
    fi

    show_devices_menu "$devices"
}

show_paired_menu() {
    local devices

    devices="$(get_paired_devices)"

    if [[ -z "$devices" ]]; then
        notify "No hay dispositivos emparejados"
        return
    fi

    show_devices_menu "$devices"
}

while true; do
    powered="$(get_powered)"
    paired_count="$("$BTCTL" devices Paired 2>/dev/null | grep -c '^Device ' || true)"
    connected_count="$("$BTCTL" devices Connected 2>/dev/null | grep -c '^Device ' || true)"

    if [[ "$powered" == "yes" ]]; then
        status="󰂯  Bluetooth: activo"
        power_option="󰂲  Desactivar Bluetooth"
    else
        status="󰂲  Bluetooth: apagado"
        power_option="󰂯  Activar Bluetooth"
    fi

    options="$(
        printf '%s\n' \
            "$status" \
            "󰑓  Buscar dispositivos" \
            "󰌷  Dispositivos detectados" \
            "󰄬  Dispositivos emparejados ($paired_count)" \
            "󰖟  Dispositivos conectados ($connected_count)" \
            "$power_option" \
            "󰈆  Cerrar"
    )"

    choice="$(
        printf '%s\n' "$options" |
        wofi_menu
    )"

    [[ -z "$choice" ]] && exit 0

    case "$choice" in
        *"Activar Bluetooth"*|*"Desactivar Bluetooth"*)
            toggle_power
            ;;

        *"Buscar dispositivos"*)
            scan_devices
            ;;

        *"Dispositivos detectados"*)
            show_devices_menu "$(get_devices)"
            ;;

        *"Dispositivos emparejados"*)
            show_paired_menu
            ;;

        *"Dispositivos conectados"*)
            show_connected_menu
            ;;

        *"Cerrar"*)
            exit 0
            ;;
    esac
done