#!/usr/bin/env python3
"""Panel flotante de Wi-Fi (NetworkManager vía nmcli)."""
import os

import sys
sys.dont_write_bytecode = True
from popup_lib import (C, GLib, Gtk, Popup, button, in_thread, label,
                       notify, run_async, section, separator, sh, spawn)

IFACE = "wlan0"
HERE = os.path.dirname(os.path.abspath(__file__))

CSS = f"""
#hero {{
    background-color: #323744;   /* cielo al 12 % sobre la tarjeta */
    border-radius: 10px;
    padding: 14px 16px;
    margin-top: 14px;
}}
#heroicon {{ color: {C['sky']}; font-size: 30px; margin-right: 12px; }}
#herossid {{ color: {C['text']}; font-size: 18px; font-weight: 700; }}
#herostate {{ color: {C['sky']}; font-size: 12px; font-weight: 600; }}
.factkey {{ color: {C['sub']}; font-size: 11.5px; }}
.factval {{ color: {C['text']}; font-weight: 600; }}
button.toggle:checked {{ background-color: {C['sky']}; }}
button.primary {{ background-color: {C['sky']}; }}
button.primary:hover {{ background-color: #c2e7f8; }}
.sig-strong {{ color: {C['mint']}; }}
.sig-mid    {{ color: {C['sky']}; }}
.sig-weak   {{ color: {C['butter']}; }}
.sig-bad    {{ color: {C['coral']}; }}
.pwbox {{ margin: 4px 10px 8px 50px; }}
.error {{ color: {C['coral']}; font-size: 11.5px; margin: 0 10px 6px 50px; }}
"""


def sig_icon(s):
    return "󰤨" if s >= 75 else "󰤥" if s >= 50 else "󰤢" if s >= 25 else "󰤟"


def sig_class(s):
    return "sig-strong" if s >= 70 else "sig-mid" if s >= 50 else "sig-weak" if s >= 30 else "sig-bad"


def ip_gw(dev):
    info = dict(l.split(":", 1) for l in sh(
        ["nmcli", "-t", "-f", "IP4.ADDRESS,IP4.GATEWAY", "device", "show", dev]).splitlines()
        if ":" in l)
    return info.get("IP4.ADDRESS[1]", "").split("/")[0], info.get("IP4.GATEWAY", "")


