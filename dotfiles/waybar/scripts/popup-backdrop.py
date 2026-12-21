#!/usr/bin/env python3
"""Capa transparente a pantalla completa detrás de un menú flotante.

Uso: popup-backdrop.py <pid-del-script> [--dim]

- Un clic en cualquier punto fuera del menú cierra wofi y termina el script.
- Se cierra sola si el script termina (nunca se queda bloqueando la pantalla).
"""
import os
import signal
import subprocess
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import GLib, Gtk, Gdk, GtkLayerShell  # noqa: E402

owner = int(sys.argv[1]) if len(sys.argv) > 1 else 0
dim = "--dim" in sys.argv


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def close_all(*_):
    if owner and alive(owner):
        os.kill(owner, signal.SIGTERM)
    subprocess.run(["pkill", "-x", "wofi"], check=False)
    Gtk.main_quit()
    return True


win = Gtk.Window()
GtkLayerShell.init_for_window(win)
GtkLayerShell.set_namespace(win, "waybar-backdrop")
GtkLayerShell.set_layer(win, GtkLayerShell.Layer.TOP)
for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
             GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
    GtkLayerShell.set_anchor(win, edge, True)
GtkLayerShell.set_exclusive_zone(win, -1)
GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.NONE)

win.set_app_paintable(True)
screen = win.get_screen()
visual = screen.get_rgba_visual()
if visual:
    win.set_visual(visual)


def draw(_w, cr):
    cr.set_source_rgba(0, 0, 0, 0.30 if dim else 0.0)
    cr.set_operator(1)  # CAIRO_OPERATOR_SOURCE
    cr.paint()
    return False


win.connect("draw", draw)
win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
win.connect("button-press-event", close_all)


def watchdog():
    if owner and not alive(owner):
        Gtk.main_quit()
        return False
    return True


GLib.timeout_add(200, watchdog)
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda *_: (Gtk.main_quit(), False)[1])

win.show_all()
Gtk.main()
