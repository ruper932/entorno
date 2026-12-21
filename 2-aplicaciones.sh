#!/usr/bin/env bash
# Instala las aplicaciones que usabas (repos oficiales + AUR), sus configuraciones
# y servicios. Ejecutar como tu usuario después de 1-estetica.sh.
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOT="$AQUI/dotfiles"

info() { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }
aviso() { printf '\033[1;33m  ! %s\033[0m\n' "$*"; }

[[ $EUID -ne 0 ]] || { echo "Ejecútalo como tu usuario, no con sudo."; exit 1; }

instalar_lista() {
  local lista="$1" disponibles pedidos faltan
  disponibles="$(pacman -Slq | sort -u)"
  pedidos="$(grep -vE '^\s*(#|$)' "$lista" | sort -u)"
  faltan="$(comm -23 <(echo "$pedidos") <(echo "$disponibles"))"
  [[ -z "$faltan" ]] || aviso "No están en los repos (se omiten): $(echo $faltan)"
  comm -12 <(echo "$pedidos") <(echo "$disponibles") | sudo pacman -S --needed --noconfirm -
}

info "Aplicaciones de los repos oficiales ($(grep -c . "$AQUI/paquetes/pacman.txt") paquetes)"
sudo pacman -Syu --noconfirm
instalar_lista "$AQUI/paquetes/pacman.txt"

info "paru (para el AUR)"
if ! command -v paru >/dev/null; then
  sudo pacman -S --needed --noconfirm base-devel git
  tmp="$(mktemp -d)"
  git clone https://aur.archlinux.org/paru-bin.git "$tmp/paru-bin"
  (cd "$tmp/paru-bin" && makepkg -si --noconfirm)
  rm -rf "$tmp"
fi

info "Aplicaciones del AUR"
# packettracer necesita el instalador descargado a mano desde Cisco: va aparte
mapfile -t aur < <(grep -vE '^\s*(#|$)|^packettracer$' "$AQUI/paquetes/aur.txt")
fallidos=()
for p in "${aur[@]}"; do
  paru -S --needed --noconfirm --skipreview "$p" || fallidos+=("$p")
done
[[ ${#fallidos[@]} -eq 0 ]] || aviso "No se pudieron instalar del AUR: ${fallidos[*]}"

info "Swap comprimida en RAM (zram)"
sudo cp "$AQUI/sistema/zram-generator.conf" /etc/systemd/zram-generator.conf

info "Servicios"
sudo systemctl enable --now cups.socket docker.service tailscaled.service fstrim.timer ufw.service
systemctl --user enable appimagelauncherd.service 2>/dev/null || true

# Bases de datos: se inicializan solo si aún no tienen datos
if command -v mariadb-install-db >/dev/null && [[ ! -d /var/lib/mysql/mysql ]]; then
  sudo mariadb-install-db --user=mysql --basedir=/usr --datadir=/var/lib/mysql
fi
if command -v initdb >/dev/null && [[ ! -f /var/lib/postgres/data/PG_VERSION ]]; then
  sudo -iu postgres initdb -D /var/lib/postgres/data
fi
sudo systemctl enable mariadb.service postgresql.service php-fpm.service 2>/dev/null || true

info "Grupos del usuario (docker, wireshark, puertos serie para Arduino)"
for g in docker wireshark uucp; do
  getent group "$g" >/dev/null && sudo usermod -aG "$g" "$USER"
done

info "Git"
[[ -e "$HOME/.gitconfig" ]] || cp "$DOT/git/gitconfig" "$HOME/.gitconfig"

info "VS Code (Code - OSS): ajustes y extensiones"
VSDIR="$HOME/.config/Code - OSS/User"
mkdir -p "$VSDIR"
cp "$DOT/vscode/settings.json" "$VSDIR/settings.json"
if command -v code >/dev/null; then
  while read -r ext; do
    [[ -n "$ext" ]] && { code --install-extension "$ext" --force >/dev/null 2>&1 \
      && echo "  ✓ $ext" || aviso "extensión no disponible: $ext"; }
  done < "$DOT/vscode/extensions.txt"
fi

cat <<'EOF'

✓ Aplicaciones instaladas. Cierra sesión y vuelve a entrar para que valgan los grupos.

Queda a mano (no se instala por script):
  • Cisco Packet Tracer: descarga el .deb de netacad.com y luego `paru -S packettracer`
  • Claude Code:        curl -fsSL https://claude.ai/install.sh | bash
  • Miniconda:          https://docs.anaconda.com/miniconda/
  • Cursor y OpenPLC Editor (AppImage): descárgalos a ~/Applications
  • Arduino ESP32:      arduino-cli core install esp32:esp32
  • PlatformIO:         se instala solo al abrir la extensión en VS Code
  • ufw: está activo como servicio; configura reglas con `sudo ufw enable`
EOF
