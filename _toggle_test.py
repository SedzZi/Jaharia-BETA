"""Macro Toggle (F4) davranis testi.

Gercek GUI/tusa dokunmaz; HotkeyManager, AppState ve HUD state'i dogrular.
Calistir:  python _toggle_test.py
"""
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from types import SimpleNamespace

import engine.macros as engine_macros
import hotkeys
import hud_bridge
import macro_hud
from state import AppState, MACRO_TOGGLE_NAME

FAILED = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


class StubKeyboard:
    def hook(self, cb):
        self.handler = cb

    def is_pressed(self, key):
        return False


def key(h, name, etype="down"):
    h._on_event(SimpleNamespace(event_type=etype, name=name))


def tap(h, name):
    key(h, name, "down")
    key(h, name, "up")


state = AppState()
state.roblox_check = False
state.lethal.update(enabled=True, hotkey="r", style="Dash Style 1")

runs = []
engine_macros.run_macro = lambda fn: runs.append(fn.__name__)

h = hotkeys.HotkeyManager(state)
hotkeys.keyboard = StubKeyboard()
h.start()

check("Baslangicta makrolar acik", state.macros_on is True)
check("Varsayilan toggle hotkey F4", state.macro_toggle_hotkey == "f4")

runs.clear()
tap(h, "f4")
check("F4 makrolari kapatti", state.macros_on is False)
check("Toggle zamani kaydedildi", state.macro_toggle_ts > 0)
tap(h, "r")
check("Kapaliyken makro tetiklenmiyor", runs == [], str(runs))

tap(h, "f4")
check("F4 makrolari geri acti", state.macros_on is True)
tap(h, "r")
check("Acikken makro tekrar tetikleniyor", runs == ["lethaldashstyle1"], str(runs))

# Hotkey degistirme (capture) toggle'a ozel state alanina yazmali.
got = []
h.begin_capture(MACRO_TOGGLE_NAME, lambda owner, combo: got.append((owner, combo)))
tap(h, "k")
check("Toggle hotkey K olarak yakalandi", state.macro_toggle_hotkey == "k", state.macro_toggle_hotkey)
check("Capture callback dogru", got == [(MACRO_TOGGLE_NAME, "k")], str(got))
runs.clear()
tap(h, "f4")
check("Eski F4 artik toggle etmiyor", state.macros_on is True)
tap(h, "k")
check("Yeni K toggle ediyor", state.macros_on is False)

# HUD state alanlari.
tmp = tempfile.mkdtemp(prefix="toggle_hud_")
old_path = hud_bridge.STATE_PATH
hud_bridge.STATE_PATH = os.path.join(tmp, "hud_state.json")
try:
    hud_bridge.write_state(state)
    with open(hud_bridge.STATE_PATH, encoding="utf-8") as f:
        data = json.load(f)
    check("HUD macros_on yazildi", data.get("macros_on") is False, str(data.get("macros_on")))
    check("HUD toggle hotkey yazildi", data.get("macro_toggle_hotkey") == "k")
    check("HUD toggle zamani yazildi", float(data.get("macro_toggle_ts") or 0) > 0)

    # Overlay 10 sn sonra toggle satirini gizlemeli.
    macro_hud.state = dict(macro_hud.DEFAULT_STATE)
    macro_hud.state["macro_toggle_ts"] = time.time()
    check("Toggle satiri ilk 10 sn gorunur",
          macro_hud.HudOverlay._toggle_visible(SimpleNamespace()) is True)
    macro_hud.state["macro_toggle_ts"] = time.time() - 11
    check("Toggle satiri 10 sn sonra gizlenir",
          macro_hud.HudOverlay._toggle_visible(SimpleNamespace()) is False)
finally:
    hud_bridge.STATE_PATH = old_path

# Eski config'ler yeni alanlar olmadan da yuklenmeli.
legacy = {"macros": [], "overlay_enabled": False, "roblox_sensitivity": "0.4"}
s2 = AppState().from_dict(legacy)
check("Eski config: makrolar varsayilan acik", s2.macros_on is True)
check("Eski config: toggle varsayilan F4", s2.macro_toggle_hotkey == "f4")

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
