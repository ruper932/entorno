#!/usr/bin/env bash
# Deja el escritorio igual que antes: Hyprland, waybar, wofi, kitty, temas,
# fuentes, fondos, SDDM y zsh. Ejecutar como tu usuario (no root) en Arch recién instalado.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOT="$AQUI/dotfiles"
RESPALDO="$HOME/.config-respaldo-$(date +%Y%m%d-%H%M%S)"

info() { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }
aviso() { printf '\033[1;33m  ! %s\033[0m\n' "$*"; }

[[ $EUID -ne 0 ]] || { echo "Ejecútalo como tu usuario, no con sudo."; exit 1; }
command -v pacman >/dev/null || { echo "Este script es para Arch Linux."; exit 1; }

# Instala los paquetes de una lista que existan en los repos; avisa de los que no.
instalar_lista() {
  local lista="$1" disponibles pedidos faltan
  disponibles="$(pacman -Slq | sort -u)"
  pedidos="$(grep -vE '^\s*(#|$)' "$lista" | sort -u)"
  faltan="$(comm -23 <(echo "$pedidos") <(echo "$disponibles"))"
  [[ -z "$faltan" ]] || aviso "No están en los repos (se omiten): $(echo $faltan)"
  comm -12 <(echo "$pedidos") <(echo "$disponibles") | sudo pacman -S --needed --noconfirm -
}

# Enlaza ~/.config/<x> -> dotfiles/<x>; lo que ya existía va a $RESPALDO.
enlazar() {
  local origen="$1" destino="$2"
  mkdir -p "$(dirname "$destino")"
  if [[ -e "$destino" && ! -L "$destino" ]]; then
    mkdir -p "$RESPALDO"; mv "$destino" "$RESPALDO/"
    aviso "$(basename "$destino") anterior guardado en $RESPALDO"
  fi
  ln -sfn "$origen" "$destino"
  echo "  ✓ $destino"
}

copiar() {
  local origen="$1" destino="$2"
  mkdir -p "$(dirname "$destino")"
  if [[ -e "$destino" ]]; then mkdir -p "$RESPALDO"; mv "$destino" "$RESPALDO/"; fi
  cp -r "$origen" "$destino"
  echo "  ✓ $destino"
}

info "Actualizando el sistema e instalando paquetes del escritorio"
sudo pacman -Syu --noconfirm
instalar_lista "$AQUI/paquetes/estetica.txt"

info "Enlazando configuraciones (editar en ~/.config edita esta carpeta)"
for d in hypr waybar wofi kitty btop zellij ghostty; do
  enlazar "$DOT/$d" "$HOME/.config/$d"
done
chmod +x "$DOT"/waybar/scripts/*.sh "$DOT"/waybar/scripts/*.py

info "Tema GTK / Qt (Breeze oscuro)"
# Se copian (no se enlazan) porque KDE/GTK los reescriben solos
copiar "$DOT/gtk/gtk-3.0" "$HOME/.config/gtk-3.0"
copiar "$DOT/gtk/gtk-4.0" "$HOME/.config/gtk-4.0"
copiar "$DOT/gtk/kdeglobals" "$HOME/.config/kdeglobals"
copiar "$DOT/gtk/mimeapps.list" "$HOME/.config/mimeapps.list"
copiar "$DOT/gtk/gtkrc-2.0" "$HOME/.gtkrc-2.0"
if command -v gsettings >/dev/null; then
  gsettings set org.gnome.desktop.interface gtk-theme 'Breeze'
  gsettings set org.gnome.desktop.interface icon-theme 'breeze-dark'
  gsettings set org.gnome.desktop.interface cursor-theme 'breeze_cursors'
  gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'
  gsettings set org.gnome.desktop.interface font-name 'Noto Sans 10'
fi

info "Fondos de pantalla (~/fondos, la ruta que usan hyprland.lua y hyprpaper)"
mkdir -p "$HOME/fondos"
cp -n "$DOT"/fondos/* "$HOME/fondos/"

info "Pantalla de inicio de sesión: SDDM con tema sugar-candy"
sudo rm -rf /usr/share/sddm/themes/sugar-candy
sudo cp -r "$AQUI/sistema/sddm/sugar-candy" /usr/share/sddm/themes/
sudo mkdir -p /etc/sddm.conf.d
printf '[Theme]\nCurrent=sugar-candy\n' | sudo tee /etc/sddm.conf.d/tema.conf >/dev/null
sudo systemctl enable sddm.service

info "Servicios del escritorio"
sudo systemctl enable NetworkManager.service bluetooth.service power-profiles-daemon.service
systemctl --user enable pipewire.socket pipewire-pulse.socket wireplumber.service || true

info "Zsh + oh-my-zsh"
if [[ ! -d "$HOME/.oh-my-zsh" ]]; then
  RUNZSH=no CHSH=no KEEP_ZSHRC=yes sh -c \
    "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"
fi
enlazar "$DOT/zsh/zshrc" "$HOME/.zshrc"
[[ "$(getent passwd "$USER" | cut -d: -f7)" == */zsh ]] || chsh -s /usr/bin/zsh

info "Scripts propios en ~/.local/bin"
mkdir -p "$HOME/.local/bin"
for s in "$DOT"/bin/*; do enlazar "$s" "$HOME/.local/bin/$(basename "$s")"; done

printf '\n\033[1;32m✓ Estética lista.\033[0m Reinicia y entra en "Hyprland" desde SDDM.\n'
[[ ! -d "$RESPALDO" ]] || echo "  Lo que había antes quedó en: $RESPALDO"
