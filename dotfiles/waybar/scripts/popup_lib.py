"""Base común para los paneles flotantes de Waybar (GTK3 + layer-shell).

- Un solo panel abierto a la vez (abrir uno cierra los demás).
- Volver a pulsar el mismo botón lo cierra.
- Clic fuera de la tarjeta o Esc: cerrar.
"""
import glob
import os
import signal
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell  # noqa: E402

RUNDIR = f"/run/user/{os.getuid()}"
POSITION_FILE = os.path.expanduser("~/.config/waybar/position.json")
BAR_WIDTH = 52  # igual que "width" en layout-left.json


def bar_position():
    """'top' o 'left', según a qué layout apunta position.json."""
    return "left" if os.path.realpath(POSITION_FILE).endswith("layout-left.json") else "top"

# ── Paleta pastel (igual que waybar/theme.css) ─────────────────
C = {
    "surface": "#16161e", "card": "#22212c", "high": "#2e2c3a", "highest": "#3a3848",
    "text": "#ece8f4", "sub": "#bdb8cc", "outline": "#4a4759", "on": "#1e1b2b",
    "lilac": "#cbb8ff", "pink": "#ffb8d9", "peach": "#ffc9a8", "butter": "#fbe5a6",
    "mint": "#b4ecc9", "sky": "#a9dcf5", "peri": "#b3c4ff", "coral": "#ffadad",
}

BASE_CSS = """
* {{ font-family: "Ubuntu Nerd Font Propo", "Ubuntu Nerd Font", sans-serif; font-size: 13.5px; }}
#card {{
    background-color: {card};
    border: 1px solid {outline};
    border-radius: 14px;
    padding: 16px;
}}
#title    {{ color: {text}; font-size: 17px; font-weight: 700; }}
#subtitle {{ color: {sub}; font-size: 12px; }}
#headicon {{ font-size: 22px; margin-right: 10px; }}
.section  {{ color: {pink}; font-size: 12px; font-weight: 700; margin: 14px 4px 6px 4px; }}
.row {{ border-radius: 8px; padding: 8px 10px; }}
.row:hover {{ background-color: {high}; }}
.rowicon {{ font-size: 19px; min-width: 30px; color: {sub}; }}
.rowname {{ color: {text}; font-weight: 600; }}
.rowsub  {{ color: {sub}; font-size: 11.5px; }}
.muted   {{ color: {sub}; }}
#empty   {{ color: {sub}; margin: 22px 0; }}
#sep     {{ background-color: alpha({outline}, 0.6); min-height: 1px; margin-top: 12px; }}

button {{
    background-image: none;
    background-color: {high};
    color: {text};
    border: none;
    border-radius: 8px;
    padding: 4px 12px;
    box-shadow: none;
    text-shadow: none;
    min-height: 0;
    outline: none;
}}
button:hover {{ background-color: {highest}; }}
button:focus {{ box-shadow: inset 0 0 0 2px #8f82b8; }}
button:disabled {{ opacity: 0.4; }}
button.primary {{ background-color: {peri}; color: {on}; font-weight: 700; }}
button.primary:hover {{ background-color: #c6d3ff; }}
button.danger {{ background-color: transparent; color: {coral}; padding: 4px 8px; }}
button.danger:hover {{ background-color: #453741; }}
button.footer {{ padding: 7px 14px; }}
button.busy {{ background-color: #4e3f4f; color: {pink}; }}
button.toggle {{ padding: 5px 14px; background-color: {highest}; color: {sub}; font-weight: 700; }}
button.toggle:checked {{ color: {on}; }}

entry {{
    background-image: none;
    background-color: {high};
    color: {text};
    border: none;
    border-radius: 8px;
    padding: 6px 14px;
    box-shadow: none;
    caret-color: {lilac};
}}
entry:focus {{ box-shadow: inset 0 0 0 1px {lilac}; }}

scale trough {{ background-color: {highest}; border: none; border-radius: 3px; min-height: 6px; }}
scale highlight {{ background-image: none; background-color: {butter}; border: none; border-radius: 3px; }}
scale slider {{
    background-image: none; background-color: {text}; border: none; box-shadow: none;
    min-width: 18px; min-height: 18px; border-radius: 999px; margin: -6px 0;
}}
spinner {{ color: {pink}; }}
scrollbar, scrollbar slider {{ background: transparent; border: none; min-width: 0; }}
tooltip {{ background-color: {card}; border: 1px solid {outline}; border-radius: 6px; }}
tooltip label {{ color: {text}; }}
"""


