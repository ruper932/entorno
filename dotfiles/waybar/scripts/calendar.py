#!/usr/bin/env python3
"""Calendario flotante bajo el reloj de Waybar.

Clic en el reloj: abre / cierra. Clic fuera o Esc: cierra.
"""
import datetime as dt
import os
import signal
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell  # noqa: E402

sys.dont_write_bytecode = True
from popup_lib import BAR_WIDTH, bar_position  # noqa: E402

PIDFILE = f"/run/user/{os.getuid()}/waybar-calendar.pid"

# Toggle: si ya está abierto, cerrarlo
try:
    with open(PIDFILE) as f:
        old = int(f.read().strip())
    os.kill(old, signal.SIGTERM)
    os.remove(PIDFILE)
    sys.exit(0)
except (FileNotFoundError, ValueError, ProcessLookupError):
    pass

with open(PIDFILE, "w") as f:
    f.write(str(os.getpid()))

CSS = b"""
* { font-family: "Ubuntu Nerd Font Propo", "Ubuntu Nerd Font", sans-serif; }
#card {
    background-color: #22212c;
    border: 1px solid #4a4759;
    border-radius: 14px;
    padding: 18px;
}
#weekday { color: #bdb8cc; font-size: 13px; }
#bigdate { color: #ece8f4; font-size: 26px; font-weight: 700; }
#year    { color: #cbb8ff; font-size: 13px; font-weight: 600; }
#sep     { background-color: #4a4759; min-height: 1px; margin: 12px 0; }
calendar {
    background-color: transparent;
    color: #ece8f4;
    border: none;
    padding: 2px;
    font-size: 13.5px;
}
calendar.header { background: transparent; border: none; color: #ece8f4; }
calendar.button { color: #bdb8cc; background: transparent; border: none; box-shadow: none; }
calendar.button:hover { color: #cbb8ff; }
calendar:indeterminate { color: alpha(#bdb8cc, 0.35); }
calendar.highlight { color: #cbb8ff; font-weight: 700; background: transparent; }
calendar:selected {
    background-color: #cbb8ff;
    color: #1e1b2b;
    border-radius: 6px;
    font-weight: 700;
}
#today {
    background-color: #2e2c3a;
    color: #cbb8ff;
    border: none;
    border-radius: 8px;
    padding: 6px 14px;
    box-shadow: none;
}
#today:hover { background-color: #3a3848; }
"""


def cleanup(*_):
    try:
        os.remove(PIDFILE)
    except FileNotFoundError:
        pass
    Gtk.main_quit()
    return False


prov = Gtk.CssProvider()
prov.load_from_data(CSS)
Gtk.StyleContext.add_provider_for_screen(
    Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
)

win = Gtk.Window()
GtkLayerShell.init_for_window(win)
GtkLayerShell.set_namespace(win, "waybar-calendar")
GtkLayerShell.set_layer(win, GtkLayerShell.Layer.OVERLAY)
for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
             GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
    GtkLayerShell.set_anchor(win, edge, True)
GtkLayerShell.set_exclusive_zone(win, -1)
GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

win.set_app_paintable(True)
visual = win.get_screen().get_rgba_visual()
if visual:
    win.set_visual(visual)


def draw(_w, cr):
    cr.save()
    cr.set_source_rgba(0, 0, 0, 0)
    cr.set_operator(1)
    cr.paint()
    cr.restore()
    return False


win.connect("draw", draw)

today = dt.date.today()
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, name="card")
card.set_halign(Gtk.Align.CENTER)
card.set_valign(Gtk.Align.START)
card.set_margin_top(46)

weekday = Gtk.Label(label=DIAS[today.weekday()].capitalize(), name="weekday", xalign=0)
bigdate = Gtk.Label(label=f"{today.day} de {MESES[today.month - 1]}", name="bigdate", xalign=0)
year = Gtk.Label(label=str(today.year), name="year", xalign=0)
for w in (weekday, bigdate, year):
    card.pack_start(w, False, False, 0)
card.pack_start(Gtk.Box(name="sep"), False, False, 0)

cal = Gtk.Calendar()
cal.set_display_options(
    Gtk.CalendarDisplayOptions.SHOW_HEADING | Gtk.CalendarDisplayOptions.SHOW_DAY_NAMES
)
cal.set_size_request(290, -1)
cal.mark_day(today.day)


def on_month_changed(c):
    y, m, _ = c.get_date()
    c.clear_marks()
    if y == today.year and m + 1 == today.month:
        c.mark_day(today.day)


cal.connect("month-changed", on_month_changed)
card.pack_start(cal, False, False, 0)

btn = Gtk.Button(label="Hoy", name="today")
btn.set_halign(Gtk.Align.END)
btn.set_margin_top(8)


def go_today(_b):
    cal.select_month(today.month - 1, today.year)
    cal.select_day(today.day)


btn.connect("clicked", go_today)
card.pack_start(btn, False, False, 0)

# Los clics dentro de la tarjeta no deben cerrarla
card_events = Gtk.EventBox()
card_events.add(card)
if bar_position() == "left":
    # Barra lateral: el reloj está en el centro vertical, a la izquierda
    card.set_margin_top(0)
    card_events.set_halign(Gtk.Align.START)
    card_events.set_valign(Gtk.Align.CENTER)
    card_events.set_margin_start(BAR_WIDTH + 6)
else:
    card_events.set_halign(Gtk.Align.CENTER)
    card_events.set_valign(Gtk.Align.START)
card_events.connect("button-press-event", lambda *_: True)

overlay = Gtk.EventBox()
overlay.set_visible_window(False)
overlay.add(card_events)
overlay.connect("button-press-event", cleanup)
win.add(overlay)


def on_key(_w, ev):
    if ev.keyval == Gdk.KEY_Escape:
        return cleanup()
    return False


win.connect("key-press-event", on_key)
win.connect("destroy", cleanup)
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, cleanup)

win.show_all()
Gtk.main()
