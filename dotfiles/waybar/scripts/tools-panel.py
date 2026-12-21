#!/usr/bin/env python3
"""Panel flotante de herramientas: capturas, utilidades e interruptores rápidos."""
import os

import sys
sys.dont_write_bytecode = True
import shutil
import time

from popup_lib import C, Gtk, Popup, bar_position, label, notify, section, sh, spawn

HERE = os.path.dirname(os.path.abspath(__file__))

CSS = f"""
button.tile {{
    background-color: {C['high']};
    border-radius: 10px;
    padding: 12px 6px 10px 6px;
}}
button.tile:hover {{ background-color: {C['highest']}; }}
.tileicon  {{ font-size: 22px; }}
.tilelabel {{ color: {C['text']}; font-size: 12px; margin-top: 4px; }}
button.tile.current {{ background-color: {C['lilac']}; }}
button.tile.current .tileicon, button.tile.current .tilelabel {{ color: {C['on']}; }}
button.quick {{
    background-color: {C['high']};
    border-radius: 10px;
    padding: 10px 14px;
}}
button.quick:hover {{ background-color: {C['highest']}; }}
.quickicon {{ font-size: 18px; min-width: 26px; color: {C['sub']}; }}
.quickname {{ color: {C['text']}; font-weight: 600; }}
.quickstate {{ color: {C['sub']}; font-size: 11.5px; }}
""" + "".join(f"""
.ic-{k} {{ color: {C[k]}; }}
button.quick.on-{k} {{ background-color: {C[k]}; }}
button.quick.on-{k} .quickicon, button.quick.on-{k} .quickname,
button.quick.on-{k} .quickstate {{ color: {C['on']}; }}
""" for k in ("lilac", "pink", "peach", "butter", "mint", "sky", "peri"))

# Las capturas esperan a que el panel desaparezca antes de disparar
CAPTURES = [
    ("󰩭", "Región", "sleep 0.35; hyprshot -m region", "pink"),
    ("󰖯", "Ventana", "sleep 0.35; hyprshot -m window", "pink"),
    ("󰹑", "Pantalla", "sleep 0.35; hyprshot -m output -m active", "pink"),
]
UTILITIES = [
    ("󰍛", "Monitor", "kitty -e btop", "peri"),
    ("󰕾", "Audio", "pavucontrol", "lilac"),
    ("󰓅", "Velocidad", os.path.join(HERE, "speedtest.sh"), "sky"),
    ("󰛳", "Redes", "nm-connection-editor", "sky"),
    ("󰂚", "Avisos", "swaync-client -t -sw", "butter"),
    ("󰑓", "Recargar barra", "pkill -SIGUSR2 waybar", "mint"),
]
POSITIONS = [
    ("󰛼", "Arriba", os.path.join(HERE, "bar-position.sh") + " top", "lilac"),
    ("󰛽", "Izquierda", os.path.join(HERE, "bar-position.sh") + " left", "lilac"),
]


def dnd_on():
    return sh(["swaync-client", "-D"]) == "true"


NIGHT_STATE = f"/run/user/{os.getuid()}/waybar-nightlight"
NIGHT_TEMP = "4500"


def night_available():
    return shutil.which("hyprsunset") is not None


def night_on():
    return night_available() and os.path.exists(NIGHT_STATE)


class ToolsPanel(Popup):
    def __init__(self):
        super().__init__("tools", CSS, halign="end", margin_end=40, width=360)
        self.header("󰒓", C["peri"], "Herramientas")
        self.subtitle.set_text("Accesos rápidos")

        # Interruptores rápidos
        quick = Gtk.Box(spacing=8, homogeneous=True, margin_top=14)
        self.dnd = self.quick_toggle("󰂛", "No molestar", "pink", dnd_on, self.toggle_dnd)
        self.night = self.quick_toggle("󰖔", "Luz nocturna", "peach", night_on, self.toggle_night)
        quick.pack_start(self.dnd[0], True, True, 0)
        quick.pack_start(self.night[0], True, True, 0)
        self.card.pack_start(quick, False, False, 0)

        self.card.pack_start(section("Capturas de pantalla"), False, False, 0)
        self.card.pack_start(self.grid(CAPTURES, 3), False, False, 0)
        self.card.pack_start(section("Utilidades"), False, False, 0)
        self.card.pack_start(self.grid(UTILITIES, 3), False, False, 0)
        self.card.pack_start(section("Posición de la barra"), False, False, 0)
        current = "Izquierda" if bar_position() == "left" else "Arriba"
        self.card.pack_start(self.grid(POSITIONS, 2, current), False, False, 0)

    def grid(self, items, cols, current=None):
        g = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
        for i, (icon, name, cmd, color) in enumerate(items):
            b = Gtk.Button()
            b.get_style_context().add_class("tile")
            if name == current:
                b.get_style_context().add_class("current")
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.pack_start(label(icon, ["tileicon", f"ic-{color}"], xalign=0.5), False, False, 0)
            box.pack_start(label(name, "tilelabel", xalign=0.5), False, False, 0)
            b.add(box)
            b.connect("clicked", lambda _b, c=cmd: self.launch(c))
            g.attach(b, i % cols, i // cols, 1, 1)
        return g

    def quick_toggle(self, icon, name, color, getter, action):
        b = Gtk.Button()
        b.get_style_context().add_class("quick")
        row = Gtk.Box(spacing=8)
        row.pack_start(label(icon, "quickicon"), False, False, 0)
        t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        t.pack_start(label(name, "quickname"), False, False, 0)
        state = label("", "quickstate")
        t.pack_start(state, False, False, 0)
        row.pack_start(t, True, True, 0)
        b.add(row)
        item = (b, color, state, getter)
        b.connect("clicked", lambda _b: (action(), self.paint(item)))
        self.paint(item)
        return item

    @staticmethod
    def paint(item, value=None):
        b, color, state, getter = item
        on = getter() if value is None else value
        ctx = b.get_style_context()
        (ctx.add_class if on else ctx.remove_class)(f"on-{color}")
        if getter is night_on and not night_available():
            state.set_text("No instalado")
        else:
            state.set_text("Activado" if on else "Desactivado")

    def toggle_dnd(self):
        sh(["swaync-client", "-d"])

    def toggle_night(self):
        if not night_available():
            notify("Luz nocturna", "hyprsunset no está instalado",
                   "Instálalo con: sudo pacman -S hyprsunset")
            return
        turn_on = not night_on()
        # El demonio debe estar en marcha para recibir órdenes por hyprctl
        if not sh(["pgrep", "-x", "hyprsunset"]):
            spawn(["hyprsunset"])
            time.sleep(0.6)
        cmd = ["temperature", NIGHT_TEMP] if turn_on else ["identity"]
        ok = sh(["hyprctl", "hyprsunset"] + cmd).strip().lower() == "ok"
        if not ok:
            # Plan B: relanzar el demonio con la temperatura deseada
            sh(["pkill", "-x", "hyprsunset"])
            time.sleep(0.2)
            spawn(["hyprsunset", "-t", NIGHT_TEMP] if turn_on else ["hyprsunset"])
        if turn_on:
            open(NIGHT_STATE, "w").close()
        elif os.path.exists(NIGHT_STATE):
            os.remove(NIGHT_STATE)

    def launch(self, cmd):
        spawn(cmd)
        self.close()


ToolsPanel().run()
