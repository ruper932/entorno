#!/usr/bin/env python3
"""Panel flotante de Tailscale para Waybar.

Interruptor para conectar/desconectar y lista de equipos de la tailnet.
Los avisos se muestran en el propio panel (sin notificaciones).
Requiere operador para no pedir sudo: sudo tailscale set --operator=$USER
"""
import json

import sys
sys.dont_write_bytecode = True
from popup_lib import (C, GLib, Gtk, Popup, button, label, refresh_waybar,
                       run_async, section, separator, sh, spawn)

SIGNAL = 10
CSS = f"""
button.toggle:checked {{ background-color: {C['peri']}; }}
.row.self .rowicon {{ color: {C['peri']}; }}
.rowsub.ok {{ color: {C['mint']}; }}
#subtitle.err {{ color: {C['coral']}; }}
"""
OS_ICONS = {"linux": "󰌽", "windows": "󰖳", "macOS": "󰀵", "iOS": "󰀷", "android": "󰀲"}


def status():
    try:
        return json.loads(sh(["tailscale", "status", "--json"]) or "{}")
    except ValueError:
        return {}


class TailscalePanel(Popup):
    def __init__(self):
        super().__init__("tailscale", CSS, halign="end", margin_end=280, width=380)
        self.st, self.busy, self.msg = {}, False, ""

        head = self.header("󱗼", C["peri"], "Tailscale")
        self.switch = Gtk.ToggleButton(valign=Gtk.Align.CENTER)
        self.switch.get_style_context().add_class("toggle")
        self.switch_handler = self.switch.connect("toggled", self.toggle)
        head.pack_end(self.switch, False, False, 0)

        self.listbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.card.pack_start(self.listbox, True, True, 0)
        self.card.pack_start(separator(), False, False, 0)
        foot = Gtk.Box(spacing=8, margin_top=12)
        self.copy_btn = button("󰆏  Copiar mi IP", "footer", self.copy_self)
        foot.pack_start(self.copy_btn, False, False, 0)
        foot.pack_end(button("󰖟  Consola", "footer", self.open_admin), False, False, 0)
        self.card.pack_start(foot, False, False, 0)

        self.reload()
        GLib.timeout_add_seconds(3, self.reload)

    def reload(self):
        if not self.busy:
            self.st = status()
            self.render()
        return True

    def say(self, text, error=False):
        self.msg = text
        ctx = self.subtitle.get_style_context()
        (ctx.add_class if error else ctx.remove_class)("err")
        self.subtitle.set_text(text)

    # ── Acciones ───────────────────────────────────────────────
    def toggle(self, sw):
        cmd = "up" if sw.get_active() else "down"
        self.busy = True
        self.switch.set_sensitive(False)
        self.say("Conectando…" if cmd == "up" else "Desconectando…")

        def done(ok, out):
            self.busy = False
            self.msg = ""
            if not ok:
                hint = " (falta: sudo tailscale set --operator=$USER)" if "denied" in out.lower() else ""
                self.msg = f"Error: {out.splitlines()[-1] if out else cmd}{hint}"
            refresh_waybar(SIGNAL)
            self.reload()
        run_async(["tailscale", cmd], done)

    def copy(self, ip, who):
        spawn(["wl-copy", ip])
        self.say(f"IP de {who} copiada: {ip}")

    def copy_self(self):
        me = self.st.get("Self", {})
        ips = me.get("TailscaleIPs") or []
        if ips:
            self.copy(ips[0], "este equipo")

    def open_admin(self):
        spawn(["xdg-open", "https://login.tailscale.com/admin/machines"])
        self.close()

    # ── Interfaz ───────────────────────────────────────────────
    def peer_row(self, p, is_self=False):
        row = Gtk.Box(spacing=10)
        row.get_style_context().add_class("row")
        if is_self:
            row.get_style_context().add_class("self")
        row.pack_start(label(OS_ICONS.get(p.get("OS", ""), "󰍹"), "rowicon"), False, False, 0)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        name = label(p.get("HostName", "?") + ("  (este equipo)" if is_self else ""), "rowname")
        name.set_ellipsize(3)
        name.set_max_width_chars(22)
        texts.pack_start(name, False, False, 0)
        ip = (p.get("TailscaleIPs") or [""])[0]
        online = is_self or p.get("Online")
        texts.pack_start(label(f"{ip}   ·   {'En línea' if online else 'Desconectado'}",
                               ["rowsub"] + (["ok"] if online else [])), False, False, 0)
        row.pack_start(texts, True, True, 0)
        if ip:
            row.pack_end(button("󰆏", None, self.copy, ip, p.get("HostName", ""),
                                tooltip_text="Copiar IP", valign=Gtk.Align.CENTER), False, False, 0)
        self.listbox.pack_start(row, False, False, 2)

    def render(self):
        for c in self.listbox.get_children():
            c.destroy()
        state = self.st.get("BackendState", "")
        running = state == "Running"

        self.switch.handler_block(self.switch_handler)
        self.switch.set_active(running)
        self.switch.handler_unblock(self.switch_handler)
        self.switch.set_sensitive(state in ("Running", "Stopped"))
        self.switch.set_label("󱗼  Activado" if running else "󱗼  Apagado")
        self.copy_btn.set_sensitive(running)

        if self.msg:
            self.say(self.msg, self.msg.startswith("Error"))
        elif running:
            n = sum(1 for p in (self.st.get("Peer") or {}).values() if p.get("Online"))
            tailnet = (self.st.get("CurrentTailnet") or {}).get("Name", "")
            self.say(f"{tailnet}  ·  {n} equipo{'s' if n != 1 else ''} en línea" if tailnet
                     else f"{n} equipos en línea")
        elif state == "NeedsLogin":
            self.say("Necesita iniciar sesión: ejecuta «tailscale up»", True)
        elif not state:
            self.say("El servicio tailscaled no está activo", True)
        else:
            self.say("Desconectado")

        if not running:
            self.listbox.pack_start(label("󱗼\n\nTailscale está apagado.\nActívalo para ver tus equipos.",
                                          name="empty", xalign=0.5,
                                          justify=Gtk.Justification.CENTER), False, False, 0)
            self.listbox.show_all()
            return

        self.listbox.pack_start(section("Este equipo"), False, False, 0)
        self.peer_row(self.st.get("Self", {}), is_self=True)
        peers = sorted((self.st.get("Peer") or {}).values(),
                       key=lambda p: (not p.get("Online"), p.get("HostName", "").lower()))
        if peers:
            self.listbox.pack_start(section("Mis equipos"), False, False, 0)
            for p in peers[:8]:
                self.peer_row(p)
        self.listbox.show_all()

    def on_close(self):
        refresh_waybar(SIGNAL)


TailscalePanel().run()
