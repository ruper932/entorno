#!/usr/bin/env python3
"""Panel flotante de energía: modo de uso, batería y brillo."""
import os

import sys
sys.dont_write_bytecode = True
from popup_lib import (C, GLib, Gtk, Popup, in_thread, label, run_async, section,
                       separator, sh)

HERE = os.path.dirname(os.path.abspath(__file__))
BAT = "/sys/class/power_supply/BAT0"

MODES = [
    # id para power-mode.sh, perfil ppd, icono, nombre, qué hace, color
    ("saver", "power-saver", "󰌪", "Ahorro de energía",
     "Más batería. CPU contenida, Wi-Fi en ahorro y sin animaciones.", "mint"),
    ("balanced", "balanced", "󰾅", "Equilibrado",
     "Para el día a día. Rendimiento normal con consumo moderado.", "sky"),
    ("performance", "performance", "󱐋", "Máximo rendimiento",
     "Para tareas pesadas. Gasta más batería y calienta más.", "peach"),
]

CSS = f"""
button.mode {{
    background-color: {C['high']};
    border-radius: 10px;
    padding: 12px 14px;
    margin-top: 8px;
}}
button.mode:hover {{ background-color: {C['highest']}; }}
.modeicon {{ font-size: 22px; min-width: 34px; }}
.modename {{ color: {C['text']}; font-weight: 700; font-size: 14px; }}
.modedesc {{ color: {C['sub']}; font-size: 11.5px; }}
.check    {{ font-size: 18px; }}
""" + "".join(f"""
button.mode.on-{k} {{ background-color: {C[k]}; }}
button.mode.on-{k} .modename, button.mode.on-{k} .modedesc,
button.mode.on-{k} .modeicon, button.mode.on-{k} .check {{ color: {C['on']}; }}
.ic-{k} {{ color: {C[k]}; }}
""" for k in ("mint", "sky", "peach")) + f"""
#batpct  {{ color: {C['text']}; font-size: 30px; font-weight: 700; }}
#batstate {{ color: {C['sub']}; font-size: 12px; }}
levelbar trough {{ background-image: none; background-color: {C['highest']}; border: none; border-radius: 3px; min-height: 8px; }}
levelbar block.filled {{ background-image: none; border-color: transparent; background-color: {C['mint']}; border: none; border-radius: 3px; }}
levelbar block.empty {{ background-color: transparent; border: none; }}
levelbar.low block.filled {{ background-image: none; background-color: {C['butter']}; }}
levelbar.crit block.filled {{ background-image: none; background-color: {C['coral']}; }}
.factkey {{ color: {C['sub']}; font-size: 11.5px; }}
.factval {{ color: {C['text']}; font-weight: 600; }}
#brighticon {{ color: {C['butter']}; font-size: 18px; min-width: 30px; }}
#brightval {{ color: {C['sub']}; min-width: 42px; }}
"""


def read(path, default=""):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def fmt_time(hours):
    if hours <= 0 or hours > 48:
        return ""
    h, m = int(hours), int((hours % 1) * 60)
    return f"{h} h {m:02d} min" if h else f"{m} min"


def read_state():
    st = {"profile": sh(["powerprofilesctl", "get"])}
    st["pct"] = int(read(f"{BAT}/capacity", "0") or 0)
    st["status"] = read(f"{BAT}/status", "Unknown")
    power = int(read(f"{BAT}/power_now", "0") or 0) / 1e6
    now = int(read(f"{BAT}/energy_now", "0") or 0) / 1e6
    full = int(read(f"{BAT}/energy_full", "0") or 0) / 1e6
    st["watts"] = power
    st["eta"] = ""
    if power > 0.5:
        if st["status"] == "Discharging":
            st["eta"] = fmt_time(now / power)
        elif st["status"] == "Charging":
            st["eta"] = fmt_time((full - now) / power)
    st["wifi_ps"] = "on" in sh("iw dev wlan0 get power_save")
    m = sh(["brightnessctl", "-m"]).split(",")
    st["bright"] = int(m[3].rstrip("%")) if len(m) > 3 else 50
    temp = read("/sys/devices/pci0000:00/0000:00:18.3/hwmon/" +
                (os.listdir("/sys/devices/pci0000:00/0000:00:18.3/hwmon") or [""])[0] + "/temp1_input", "0")
    st["temp"] = int(temp or 0) // 1000
    return st


