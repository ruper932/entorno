#!/usr/bin/env bash
# Estado de la VPN (perfiles WireGuard/OpenVPN de NetworkManager) para waybar. El panel es vpn-panel.py.

# perfiles VPN: "nombre<TAB>activo(yes/no)"
profiles() {
    nmcli -t -f NAME,TYPE,ACTIVE connection show |
        awk -F: '$2=="wireguard" || $2=="vpn" {print $1 "\t" $3}'
}

active="$(profiles | awk -F'\t' '$2=="sí" || $2=="yes" {print $1}' | paste -sd, -)"
if [[ -n "$active" ]]; then
    printf '{"text":"󰦝","tooltip":"VPN conectada: %s","class":"on"}\n' "$active"
elif [[ -n "$(profiles)" ]]; then
    printf '{"text":"󰦞","tooltip":"VPN desconectada","class":"off"}\n'
else
    printf '{"text":"󰦞","tooltip":"Sin perfiles VPN","class":"off"}\n'
fi
