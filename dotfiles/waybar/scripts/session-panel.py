#!/usr/bin/env python3
"""Panel de sesión: bloquear, suspender, hibernar, cerrar sesión, reiniciar, apagar.

  session-panel.py            → bajo el botón de la barra
  session-panel.py --center   → centrado y con fondo oscurecido (botón físico)
"""
import os
import pwd
import sys

import sys
sys.dont_write_bytecode = True
from popup_lib import C, GLib, Gtk, Popup, label, sh, spawn

CENTER = "--center" in sys.argv

CSS = f"""
#avatar {{
    background-color: {C['lilac']};
    color: {C['on']};
    border-radius: 999px;
    min-width: 44px;
    min-height: 44px;
    font-size: 19px;
    font-weight: 700;
    margin-right: 12px;
}}
button.act {{
    background-color: {C['high']};
    border-radius: 12px;
    min-width: 62px;
    min-height: 62px;
    padding: 0;
}}
.acticon {{ font-size: 24px; }}
.actlabel {{ color: {C['sub']}; font-size: 12px; margin-top: 6px; }}
#confirm {{
    background-color: #3c323b;
    border-radius: 10px;
    padding: 12px 14px;
    margin-top: 16px;
}}
#confirmtext {{ color: {C['text']}; font-weight: 600; }}
#confirmsub  {{ color: {C['sub']}; font-size: 11.5px; }}
button.go {{ background-color: {C['coral']}; color: {C['on']}; font-weight: 700; padding: 6px 16px; }}
button.go:hover {{ background-color: #ffc2c2; }}
""" + "".join(f"""
button.act.c-{k} .acticon {{ color: {C[k]}; }}
button.act.c-{k}:hover, button.act.c-{k}:focus {{ background-color: {C[k]}; box-shadow: none; }}
button.act.c-{k}:hover .acticon, button.act.c-{k}:focus .acticon {{ color: {C['on']}; }}
""" for k in ("lilac", "sky", "peri", "butter", "peach", "coral"))


def hibernate_ready():
    # Sin resume= en el arranque, hibernar perdería la sesión: lo desactivamos
    try:
        return "resume=" in open("/proc/cmdline").read()
    except OSError:
        return False


# id, icono, nombre, color, comando, pide confirmación, texto de confirmación
ACTIONS = [
    ("lock", "󰌾", "Bloquear", "lilac", "pidof hyprlock || hyprlock", False, ""),
    ("suspend", "󰤄", "Suspender", "sky", "systemctl suspend", False, ""),
    ("hibernate", "󰒲", "Hibernar", "peri", "systemctl hibernate", False, ""),
    ("logout", "󰍃", "Cerrar sesión", "butter", "hyprctl dispatch exit", True,
     "Se cerrarán todas las aplicaciones abiertas."),
    ("reboot", "󰜉", "Reiniciar", "peach", "systemctl reboot", True,
     "El equipo se reiniciará ahora."),
    ("poweroff", "󰐥", "Apagar", "coral", "systemctl poweroff", True,
     "El equipo se apagará ahora."),
]


class SessionPanel(Popup):
    def __init__(self):
        super().__init__("session", CSS,
                         halign="center" if CENTER else "end", margin_end=8,
                         dim=CENTER, keyboard="exclusive", width=360)
        user = pwd.getpwuid(os.getuid())
        name = (user.pw_gecos.split(",")[0] or user.pw_name)

        head = Gtk.Box()
        head.pack_start(label(name[:1].upper(), name="avatar", xalign=0.5), False, False, 0)
        t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        t.pack_start(label(name, name="title"), False, False, 0)
        up = sh(["uptime", "-p"]).replace("up ", "")
        up = (up.replace("weeks", "semanas").replace("week", "semana")
                .replace("days", "días").replace("day", "día")
                .replace("hours", "h").replace("hour", "h")
                .replace("minutes", "min").replace("minute", "min"))
        t.pack_start(label(f"Encendido desde hace {up}", name="subtitle"), False, False, 0)
        head.pack_start(t, True, True, 0)
        self.card.pack_start(head, False, False, 0)

        grid = Gtk.Grid(column_spacing=10, row_spacing=14, column_homogeneous=True, margin_top=18)
        first = None
        hib = hibernate_ready()
        for i, (aid, icon, text, color, cmd, confirm, why) in enumerate(ACTIONS):
            cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            b = Gtk.Button(halign=Gtk.Align.CENTER)
            b.get_style_context().add_class("act")
            b.get_style_context().add_class(f"c-{color}")
            b.add(label(icon, "acticon", xalign=0.5))
            if aid == "hibernate" and not hib:
                b.set_sensitive(False)
                b.set_tooltip_text("Hibernar aún no está configurado en este equipo")
            b.connect("clicked", lambda _b, a=ACTIONS[i]: self.pick(a))
            cell.pack_start(b, False, False, 0)
            cell.pack_start(label(text, "actlabel", xalign=0.5), False, False, 0)
            grid.attach(cell, i % 3, i // 3, 1, 1)
            first = first or b
        self.card.pack_start(grid, False, False, 0)

        self.confirm_slot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.card.pack_start(self.confirm_slot, False, False, 0)
        if CENTER:   # con el botón físico se puede elegir con flechas y Enter
            self.keep_focus = True
            GLib.idle_add(first.grab_focus)

    def pick(self, action):
        aid, icon, text, color, cmd, confirm, why = action
        if not confirm:
            self.run_cmd(cmd)
            return
        for c in self.confirm_slot.get_children():
            c.destroy()
        box = Gtk.Box(name="confirm", spacing=10)
        t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        t.pack_start(label(f"¿{text}?", name="confirmtext"), False, False, 0)
        t.pack_start(label(why, name="confirmsub"), False, False, 0)
        box.pack_start(t, True, True, 0)
        no = Gtk.Button(label="Cancelar", valign=Gtk.Align.CENTER)
        no.connect("clicked", lambda _b: [c.destroy() for c in self.confirm_slot.get_children()])
        go = Gtk.Button(label=text, valign=Gtk.Align.CENTER)
        go.get_style_context().add_class("go")
        go.connect("clicked", lambda _b: self.run_cmd(cmd))
        box.pack_end(go, False, False, 0)
        box.pack_end(no, False, False, 0)
        self.confirm_slot.pack_start(box, False, False, 0)
        self.confirm_slot.show_all()
        go.grab_focus()

    def run_cmd(self, cmd):
        # Cerrar primero para que el panel no salga en la pantalla de bloqueo
        spawn(f"sleep 0.25; {cmd}")
        self.close()


SessionPanel().run()