class EnergyPanel(Popup):
    def __init__(self):
        super().__init__("energy", CSS, halign="end", margin_end=520, width=370)
        self.state = None
        self.pending_mode = None
        self.header("󰂄", C["mint"], "Energía")

        # Batería
        bat = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_top=14)
        top = Gtk.Box(spacing=12)
        self.batpct = label("", name="batpct")
        top.pack_start(self.batpct, False, False, 0)
        self.batstate = label("", name="batstate", valign=Gtk.Align.CENTER)
        top.pack_start(self.batstate, True, True, 0)
        bat.pack_start(top, False, False, 0)
        self.level = Gtk.LevelBar(min_value=0, max_value=100, margin_top=6)
        self.level.remove_offset_value(Gtk.LEVEL_BAR_OFFSET_LOW)
        self.level.remove_offset_value(Gtk.LEVEL_BAR_OFFSET_HIGH)
        self.level.remove_offset_value(Gtk.LEVEL_BAR_OFFSET_FULL)
        bat.pack_start(self.level, False, False, 0)
        self.facts = Gtk.Grid(column_spacing=18, margin_top=10, column_homogeneous=True)
        bat.pack_start(self.facts, False, False, 0)
        self.card.pack_start(bat, False, False, 0)

        # Modos
        self.card.pack_start(section("Modo de uso"), False, False, 0)
        self.mode_btns = {}
        for mid, prof, icon, name, desc, color in MODES:
            b = Gtk.Button()
            b.get_style_context().add_class("mode")
            row = Gtk.Box(spacing=10)
            ic = label(icon, ["modeicon", f"ic-{color}"])
            row.pack_start(ic, False, False, 0)
            t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            t.pack_start(label(name, "modename"), False, False, 0)
            d = label(desc, "modedesc")
            d.set_line_wrap(True)
            d.set_max_width_chars(34)
            t.pack_start(d, False, False, 0)
            row.pack_start(t, True, True, 0)
            chk = Gtk.Stack()
            chk.add_named(label("󰄬", "check"), "on")
            chk.add_named(Gtk.Spinner(active=True), "busy")
            chk.add_named(Gtk.Box(), "off")
            row.pack_end(chk, False, False, 0)
            b.add(row)
            b.connect("clicked", lambda _b, m=mid: self.set_mode(m))
            self.mode_btns[prof] = (b, color, chk, mid)
            self.card.pack_start(b, False, False, 0)

        # Brillo
        self.card.pack_start(separator(), False, False, 0)
        br = Gtk.Box(spacing=8, margin_top=12)
        br.pack_start(label("󰃠", name="brighticon"), False, False, 0)
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 5, 100, 1)
        self.scale.set_draw_value(False)
        self.scale_handler = self.scale.connect("value-changed", self.on_bright)
        br.pack_start(self.scale, True, True, 0)
        self.brightval = label("", name="brightval", xalign=1)
        br.pack_start(self.brightval, False, False, 0)
        self.card.pack_start(br, False, False, 0)

        self.refresh()
        GLib.timeout_add_seconds(5, self.refresh)

    def refresh(self):
        in_thread(read_state, self.apply)
        return True

    def apply(self, st):
        if not st:
            return
        self.state = st
        pct, status = st["pct"], st["status"]
        self.batpct.set_text(f"{pct} %")
        if status == "Charging":
            txt = f"Cargando, lleno en {st['eta']}" if st["eta"] else "Cargando"
        elif status == "Full" or (status == "Not charging" and pct >= 95):
            txt = "Carga completa"
        elif status == "Discharging":
            txt = f"Quedan unas {st['eta']}" if st["eta"] else "Usando batería"
        else:
            txt = "Conectado a la corriente"
        self.batstate.set_text(txt)
        self.level.set_value(pct)
        ctx = self.level.get_style_context()
        for c in ("low", "crit"):
            ctx.remove_class(c)
        if pct <= 15:
            ctx.add_class("crit")
        elif pct <= 30:
            ctx.add_class("low")

        for c in self.facts.get_children():
            c.destroy()
        facts = [("Consumo", f"{st['watts']:.1f} W" if st["watts"] > 0 else "—"),
                 ("CPU", f"{st['temp']} °C"),
                 ("Ahorro Wi-Fi", "Activado" if st["wifi_ps"] else "Desactivado")]
        for i, (k, v) in enumerate(facts):
            cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            cell.pack_start(label(k, "factkey"), False, False, 0)
            cell.pack_start(label(v, "factval"), False, False, 0)
            self.facts.attach(cell, i, 0, 1, 1)
        self.facts.show_all()

        self.subtitle.set_text(next((n for _, p, _, n, _, _ in MODES if p == st["profile"]), "Modo desconocido"))
        for prof, (b, color, chk, mid) in self.mode_btns.items():
            ctx = b.get_style_context()
            on = prof == st["profile"]
            (ctx.add_class if on else ctx.remove_class)(f"on-{color}")
            chk.set_visible_child_name("busy" if self.pending_mode == mid else "on" if on else "off")

        self.scale.handler_block(self.scale_handler)
        self.scale.set_value(st["bright"])
        self.scale.handler_unblock(self.scale_handler)
        self.brightval.set_text(f"{st['bright']} %")

    def set_mode(self, mid):
        if self.pending_mode:
            return
        self.pending_mode = mid
        if self.state:
            self.apply(self.state)

        def done(_ok, _out):
            self.pending_mode = None
            self.refresh()
        run_async([os.path.join(HERE, "power-mode.sh"), mid], done)

    def on_bright(self, scale):
        v = int(scale.get_value())
        self.brightval.set_text(f"{v} %")
        run_async(["brightnessctl", "-q", "set", f"{v}%"])


EnergyPanel().run()
