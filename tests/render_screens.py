#!/usr/bin/env python3
"""Render every bottom-screen mode of the real drawing code (ThorApp._paint) to PNG, without a window or devices.

Usage (on the Thor, which has gi and pycairo): python3 tests/render_screens.py OUT_DIR
Writes screen-trackpad.png, screen-split.png, screen-keyboard.png, screen-keyboard-shift.png, screen-settings.png,
screen-keyboard-preview*.png (a held key's preview bubble) and screen-hidden.png (the UI hidden but for the Open button),
among others. Not a unit test (the name keeps it out of the test runs).
"""
import os
import sys

import cairo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bin"))
import thor_app  # noqa: E402
from engine import TouchGestureProcessor  # noqa: E402
from keyboard_layout import KeyboardLayout  # noqa: E402
from modifiers import ModifierState  # noqa: E402
from burn_in import BurnInProtector  # noqa: E402
import ps_pad  # noqa: E402

STATS = {
    "bat_cap": 80, "bat_status": "Charging", "bat_watts": 12.4, "cpu_load": 23, "cpu_temp": 61, "cpu_ghz": 2.3,
    "gpu_mhz": 680, "gpu_temp": 55, "ram_used_gb": 5.1, "ram_total_gb": 15.1, "ram_pct": 34, "vol_pct": 45,
    "vol_muted": False, "top_bright_pct": 70, "bot_bright_pct": 60,
}


# gleipnir --status --json on the Thor, 2026-10-09, plus the service flag gleipnir_view adds
GLEIPNIR = {"clamp_value": 0, "node_max": 9000000, "verified": True, "capacity": 78, "status": "Discharging", "usb_online": 0,
            "current_ua": -642716, "temp_dc": 300, "limit": 9000000, "sleep_floor": 0, "service_active": True}


# battery / charger sysfs on the Thor, 2026-10-09 (on battery), and a charging variant on the 8.4 V PD charger
BATT = {"charge_now": "4856746", "charge_full": "6241000", "charge_full_design": "5938000", "cycle_count": "3",
        "voltage_now": "3994391", "current_now": "-1706951", "temp": "300", "health": "Good", "time_to_empty_avg": "12082",
        "capacity": "77", "usb_online": "0", "usb_type": "[Unknown] SDP DCP CDP ACA C PD PD_DRP PD_PPS BrickID"}
BATT_CHARGING = {**BATT, "current_now": "2400000", "charge_now": "4600000", "capacity": "74", "voltage_now": "4105000",
                 "usb_online": "1", "usb_type": "C [PD] PD_PPS", "usb_voltage_now": "8376000", "usb_input_current_limit": "3000000"}


class Stats:
    def __init__(self, **over):
        self.over = over

    def get_stats(self):
        return {**STATS, **self.over}


class Bridge:
    def __getattr__(self, name):  # any output call is a no-op here
        return lambda *a, **k: None


def make_app(mode, shift=False, press=None, gleipnir=None, hidden=False, ps_focused=None, ps_held=(), ps_clicking=False):
    ps_focused = mode == "ps" if ps_focused is None else ps_focused
    app = thor_app.ThorApp.__new__(thor_app.ThorApp)
    app.mode, app.ui_hidden = mode, hidden
    app.burn_in = BurnInProtector()
    app.stats, app.bridge = Stats(), Bridge()
    app.gesture = TouchGestureProcessor(app.bridge)
    app.held_ui_button, app.pen_mode, app._slider_drag = None, "off", None
    app.kb_layout = KeyboardLayout(0, thor_app.HEADER_HEIGHT, thor_app.SCREEN_WIDTH, thor_app.SCREEN_HEIGHT - thor_app.HEADER_HEIGHT)
    app.active_key_press, app.mods = None, ModifierState()
    app.held_key, app.last_key_label = None, ""
    app.gleipnir_cfg = {"gleipnir_ribbon": gleipnir is not None}
    app.gleipnir_status = gleipnir
    app.gleipnir_batt = dict(BATT_CHARGING if gleipnir and gleipnir.get("current_ua", 0) > 0 else BATT)
    app.gleipnir_events = [("11:24", "CLAMP at 80%"), ("15:18", "RELEASE (charger unplugged)")]
    app.ps = ps_pad.PsPad(app.bridge, ps_pad.PsLayout(thor_app.HEADER_HEIGHT, thor_app.SCREEN_WIDTH, thor_app.SCREEN_HEIGHT))
    app.ps.active = ps_focused
    app.ps.button_tids = {i: name for i, name in enumerate(ps_held)}
    app.ps.clicking = ps_clicking
    app.update_mode_bounds()
    if shift:
        app.mods.press("shift", 1, 0.0, 0.35)
        app.mods.release(1)
        app._sync_modifier_flags = thor_app.ThorApp._sync_modifier_flags.__get__(app)
        app._sync_modifier_flags()
    if press:  # a finger holding this key: highlighted, with its preview bubble
        key = next(k for row in app.kb_layout.rows for k in row if k.label == press)
        app.active_key_press, app.held_key = key.code, key
        app.last_key_label = key.shift_label if app.mods.active("shift") else key.label
    return app


def render(app, path):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, thor_app.SCREEN_WIDTH, thor_app.SCREEN_HEIGHT)
    app._paint(cairo.Context(surf))
    surf.write_to_png(path)


def with_locks():
    """Caps and Ctrl locked, Alt waiting for the next key."""
    app = make_app("keyboard")
    for mod, taps in (("shift", 2), ("ctrl", 2), ("alt", 1)):
        for _ in range(taps):
            app.mods.press(mod, 1, 0.0, 0.35)
            app.mods.release(1)
    app._sync_modifier_flags()
    return app


def with_pen():
    app = make_app("trackpad")
    app.pen_mode, app.gesture.stylus_mode = "pen", True
    return app


def with_slider_held():
    app = make_app("settings")
    app.stats, app._slider_drag = Stats(vol_muted=True, bat_status="Discharging", bat_watts=-6.1), (1, "top")
    return app


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    shots = {
        "trackpad": make_app("trackpad"), "split": make_app("split"), "keyboard": make_app("keyboard"),
        "keyboard-shift": make_app("keyboard", shift=True), "settings": make_app("settings"),
        "keyboard-preview": make_app("keyboard", press="g"), "keyboard-preview-edge": make_app("keyboard", press="`"),
        "keyboard-preview-shift": make_app("keyboard", shift=True, press="q"), "split-preview": make_app("split", press="p"),
        "keyboard-locked": with_locks(), "trackpad-pen": with_pen(), "settings-muted": with_slider_held(),
        "hidden": make_app("trackpad", hidden=True),
        "settings-gleipnir-charging": make_app("settings", gleipnir={**GLEIPNIR, "current_ua": 2400000, "usb_online": 1, "capacity": 74}),
        "ps": make_app("ps"), "ps-held": make_app("ps", ps_held=("ps", "options"), ps_clicking=True), "ps-waiting": make_app("ps", ps_focused=False),
        "trackpad-chiaki": make_app("trackpad", ps_focused=True),
        "trackpad-gleipnir-held": make_app("trackpad", gleipnir={**GLEIPNIR, "limit": 0, "capacity": 80, "usb_online": 1, "current_ua": 0}),
    }
    for name, app in shots.items():
        render(app, os.path.join(out, f"screen-{name}.png"))
    print(f"wrote {len(shots)} PNGs to {out}")
