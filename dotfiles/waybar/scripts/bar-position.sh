#!/bin/sh
# Coloca Waybar arriba o a la izquierda: bar-position.sh top|left
case "$1" in top|left) ;; *) echo "uso: $0 top|left" >&2; exit 1 ;; esac
ln -sfn "layout-$1.json" "$HOME/.config/waybar/position.json"
pkill -SIGUSR2 -x waybar