# ── Utilidades ─────────────────────────────────────────────────
def sh(cmd, timeout=10):
    """Ejecuta y devuelve stdout (cadena vacía si falla)."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              shell=isinstance(cmd, str)).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def run_async(cmd, done=None, timeout=60):
    """Ejecuta en un hilo; done(ok, salida) se llama en el hilo de GTK."""
    def worker():
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                               shell=isinstance(cmd, str))
            ok, out = p.returncode == 0, (p.stdout + p.stderr).strip()
        except Exception as e:  # noqa: BLE001
            ok, out = False, str(e)
        if done:
            GLib.idle_add(lambda: (done(ok, out), False)[1])
    threading.Thread(target=worker, daemon=True).start()


def in_thread(fn, done):
    """Ejecuta fn() en un hilo y entrega el resultado a done(resultado) en GTK."""
    def worker():
        try:
            res = fn()
        except Exception:  # noqa: BLE001
            res = None
        GLib.idle_add(lambda: (done(res), False)[1])
    threading.Thread(target=worker, daemon=True).start()


def spawn(cmd):
    """Lanza un programa desacoplado del panel."""
    subprocess.Popen(cmd if isinstance(cmd, list) else ["sh", "-c", cmd],
                     start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def notify(app, msg, body=""):
    subprocess.Popen(["notify-send", "-a", app, msg] + ([body] if body else []))


def refresh_waybar(sig):
    subprocess.run(["pkill", f"-RTMIN+{sig}", "waybar"], check=False)


def label(text, cls=None, name=None, xalign=0, **kw):
    lbl = Gtk.Label(label=text, xalign=xalign, **kw)
    if name:
        lbl.set_name(name)
    for c in ([cls] if isinstance(cls, str) else cls or []):
        lbl.get_style_context().add_class(c)
    return lbl


def button(text, cls=None, cb=None, *args, **kw):
    b = Gtk.Button(label=text, **kw)
    for c in ([cls] if isinstance(cls, str) else cls or []):
        b.get_style_context().add_class(c)
    if cb:
        b.connect("clicked", lambda _b: cb(*args))
    return b


def section(text):
    return label(text, "section")


def separator():
    return Gtk.Box(name="sep")


# ── Ventana flotante ───────────────────────────────────────────
class Popup:
    """Crea la tarjeta flotante. Las subclases rellenan self.card."""

    def __init__(self, name, extra_css="", halign="end", margin_end=0,
                 dim=False, keyboard="on_demand", width=380):
        self.name = name
        self.pidfile = f"{RUNDIR}/waybar-{name}.pid"
        self._toggle_or_take_over()

        css = BASE_CSS.format(**C) + extra_css
        prov = Gtk.CssProvider()
        prov.load_from_data(css.encode())
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        win = Gtk.Window()
        GtkLayerShell.init_for_window(win)
        GtkLayerShell.set_namespace(win, f"waybar-{name}")
        GtkLayerShell.set_layer(win, GtkLayerShell.Layer.OVERLAY)
        for e in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                  GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
            GtkLayerShell.set_anchor(win, e, True)
        GtkLayerShell.set_exclusive_zone(win, -1)
        GtkLayerShell.set_keyboard_mode(
            win, GtkLayerShell.KeyboardMode.EXCLUSIVE if keyboard == "exclusive"
            else GtkLayerShell.KeyboardMode.ON_DEMAND)
        win.set_app_paintable(True)
        visual = win.get_screen().get_rgba_visual()
        if visual:
            win.set_visual(visual)
        self._dim = 0.35 if dim else 0.0
        win.connect("draw", self._draw)
        win.connect("key-press-event", self._on_key)
        win.connect("destroy", self.close)
        self.win = win

        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, name="card")
        self.card.set_size_request(width, -1)

        card_ev = Gtk.EventBox()
        card_ev.set_visible_window(False)   # todo en una sola superficie: sin huecos al redibujar
        card_ev.add(self.card)
        card_ev.connect("button-press-event", lambda *_: True)
        if halign == "center":
            card_ev.set_halign(Gtk.Align.CENTER)
            card_ev.set_valign(Gtk.Align.CENTER)
        elif bar_position() == "left":
            # Barra lateral: los módulos de la derecha quedan abajo, junto a la barra
            card_ev.set_halign(Gtk.Align.START)
            card_ev.set_valign(Gtk.Align.END if halign == "end" else Gtk.Align.START)
            card_ev.set_margin_start(BAR_WIDTH + 6)
            card_ev.set_margin_top(8)
            card_ev.set_margin_bottom(8)
        else:
            card_ev.set_halign(Gtk.Align.END if halign == "end" else Gtk.Align.START)
            card_ev.set_valign(Gtk.Align.START)
            card_ev.set_margin_top(46)
            card_ev.set_margin_end(margin_end)

        outer = Gtk.EventBox()
        outer.set_visible_window(False)
        outer.add(card_ev)
        outer.connect("button-press-event", lambda *_: self.close())
        win.add(outer)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self.close)

    # Abrir el mismo panel otra vez lo cierra; abrir otro cierra el anterior
    def _toggle_or_take_over(self):
        try:
            with open(self.pidfile) as f:
                os.kill(int(f.read().strip()), signal.SIGTERM)
            os.remove(self.pidfile)
            sys.exit(0)
        except (FileNotFoundError, ValueError, ProcessLookupError):
            pass
        for other in glob.glob(f"{RUNDIR}/waybar-*.pid"):
            try:
                with open(other) as f:
                    os.kill(int(f.read().strip()), signal.SIGTERM)
            except (ValueError, ProcessLookupError, FileNotFoundError):
                pass
            try:
                os.remove(other)
            except FileNotFoundError:
                pass
        subprocess.run(["pkill", "-x", "wofi"], check=False)
        with open(self.pidfile, "w") as f:
            f.write(str(os.getpid()))

    def _draw(self, w, cr):
        # Solo la ventana principal: no borrar subventanas (listas con scroll)
        if not Gtk.cairo_should_draw_window(cr, w.get_window()):
            return False
        cr.save()
        cr.set_source_rgba(0.05, 0.05, 0.08, self._dim)
        cr.set_operator(1)   # SOURCE: reemplaza lo que haya debajo
        cr.paint()
        cr.restore()         # vuelve a OVER para que los hijos mezclen bien la transparencia
        return False

    def _on_key(self, _w, ev):
        if ev.keyval == Gdk.KEY_Escape:
            return self.close()
        return False

    def header(self, icon, color, title):
        """Cabecera: icono + título + subtítulo; devuelve la caja para añadir controles."""
        head = Gtk.Box()
        ic = label(icon, name="headicon")
        ic.override_color(Gtk.StateFlags.NORMAL, _rgba(color))
        head.pack_start(ic, False, False, 0)
        titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        titles.pack_start(label(title, name="title"), False, False, 0)
        self.subtitle = label("", name="subtitle")
        titles.pack_start(self.subtitle, False, False, 0)
        head.pack_start(titles, True, True, 0)
        self.card.pack_start(head, False, False, 0)
        return head

    def on_close(self):
        """Gancho para subclases."""

    def close(self, *_):
        self.on_close()
        try:
            with open(self.pidfile) as f:
                if int(f.read().strip()) == os.getpid():
                    os.remove(self.pidfile)
        except (FileNotFoundError, ValueError):
            pass
        Gtk.main_quit()
        return True

    keep_focus = False   # True si el panel enfoca un botón a propósito (navegar con teclado)

    def run(self):
        self.win.show_all()
        if not self.keep_focus:
            # Sin anillo de foco en el primer botón al abrir
            GLib.idle_add(lambda: self.win.set_focus(None))
        Gtk.main()


def _rgba(hexcolor):
    c = Gdk.RGBA()
    c.parse(hexcolor)
    return c
