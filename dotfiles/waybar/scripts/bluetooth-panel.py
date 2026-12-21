#!/usr/bin/env python3
"""Panel flotante de Bluetooth para Waybar (BlueZ por D-Bus).

Clic en el icono: abre / cierra. Clic fuera o Esc: cierra.
"""
import subprocess

import sys
sys.dont_write_bytecode = True
from popup_lib import (C, GLib, Gtk, Popup, button, label, notify, refresh_waybar,
                       run_async, section, separator, spawn)
from gi.repository import Gio  # noqa: E402

BLUEZ = "org.bluez"
ADAPTER_IF = "org.bluez.Adapter1"
DEVICE_IF = "org.bluez.Device1"
BATTERY_IF = "org.bluez.Battery1"
PROPS_IF = "org.freedesktop.DBus.Properties"

CSS = f"""
.row.connected {{ background-color: #333545; }}
.row.connected .rowicon {{ color: {C['peri']}; }}
.rowsub.ok {{ color: {C['mint']}; }}
button.toggle:checked {{ background-color: {C['peri']}; }}
"""

ICONS = {
    "audio-headset": "󰋋", "audio-headphones": "󰋋", "audio-card": "󰓃",
    "input-mouse": "󰍽", "input-keyboard": "󰌌", "input-gaming": "󰊴",
    "input-tablet": "󰓶", "phone": "󰏲", "computer": "󰟀",
    "video-display": "󰍹", "printer": "󰐪", "camera-photo": "󰄀",
}


def bt_notify(msg):
    notify("Bluetooth", msg)


