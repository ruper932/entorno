# mi-sistema

Copia de mi escritorio Arch + Hyprland (diciembre de 2026) y scripts para dejar
un sistema recién instalado igual que el anterior.

```
mi-sistema/
├── 1-estetica.sh        # escritorio: Hyprland, waybar, wofi, kitty, temas, fuentes, SDDM, zsh
├── 2-aplicaciones.sh    # apps (repos + AUR), servicios, grupos, VS Code y extensiones
├── dotfiles/            # configuraciones (se enlazan a ~/.config)
│   ├── hypr/ waybar/ wofi/ kitty/ btop/ zellij/ ghostty/
│   ├── zsh/zshrc  git/gitconfig  vscode/  gtk/  bin/  fondos/
├── paquetes/
│   ├── estetica.txt     # lo que instala 1-estetica.sh
│   ├── pacman.txt       # resto de apps de los repos oficiales
│   └── aur.txt          # apps del AUR
└── sistema/             # tema de SDDM (sugar-candy) y zram
```

## ⚠️ Antes de formatear

**Esta carpeta se borra con el disco.** Cópiala a un USB o súbela a un repo
privado tuyo en GitHub.

Guarda también, aparte (esto NO está aquí a propósito):

- `~/.ssh/` — tus claves SSH (son secretas: USB, no GitHub)
- Proyectos con cambios sin subir: `~/BRAZO`, `appTesting_tarea/appTesting`,
  `Proyecto_Integrador_I/ATINA`, `mineria_datos/.../MINERIA_DATOS_2026_2`,
  y la rama `dev-kmeans` de `Miner-a-de-Datos-DevBugs`
- `~/Documentos`, `~/Descargas`, `~/wifi-manager`
- Bases de datos: `pg_dumpall` (PostgreSQL) y `mariadb-dump --all-databases`
- Volúmenes de Docker que te importen (`docker volume ls`)
- Entornos de conda que quieras recrear: `conda env export > entorno.yml`

## Uso en el sistema nuevo

1. Instala Arch (con `archinstall`: perfil *minimal*, red con NetworkManager,
   audio con PipeWire). Crea tu usuario `ruper` con sudo.
2. Copia esta carpeta a `~/mi-sistema` (la carpeta debe quedarse ahí: las
   configuraciones se enlazan a ella).
3. Ejecuta:

   ```bash
   cd ~/mi-sistema
   ./1-estetica.sh       # reinicia al terminar
   ./2-aplicaciones.sh   # cierra sesión y vuelve a entrar al terminar
   ```

Los scripts se pueden volver a ejecutar sin problema: no reinstalan lo que ya
está, y lo que hubiera antes en `~/.config` lo guardan en
`~/.config-respaldo-<fecha>`.

## Máquina virtual con Windows (opcional)

El equipo soporta KVM (Ryzen 3 7320U con AMD-V). La limitación es la RAM:
8 GB físicos, de los que 2 GB van a la gráfica integrada. Para uso ligero:

```bash
sudo pacman -S qemu-desktop virt-manager edk2-ovmf swtpm dnsmasq
sudo systemctl enable --now libvirtd.socket
sudo usermod -aG libvirt "$USER"
```

Recomendado: 3–4 GB de RAM y 4 vCPU para la VM, disco qcow2 de 64 GB,
drivers virtio (`virtio-win.iso`) y TPM emulado + UEFI para Windows 11.
