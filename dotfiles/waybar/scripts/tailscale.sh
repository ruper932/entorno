#!/usr/bin/env bash
# Estado de Tailscale para waybar (JSON). El panel es tailscale-panel.py.
# Para no necesitar sudo, una sola vez: sudo tailscale set --operator=$USER

state() { tailscale status --json 2>/dev/null | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("BackendState",""), (d.get("TailscaleIPs") or [""])[0], d.get("Self",{}).get("HostName",""))'; }

command -v tailscale >/dev/null || { printf '{"text":"󱗼","tooltip":"Tailscale no está instalado","class":"unavailable"}\n'; exit 0; }
read -r backend ip host <<< "$(state)"
case "$backend" in
    Running)   printf '{"text":"󱗼","tooltip":"Tailscale conectado\\n%s · %s","class":"on"}\n' "$host" "$ip" ;;
    NeedsLogin) printf '{"text":"󱗼","tooltip":"Tailscale necesita iniciar sesión\\nEjecuta: tailscale up","class":"warn"}\n' ;;
    "")        printf '{"text":"󱗼","tooltip":"El servicio tailscaled no está activo","class":"unavailable"}\n' ;;
    *)         printf '{"text":"󱗼","tooltip":"Tailscale desconectado","class":"off"}\n' ;;
esac
