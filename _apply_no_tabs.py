"""Hicbir sekme kurulmadan Config Apply calisiyor mu?

Gercek GUI'yi acmaz; AppState + main.apply_config uzerinden dogrular.
Calistir:  python _apply_no_tabs.py
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

import engine.macros as engine_macros
import hud_bridge
import main as app_main
from state import AppState

FAILED = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


tmp = tempfile.mkdtemp(prefix="apply_notabs_")
old_state_path = hud_bridge.STATE_PATH
old_start, old_stop = hud_bridge.start_process, hud_bridge.stop_process
hud_bridge.STATE_PATH = os.path.join(tmp, "hud_state.json")
hud_bridge.start_process = lambda: None
hud_bridge.stop_process = lambda: None

cfg = {
    "macros": [
        {
            "name": "Backdash + 1", "enabled": True, "hotkey": "c",
            "auto_activate": False,
            "_wait_times": {"wait12": 111},  # kismi
        },
        {
            "name": "Lethal", "enabled": True, "hotkey": "ctrl+r",
            "style": "Dash Style 3",
            "_wait_times": {"Dash Style 3": {"wait11": 77}},  # kismi
        },
        {
            "name": "Twist", "enabled": True, "hotkey": "e",
            "style": "Dash Style 2",
            "_wait_times": {"Dash Style 2": {"wait7": 55}},  # kismi
        },
    ],
    "overlay_enabled": True,
    "overlay_locked": False,
    "roblox_check": True,
    "roblox_sensitivity": "0.8",
    "hud_pos": {"x": 5, "y": 6},
}

try:
    state = AppState()
    check("Baslangicta sekme yok (listener yok)", state._listeners == [])

    app_main.apply_config(state, cfg)

    check("Sekme hala yok (Apply UI kurmadi)", state._listeners == [])
    check("overlay_enabled uygulandi", state.overlay_enabled is True)
    check("overlay_locked uygulandi", state.overlay_locked is False)
    check("roblox_check uygulandi", state.roblox_check is True)
    check("roblox_sensitivity uygulandi", state.roblox_sensitivity == "0.8")
    check("hud_pos uygulandi", state.hud_pos == {"x": 5, "y": 6})
    check("Eski config: makrolar varsayilan acik", state.macros_on is True)
    check("Eski config: toggle hotkey varsayilan f4",
          state.macro_toggle_hotkey == "f4")

    bd1 = state.backdash["Backdash + 1"]
    check("Backdash + 1 enabled/hotkey", bd1["enabled"] is True and bd1["hotkey"] == "c")
    check("Backdash + 1 auto_activate", bd1["auto_activate"] is False)
    check("Backdash + 1 wait12 config'ten", bd1["wait_times"]["wait12"] == 111)
    check("Backdash + 1 eksik wait13 varsayilan 10", bd1["wait_times"]["wait13"] == 10)
    check("Backdash + 1 eksik wait20/21 varsayilan 10",
          bd1["wait_times"]["wait20"] == 10 and bd1["wait_times"]["wait21"] == 10)
    check("Eski config: Backdash + 1 stili Style 1", bd1["style"] == "Style 1")

    check("Eski config: Super Jump varsayilanlari",
          state.super_jump == {"enabled": False, "hotkey": "c", "style": "Left Dash"},
          str(state.super_jump))

    bd3 = state.backdash["Backdash + 3"]
    check("Config'te olmayan Backdash + 3 varsayilan",
          bd3["enabled"] is False and bd3["hotkey"] == "c" and bd3["auto_activate"] is True)

    lethal = state.lethal
    check("Lethal enabled/hotkey/style",
          lethal["enabled"] is True and lethal["hotkey"] == "ctrl+r"
          and lethal["style"] == "Dash Style 3")
    check("Lethal wait11 config'ten", lethal["wait_times"]["Dash Style 3"]["wait11"] == 77)
    check("Lethal eksik wait4/5 varsayilan 200",
          lethal["wait_times"]["Dash Style 3"]["wait4"] == 200
          and lethal["wait_times"]["Dash Style 3"]["wait5"] == 200)

    twist = state.twist
    check("Twist style Dash Style 2", twist["style"] == "Dash Style 2")
    check("Twist wait7 config'ten", twist["wait_times"]["Dash Style 2"]["wait7"] == 55)
    check("Twist eksik wait8/9 varsayilan 60/68",
          twist["wait_times"]["Dash Style 2"]["wait8"] == 60
          and twist["wait_times"]["Dash Style 2"]["wait9"] == 68)

    check("Sens hesaplayici guncellendi",
          abs(engine_macros.S4 - 360 / 0.8) < 1e-9, str(engine_macros.S4))

    out = state.to_dict()
    by_name = {m["name"]: m for m in out["macros"]}
    check("to_dict() config degerlerini koruyor",
          by_name["Backdash + 1"]["_wait_times"]["wait12"] == 111
          and by_name["Lethal"]["_wait_times"]["Dash Style 3"]["wait11"] == 77
          and by_name["Twist"]["_wait_times"]["Dash Style 2"]["wait7"] == 55)
    check("to_dict() Backdash stilini koruyor",
          by_name["Backdash + 1"]["style"] == "Style 1")
    check("to_dict() Super Jump varsayilanini ekliyor",
          by_name.get("Super Jump", {}).get("style") == "Left Dash",
          str(by_name.get("Super Jump")))
finally:
    hud_bridge.STATE_PATH = old_state_path
    hud_bridge.start_process = old_start
    hud_bridge.stop_process = old_stop

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