class BluetoothPanel(Popup):
    def __init__(self):
        super().__init__("bluetooth", CSS, halign="end", margin_end=110, width=380)
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        self.adapter_path = None
        self.adapter = {}
        self.devices = {}
        self.busy = set()
        self.we_started_scan = False
        self.pending = 0

        for sig in ("InterfacesAdded", "InterfacesRemoved"):
            self.bus.signal_subscribe(BLUEZ, "org.freedesktop.DBus.ObjectManager", sig,
                                      None, None, Gio.DBusSignalFlags.NONE, self.on_change)
        self.bus.signal_subscribe(BLUEZ, PROPS_IF, "PropertiesChanged",
                                  None, None, Gio.DBusSignalFlags.NONE, self.on_change)

        head = self.header("󰂯", C["peri"], "Bluetooth")
        self.switch = Gtk.ToggleButton(valign=Gtk.Align.CENTER)
        self.switch.get_style_context().add_class("toggle")
        self.switch_handler = self.switch.connect("toggled", self.toggle_power)
        head.pack_end(self.switch, False, False, 0)

        self.listbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.card.pack_start(self.listbox, True, True, 0)
        self.card.pack_start(separator(), False, False, 0)

        foot = Gtk.Box(spacing=8, margin_top=12)
        self.scan_btn = Gtk.Button()
        self.scan_btn.get_style_context().add_class("footer")
        sb = Gtk.Box(spacing=8)
        self.spinner = Gtk.Spinner()
        self.scan_label = Gtk.Label()
        sb.pack_start(self.spinner, False, False, 0)
        sb.pack_start(self.scan_label, False, False, 0)
        self.scan_btn.add(sb)
        self.scan_btn.connect("clicked", self.toggle_scan)
        foot.pack_start(self.scan_btn, False, False, 0)
        foot.pack_end(button("󰕾  Audio", "footer", self.open_audio), False, False, 0)
        self.card.pack_start(foot, False, False, 0)

        self.reload()

    # ── D-Bus ──────────────────────────────────────────────────
    def call(self, path, iface, method, params=None, done=None):
        def cb(bus, res):
            try:
                bus.call_finish(res)
                ok, err = True, ""
            except GLib.Error as e:
                ok, err = False, e.message.split(":")[-1].strip()
            if done:
                done(ok, err)
        self.bus.call(BLUEZ, path, iface, method, params, None,
                      Gio.DBusCallFlags.NONE, 40000, None, cb)

    def set_prop(self, path, iface, name, value, done=None):
        self.call(path, PROPS_IF, "Set", GLib.Variant("(ssv)", (iface, name, value)), done)

    def reload(self):
        res = self.bus.call_sync(BLUEZ, "/", "org.freedesktop.DBus.ObjectManager",
                                 "GetManagedObjects", None, None,
                                 Gio.DBusCallFlags.NONE, 5000, None)
        self.devices, self.adapter_path = {}, None
        for path, ifaces in res.unpack()[0].items():
            if ADAPTER_IF in ifaces and self.adapter_path is None:
                self.adapter_path, self.adapter = path, ifaces[ADAPTER_IF]
            if DEVICE_IF in ifaces:
                d = dict(ifaces[DEVICE_IF])
                if BATTERY_IF in ifaces:
                    d["Battery"] = ifaces[BATTERY_IF].get("Percentage")
                self.devices[path] = d
        self.render()
        return False

    def on_change(self, *_):
        self.pending += 1
        n = self.pending
        GLib.timeout_add(250, lambda: self.reload() if n == self.pending else False)

    # ── Acciones ───────────────────────────────────────────────
    def toggle_power(self, sw):
        on = sw.get_active()
        if bool(self.adapter.get("Powered")) == on or not self.adapter_path:
            return
        if on:
            subprocess.run(["rfkill", "unblock", "bluetooth"], check=False)

        def done(ok, err):
            if not ok:
                bt_notify(f"No se pudo {'activar' if on else 'desactivar'} el Bluetooth: {err}")
            refresh_waybar(8)
        self.set_prop(self.adapter_path, ADAPTER_IF, "Powered", GLib.Variant("b", on), done)

    def toggle_scan(self, _b):
        if self.adapter.get("Discovering"):
            self.call(self.adapter_path, ADAPTER_IF, "StopDiscovery")
            self.we_started_scan = False
        else:
            self.we_started_scan = True
            self.call(self.adapter_path, ADAPTER_IF, "StartDiscovery",
                      done=lambda ok, err: ok or bt_notify(f"No se pudo buscar: {err}"))
            GLib.timeout_add_seconds(25, self.stop_scan)

    def stop_scan(self):
        if self.we_started_scan and self.adapter.get("Discovering"):
            self.call(self.adapter_path, ADAPTER_IF, "StopDiscovery")
        self.we_started_scan = False
        return False

    def open_audio(self):
        spawn(["pavucontrol"])
        self.close()

    def device_action(self, path, action):
        d = self.devices.get(path, {})
        name = d.get("Alias") or d.get("Address")
        mac = d.get("Address")
        self.busy.add(path)
        self.render()

        def finish(ok, err, ok_msg, fail_msg):
            self.busy.discard(path)
            bt_notify(ok_msg if ok else (f"{fail_msg}: {err}" if err else fail_msg))
            refresh_waybar(8)
            self.reload()

        if action == "connect":
            self.call(path, DEVICE_IF, "Connect",
                      done=lambda ok, e: finish(ok, e, f"Conectado: {name}", f"No se pudo conectar {name}"))
        elif action == "disconnect":
            self.call(path, DEVICE_IF, "Disconnect",
                      done=lambda ok, e: finish(ok, e, f"Desconectado: {name}", f"No se pudo desconectar {name}"))
        elif action == "forget":
            self.call(self.adapter_path, ADAPTER_IF, "RemoveDevice", GLib.Variant("(o)", (path,)),
                      done=lambda ok, e: finish(ok, e, f"Olvidado: {name}", f"No se pudo olvidar {name}"))
        elif action == "pair":
            # bluetoothctl registra un agente, necesario para emparejar con PIN o confirmación
            script = (f"bluetoothctl --timeout 25 pair {mac} && bluetoothctl trust {mac} && "
                      f"bluetoothctl --timeout 15 connect {mac}")
            run_async(["sh", "-c", script],
                      lambda ok, out: finish(ok, "" if ok or not out else out.splitlines()[-1],
                                             f"Emparejado y conectado: {name}",
                                             f"No se pudo emparejar {name}"))

    # ── Interfaz ───────────────────────────────────────────────
    def device_row(self, path, d):
        connected, paired = d.get("Connected"), d.get("Paired")
        row = Gtk.Box(spacing=10)
        ctx = row.get_style_context()
        ctx.add_class("row")
        if connected:
            ctx.add_class("connected")
        row.pack_start(label(ICONS.get(d.get("Icon", ""), "󰂯"), "rowicon"), False, False, 0)

        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        name = label(d.get("Alias") or d.get("Address"), "rowname")
        name.set_ellipsize(3)
        name.set_max_width_chars(20)
        texts.pack_start(name, False, False, 0)
        if path in self.busy:
            sub_txt = "Trabajando…"
        elif connected:
            sub_txt = "Conectado"
            if d.get("Battery") is not None:
                sub_txt += f"   󰥉 {d['Battery']} %"
        elif paired:
            sub_txt = "Emparejado"
        else:
            sub_txt = "Disponible" + (f"   señal {d['RSSI']} dBm" if "RSSI" in d else "")
        texts.pack_start(label(sub_txt, ["rowsub"] + (["ok"] if connected else [])), False, False, 0)
        row.pack_start(texts, True, True, 0)

        if path in self.busy:
            row.pack_end(Gtk.Spinner(active=True), False, False, 4)
        else:
            if paired:
                row.pack_end(button("󰆴", "danger", self.device_action, path, "forget",
                                    tooltip_text="Olvidar dispositivo", valign=Gtk.Align.CENTER),
                             False, False, 0)
            if connected:
                txt, act, cls = "Desconectar", "disconnect", None
            elif paired:
                txt, act, cls = "Conectar", "connect", "primary"
            else:
                txt, act, cls = "Emparejar", "pair", "primary"
            row.pack_end(button(txt, cls, self.device_action, path, act, valign=Gtk.Align.CENTER),
                         False, False, 0)
        self.listbox.pack_start(row, False, False, 2)

    def render(self):
        for child in self.listbox.get_children():
            child.destroy()
        powered = bool(self.adapter.get("Powered"))
        scanning = bool(self.adapter.get("Discovering"))

        self.switch.handler_block(self.switch_handler)
        self.switch.set_active(powered)
        self.switch.handler_unblock(self.switch_handler)
        self.switch.set_sensitive(self.adapter_path is not None)
        self.switch.set_label("󰂯  Activado" if powered else "󰂲  Apagado")

        n_conn = sum(1 for d in self.devices.values() if d.get("Connected"))
        if not self.adapter_path:
            self.subtitle.set_text("No se encontró el adaptador")
        elif not powered:
            self.subtitle.set_text("Apagado")
        else:
            self.subtitle.set_text(f"{n_conn} conectado{'s' if n_conn != 1 else ''}"
                                   if n_conn else "Encendido, sin conexiones")

        self.scan_btn.set_sensitive(powered)
        self.scan_label.set_text("Detener búsqueda" if scanning else "󰑓  Buscar dispositivos")
        self.spinner.set_visible(scanning)
        (self.spinner.start if scanning else self.spinner.stop)()
        ctx = self.scan_btn.get_style_context()
        (ctx.add_class if scanning else ctx.remove_class)("busy")

        if not powered:
            self.listbox.pack_start(label("󰂲\n\nEl Bluetooth está apagado.\nActívalo para ver tus dispositivos.",
                                          name="empty", xalign=0.5,
                                          justify=Gtk.Justification.CENTER), False, False, 0)
            self.listbox.show_all()
            return

        def key(item):
            d = item[1]
            return (-(d.get("RSSI") or -999), (d.get("Alias") or "").lower())

        conn = sorted([(p, d) for p, d in self.devices.items() if d.get("Connected")], key=key)
        paired = sorted([(p, d) for p, d in self.devices.items()
                         if d.get("Paired") and not d.get("Connected")], key=key)
        near = sorted([(p, d) for p, d in self.devices.items()
                       if not d.get("Paired") and not d.get("Connected") and d.get("Name")], key=key)[:6]
        for title, items in (("Conectados", conn), ("Mis dispositivos", paired),
                             ("Dispositivos cercanos", near)):
            if items:
                self.listbox.pack_start(section(title), False, False, 0)
                for p, d in items:
                    self.device_row(p, d)
        if not (conn or paired or near):
            txt = "Buscando dispositivos…" if scanning else "No hay dispositivos.\nPulsa «Buscar dispositivos»."
            self.listbox.pack_start(label(txt, name="empty", xalign=0.5,
                                          justify=Gtk.Justification.CENTER), False, False, 0)
        self.listbox.show_all()

    def on_close(self):
        if self.we_started_scan and self.adapter.get("Discovering"):
            try:
                self.bus.call_sync(BLUEZ, self.adapter_path, ADAPTER_IF, "StopDiscovery",
                                   None, None, Gio.DBusCallFlags.NONE, 2000, None)
            except GLib.Error:
                pass
        refresh_waybar(8)


BluetoothPanel().run()