def read_wired():
    """Primer dispositivo ethernet conectado, o None."""
    for line in sh(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device"]).splitlines():
        dev, typ, state = (line.split(":") + ["", ""])[:3]
        if typ == "ethernet" and state == "connected":
            ip, gw = ip_gw(dev)
            try:
                speed = open(f"/sys/class/net/{dev}/speed").read().strip()
            except OSError:
                speed = ""
            return {"dev": dev, "ip": ip, "gw": gw, "speed": speed}
    return None


def read_state():
    """Lee todo el estado de red (se ejecuta en un hilo)."""
    route = sh(["ip", "-4", "route", "get", "1.1.1.1"]).split()
    st = {"radio": sh(["nmcli", "radio", "wifi"]) == "enabled", "nets": [], "saved": set(),
          "active": None, "wired": read_wired(),
          "primary": route[route.index("dev") + 1] if "dev" in route else None}
    for line in sh(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"]).splitlines():
        name, _, typ = line.rpartition(":")
        if typ == "802-11-wireless":
            st["saved"].add(name.replace("\\:", ":"))
    seen = {}
    out = sh(["nmcli", "-t", "-e", "no", "-f", "IN-USE,SIGNAL,SECURITY,FREQ,CHAN,SSID",
              "device", "wifi", "list", "ifname", IFACE, "--rescan", "no"])
    for line in out.splitlines():
        parts = line.split(":", 5)
        if len(parts) < 6 or not parts[5]:
            continue
        inuse, sig, sec, freq, chan, ssid = parts
        sig = int(sig or 0)
        net = {"ssid": ssid, "signal": sig, "security": sec if sec not in ("", "--") else "",
               "freq": int(freq.split()[0] or 0), "chan": chan, "active": inuse == "*"}
        if ssid not in seen or net["active"] or sig > seen[ssid]["signal"]:
            seen[ssid] = net
    st["nets"] = sorted(seen.values(), key=lambda n: (-n["active"], -n["signal"]))
    act = next((n for n in st["nets"] if n["active"]), None)
    if act:
        act["ip"], act["gw"] = ip_gw(IFACE)
        link = sh(["iw", "dev", IFACE, "link"])
        rate = [l.split(":", 1)[1].split()[0] for l in link.splitlines() if "rx bitrate" in l]
        act["rate"] = rate[0] if rate else ""
        st["active"] = act
    return st


class WifiPanel(Popup):
    def __init__(self):
        super().__init__("wifi", CSS, halign="end", margin_end=320, width=390)
        self.state = None
        self.expanded = None      # SSID con el cuadro de contraseña abierto
        self.errors = {}          # SSID -> mensaje
        self.busy = set()
        self.scanning = False

        head = self.header("󰤨", C["sky"], "Wi-Fi")
        self.toggle = Gtk.ToggleButton(valign=Gtk.Align.CENTER)
        self.toggle.get_style_context().add_class("toggle")
        self.toggle_handler = self.toggle.connect("toggled", self.on_toggle)
        head.pack_end(self.toggle, False, False, 0)

        self.hero_slot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.card.pack_start(self.hero_slot, False, False, 0)

        self.listbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.card.pack_start(self.listbox, True, True, 0)
        self.card.pack_start(separator(), False, False, 0)

        foot = Gtk.Box(spacing=8, margin_top=12)
        self.scan_btn = Gtk.Button()
        self.scan_btn.get_style_context().add_class("footer")
        sb = Gtk.Box(spacing=8)
        self.spinner = Gtk.Spinner()
        self.scan_lbl = Gtk.Label(label="󰑓  Buscar redes")
        sb.pack_start(self.spinner, False, False, 0)
        sb.pack_start(self.scan_lbl, False, False, 0)
        self.scan_btn.add(sb)
        self.scan_btn.connect("clicked", lambda _b: self.rescan())
        foot.pack_start(self.scan_btn, False, False, 0)
        foot.pack_end(button("󰒓", "footer", self.open_settings,
                             tooltip_text="Ajustes avanzados de red"), False, False, 0)
        foot.pack_end(button("󰓅  Velocidad", "footer", self.speedtest,
                             tooltip_text="Medir bajada, subida y ping"), False, False, 0)
        self.card.pack_start(foot, False, False, 0)

        self.listbox.pack_start(label("Cargando redes…", name="empty", xalign=0.5), False, False, 0)
        self.refresh()
        self.rescan()          # la lista en caché de NetworkManager suele estar incompleta
        GLib.timeout_add_seconds(6, self.refresh)

    # ── Datos ──────────────────────────────────────────────────
    def refresh(self):
        if self.expanded is None:   # no redibujar mientras se escribe la contraseña
            in_thread(read_state, self.apply)
        return True

    def apply(self, st):
        if st is None:
            return
        self.state = st
        self.render()

    # ── Acciones ───────────────────────────────────────────────
    def on_toggle(self, btn):
        on = btn.get_active()
        run_async(["nmcli", "radio", "wifi", "on" if on else "off"],
                  lambda ok, out: (ok or notify("Wi-Fi", "No se pudo cambiar el Wi-Fi", out),
                                   GLib.timeout_add(1500, self.refresh)))

    def rescan(self):
        self.scanning = True
        self.render()

        def done(_ok, _out):
            GLib.timeout_add(2500, self._end_scan)
        run_async(["nmcli", "device", "wifi", "rescan", "ifname", IFACE], done)

    def _end_scan(self):
        self.scanning = False
        self.refresh()
        return False

    def connect_to(self, net, password=None):
        ssid = net["ssid"]
        self.errors.pop(ssid, None)
        if ssid in self.state["saved"] and password is None:
            cmd = ["nmcli", "connection", "up", "id", ssid]
        elif net["security"] and password is None:
            self.expanded = ssid
            self.render()
            return
        else:
            cmd = ["nmcli", "device", "wifi", "connect", ssid, "ifname", IFACE]
            if password:
                cmd += ["password", password]
        self.expanded = None
        self.busy.add(ssid)
        self.render()

        def done(ok, out):
            self.busy.discard(ssid)
            if ok:
                notify("Wi-Fi", f"Conectado a {ssid}")
            else:
                msg = out.splitlines()[-1] if out else "error desconocido"
                if "Secrets were required" in out or "password" in out.lower():
                    msg = "Contraseña incorrecta. Vuelve a intentarlo."
                    self.expanded = ssid
                    # NM guarda un perfil roto si la clave falla: lo quitamos
                    if ssid not in self.state["saved"]:
                        sh(["nmcli", "connection", "delete", "id", ssid])
                self.errors[ssid] = msg
            in_thread(read_state, self.apply)
        run_async(cmd, done)

    def disconnect(self, net):
        self.busy.add(net["ssid"])
        self.render()
        run_async(["nmcli", "device", "disconnect", IFACE],
                  lambda ok, out: (self.busy.discard(net["ssid"]), in_thread(read_state, self.apply)))

    def forget(self, net):
        ssid = net["ssid"]
        run_async(["nmcli", "connection", "delete", "id", ssid],
                  lambda ok, out: (notify("Wi-Fi", f"Red olvidada: {ssid}" if ok else f"No se pudo olvidar {ssid}"),
                                   in_thread(read_state, self.apply)))

    def copy_ip(self, ip):
        spawn(["sh", "-c", f"printf %s '{ip}' | wl-copy"])
        notify("Red", "IP copiada", ip)

    def speedtest(self):
        spawn([os.path.join(HERE, "speedtest.sh")])
        self.close()

    def open_settings(self):
        spawn(["nm-connection-editor"])
        self.close()

    # ── Interfaz ───────────────────────────────────────────────
    def hero(self, n):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, name="hero")
        top = Gtk.Box()
        top.pack_start(label(sig_icon(n["signal"]), name="heroicon"), False, False, 0)
        t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        ssid = label(n["ssid"], name="herossid")
        ssid.set_ellipsize(3)
        t.pack_start(ssid, False, False, 0)
        backup = self.state["wired"] and self.state["primary"] != IFACE
        t.pack_start(label("Conectado · en reserva" if backup else "Conectado", name="herostate"),
                     False, False, 0)
        top.pack_start(t, True, True, 0)
        if n["ssid"] in self.busy:
            top.pack_end(Gtk.Spinner(active=True), False, False, 0)
        else:
            top.pack_end(button("Desconectar", None, self.disconnect, n, valign=Gtk.Align.CENTER),
                         False, False, 0)
        box.pack_start(top, False, False, 0)

        band = "5 GHz" if n["freq"] >= 5000 else "2,4 GHz"
        facts = [("Dirección IP", n.get("ip") or "—"), ("Puerta de enlace", n.get("gw") or "—"),
                 ("Señal", f"{n['signal']} %"), ("Banda y canal", f"{band}, canal {n['chan']}")]
        if n.get("rate"):
            facts.append(("Velocidad del enlace", f"{float(n['rate']):.0f} Mbit/s"))
        box.pack_start(self.facts_grid(facts, n.get("ip")), False, False, 0)
        return box

    def wired_hero(self, w, in_use):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, name="hero")
        top = Gtk.Box()
        top.pack_start(label("󰈀", name="heroicon"), False, False, 0)
        t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        t.pack_start(label(f"Cable · {w['dev']}", name="herossid"), False, False, 0)
        t.pack_start(label("Conectado · en uso" if in_use else "Conectado", name="herostate"),
                     False, False, 0)
        top.pack_start(t, True, True, 0)
        box.pack_start(top, False, False, 0)
        facts = [("Dirección IP", w["ip"] or "—"), ("Puerta de enlace", w["gw"] or "—")]
        if w["speed"] not in ("", "-1"):   # -1 = el driver no informa la velocidad
            facts.append(("Velocidad del enlace", f"{w['speed']} Mbit/s"))
        box.pack_start(self.facts_grid(facts, w["ip"]), False, False, 0)
        return box

    def facts_grid(self, facts, ip):
        grid = Gtk.Grid(column_spacing=18, row_spacing=8, margin_top=12, column_homogeneous=True)
        for i, (k, v) in enumerate(facts):
            cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            cell.pack_start(label(k, "factkey"), False, False, 0)
            cell.pack_start(label(v, "factval", selectable=False), False, False, 0)
            grid.attach(cell, i % 2, i // 2, 1, 1)
        if ip:
            grid.attach(button("󰆏  Copiar IP", None, self.copy_ip, ip, halign=Gtk.Align.START,
                               valign=Gtk.Align.END), len(facts) % 2, len(facts) // 2, 1, 1)
        return grid

    def net_row(self, n):
        wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        row = Gtk.Box(spacing=10)
        row.get_style_context().add_class("row")
        ic = label(sig_icon(n["signal"]), ["rowicon", sig_class(n["signal"])])
        row.pack_start(ic, False, False, 0)

        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        name = label(n["ssid"], "rowname")
        name.set_ellipsize(3)
        name.set_max_width_chars(22)
        texts.pack_start(name, False, False, 0)
        saved = n["ssid"] in self.state["saved"]
        bits = ["Guardada" if saved else ("Protegida" if n["security"] else "Abierta, sin contraseña")]
        if n["freq"] >= 5000:
            bits.append("5 GHz")
        sub = "  ".join(bits) + ("  󰌾" if n["security"] and not saved else "")
        texts.pack_start(label(sub, "rowsub"), False, False, 0)
        row.pack_start(texts, True, True, 0)

        if n["ssid"] in self.busy:
            row.pack_end(Gtk.Spinner(active=True), False, False, 4)
        else:
            if saved:
                row.pack_end(button("󰆴", "danger", self.forget, n, valign=Gtk.Align.CENTER,
                                    tooltip_text="Olvidar esta red"), False, False, 0)
            if self.expanded != n["ssid"]:
                row.pack_end(button("Conectar", "primary", self.connect_to, n,
                                    valign=Gtk.Align.CENTER), False, False, 0)
        wrap.pack_start(row, False, False, 1)

        if self.expanded == n["ssid"]:
            pw = Gtk.Box(spacing=6)
            pw.get_style_context().add_class("pwbox")
            entry = Gtk.Entry(placeholder_text="Contraseña", visibility=False, hexpand=True)
            entry.set_input_purpose(Gtk.InputPurpose.PASSWORD)
            eye = button("󰈈", None, lambda: (entry.set_visibility(not entry.get_visibility())),
                         tooltip_text="Mostrar u ocultar")
            go = button("Unirse", "primary", lambda: self.connect_to(n, entry.get_text())
                        if entry.get_text() else None)
            cancel = button("󰅖", None, self.cancel_password, tooltip_text="Cancelar")
            entry.connect("activate", lambda e: self.connect_to(n, e.get_text()) if e.get_text() else None)
            for w, exp in ((entry, True), (eye, False), (go, False), (cancel, False)):
                pw.pack_start(w, exp, exp, 0)
            wrap.pack_start(pw, False, False, 0)
            GLib.idle_add(entry.grab_focus)
        if n["ssid"] in self.errors:
            wrap.pack_start(label(self.errors[n["ssid"]], "error"), False, False, 0)
        return wrap

    def cancel_password(self):
        self.expanded = None
        self.render()

    def render(self):
        st = self.state
        for c in self.hero_slot.get_children() + self.listbox.get_children():
            c.destroy()

        scanning = self.scanning
        self.spinner.set_visible(scanning)
        (self.spinner.start if scanning else self.spinner.stop)()
        self.scan_lbl.set_text("Buscando…" if scanning else "󰑓  Buscar redes")
        ctx = self.scan_btn.get_style_context()
        (ctx.add_class if scanning else ctx.remove_class)("busy")
        if st is None:
            return
        wired = st["wired"]
        wired_main = bool(wired) and st["primary"] == wired["dev"]
        if wired:
            self.hero_slot.pack_start(self.wired_hero(wired, wired_main), False, False, 0)
            self.hero_slot.show_all()

        self.toggle.handler_block(self.toggle_handler)
        self.toggle.set_active(st["radio"])
        self.toggle.handler_unblock(self.toggle_handler)
        self.toggle.set_label("󰖩  Activado" if st["radio"] else "󰖪  Apagado")
        self.scan_btn.set_sensitive(st["radio"])

        if not st["radio"]:
            self.subtitle.set_text("Por cable · Wi-Fi apagado" if wired else "Apagado")
            self.listbox.pack_start(label("󰖪\n\nEl Wi-Fi está apagado.\nActívalo para ver las redes.",
                                          name="empty", xalign=0.5,
                                          justify=Gtk.Justification.CENTER), False, False, 0)
            self.listbox.show_all()
            return

        act = st["active"]
        self.subtitle.set_text("Por cable" if wired_main else "Conectado" if act else "Sin conexión")
        if act:
            self.hero_slot.pack_start(self.hero(act), False, False, 0)

        others = [n for n in st["nets"] if not n["active"]]
        saved = [n for n in others if n["ssid"] in st["saved"]]
        rest = [n for n in others if n["ssid"] not in st["saved"]][:max(0, 7 - len(saved))]
        if saved:
            self.listbox.pack_start(section("Redes guardadas"), False, False, 0)
            for n in saved:
                self.listbox.pack_start(self.net_row(n), False, False, 0)
        if rest:
            self.listbox.pack_start(section("Otras redes"), False, False, 0)
            for n in rest:
                self.listbox.pack_start(self.net_row(n), False, False, 0)
        if not others:
            self.listbox.pack_start(label("No se ven otras redes.\nPulsa «Buscar redes».",
                                          name="empty", xalign=0.5,
                                          justify=Gtk.Justification.CENTER), False, False, 0)
        self.hero_slot.show_all()
        self.listbox.show_all()


WifiPanel().run()
