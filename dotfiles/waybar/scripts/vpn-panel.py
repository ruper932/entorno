#!/usr/bin/env python3
"""Panel flotante de VPN para Waybar (perfiles WireGuard/OpenVPN de NetworkManager).

Conectar/desconectar perfiles e importar archivos .conf de WireGuard desde Descargas.
Los avisos se muestran en el propio panel (sin notificaciones).
"""
import glob
import os

import sys
sys.dont_write_bytecode = True
from popup_lib import (C, GLib, Gtk, Popup, button, label, refresh_waybar,
                       run_async, section, separator, sh, spawn)

SIGNAL = 11
DL_DIRS = [os.path.expanduser("~/Descargas"), os.path.expanduser("~/Downloads")]
CSS = f"""
.row.connected {{ background-color: #2f3a36; }}
.row.connected .rowicon {{ color: {C['mint']}; }}
.rowsub.ok {{ color: {C['mint']}; }}
#subtitle.err {{ color: {C['coral']}; }}
button.primary {{ background-color: {C['mint']}; }}
button.primary:hover {{ background-color: #cdf5dc; }}
"""


def profiles():
    """[(nombre, tipo, activo)] de las conexiones VPN de NetworkManager."""
    out = sh(["nmcli", "-t", "-f", "NAME,TYPE,ACTIVE", "connection", "show"])
    res = []
    for line in out.splitlines():
        # nmcli -t escapa los ":" del nombre como "\:"
        parts = line.replace("\\:", "\0").split(":")
        if len(parts) == 3 and parts[1] in ("wireguard", "vpn"):
            res.append((parts[0].replace("\0", ":"), parts[1], parts[2] in ("yes", "sí")))
    return res


class VpnPanel(Popup):
    def __init__(self):
        super().__init__("vpn", CSS, halign="end", margin_end=300, width=380)
        self.items, self.busy, self.msg = [], set(), ""

        self.header("󰦝", C["mint"], "VPN")
        self.listbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.card.pack_start(self.listbox, True, True, 0)
        self.card.pack_start(separator(), False, False, 0)
        foot = Gtk.Box(spacing=8, margin_top=12)
        foot.pack_start(button("󰇚  Descargar .conf de Proton", "footer", self.open_proton), False, False, 0)
        self.card.pack_start(foot, False, False, 0)

        self.reload()
        GLib.timeout_add_seconds(3, self.reload)

    def reload(self):
        self.items = profiles()
        self.render()
        return True

    def say(self, text, error=False):
        ctx = self.subtitle.get_style_context()
        (ctx.add_class if error else ctx.remove_class)("err")
        self.subtitle.set_text(text)

    # ── Acciones ───────────────────────────────────────────────
    def act(self, key, cmd, ok_msg, fail_msg, after=None):
        self.busy.add(key)
        self.render()

        def done(ok, out):
            self.busy.discard(key)
            if ok and after:
                after()
            self.msg = ok_msg if ok else f"Error: {fail_msg} ({out.splitlines()[-1] if out else '?'})"
            refresh_waybar(SIGNAL)
            self.reload()
        run_async(cmd, done)

    def connect(self, name, up):
        self.act(name, ["nmcli", "connection", "up" if up else "down", name],
                 f"{'Conectada' if up else 'Desconectada'}: {name}",
                 f"no se pudo {'conectar' if up else 'desconectar'} {name}")

    def import_conf(self, path):
        name = os.path.basename(path)[:-5]
        # NM usa el nombre del archivo como interfaz: máximo 15 caracteres
        if len(name) > 15:
            self.msg = f"Error: renombra «{name}.conf» a 15 caracteres o menos"
            self.render()
            return
        self.act(path, ["nmcli", "connection", "import", "type", "wireguard", "file", path],
                 f"Importado: {name}", f"no se pudo importar {name}",
                 after=lambda: sh(["nmcli", "connection", "modify", name, "connection.autoconnect", "no"]))

    def open_proton(self):
        spawn(["xdg-open", "https://account.protonvpn.com/downloads"])
        self.close()

    # ── Interfaz ───────────────────────────────────────────────
    def row(self, key, icon, name, sub, ok, btn_text, btn_cls, cb, *args):
        row = Gtk.Box(spacing=10)
        row.get_style_context().add_class("row")
        if ok:
            row.get_style_context().add_class("connected")
        row.pack_start(label(icon, "rowicon"), False, False, 0)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        nm = label(name, "rowname")
        nm.set_ellipsize(3)
        nm.set_max_width_chars(22)
        texts.pack_start(nm, False, False, 0)
        texts.pack_start(label("Trabajando…" if key in self.busy else sub,
                               ["rowsub"] + (["ok"] if ok else [])), False, False, 0)
        row.pack_start(texts, True, True, 0)
        if key in self.busy:
            row.pack_end(Gtk.Spinner(active=True), False, False, 4)
        else:
            row.pack_end(button(btn_text, btn_cls, cb, *args, valign=Gtk.Align.CENTER), False, False, 0)
        self.listbox.pack_start(row, False, False, 2)

    def render(self):
        for c in self.listbox.get_children():
            c.destroy()
        active = [n for n, _, a in self.items if a]
        if self.msg:
            self.say(self.msg, self.msg.startswith("Error"))
        elif active:
            self.say("Conectada: " + ", ".join(active))
        else:
            self.say("Desconectada" if self.items else "Sin perfiles")

        if self.items:
            self.listbox.pack_start(section("Mis perfiles"), False, False, 0)
            for name, kind, on in sorted(self.items, key=lambda i: (not i[2], i[0].lower())):
                sub = ("Conectada" if on else "WireGuard" if kind == "wireguard" else "OpenVPN")
                self.row(name, "󰦝" if on else "󰦞", name, sub, on,
                         "Desconectar" if on else "Conectar", None if on else "primary",
                         self.connect, name, not on)

        known = {n for n, _, _ in self.items}
        confs = [f for d in DL_DIRS for f in sorted(glob.glob(os.path.join(d, "*.conf")))
                 if os.path.basename(f)[:-5] not in known]
        if confs:
            self.listbox.pack_start(section("En Descargas"), False, False, 0)
            for f in confs:
                self.row(f, "󰈔", os.path.basename(f), "Archivo WireGuard sin importar", False,
                         "Importar", "primary", self.import_conf, f)

        if not self.items and not confs:
            self.listbox.pack_start(label("󰦞\n\nNo hay perfiles VPN.\nDescarga un .conf de WireGuard\n"
                                          "y aparecerá aquí para importarlo.",
                                          name="empty", xalign=0.5,
                                          justify=Gtk.Justification.CENTER), False, False, 0)
        self.listbox.show_all()

    def on_close(self):
        refresh_waybar(SIGNAL)


VpnPanel().run()
