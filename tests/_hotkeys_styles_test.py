"""Backdash stil secimi ve Super Jump hotkey dagitimi testi."""
import sys

import _bootstrap  # noqa: F401
import engine.macros as M
import hotkeys
from state import AppState


class StubKeyboard:
    def is_pressed(self, key):
        return False


FAILED = []
runs = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


hotkeys.keyboard = StubKeyboard()
M.run_macro = lambda fn: runs.append(fn.__name__)

state = AppState()
state.roblox_check = False
bd = state.backdash["Backdash + 1"]
bd.update(enabled=True, hotkey="z", style="Style 1", auto_activate=True)

h = hotkeys.HotkeyManager(state)


def trigger(key):
    runs.clear()
    h._trigger(key)
    return runs[-1] if runs else None


check("Style 1 Auto On", trigger("z") == "backdash1")
bd["auto_activate"] = False
check("Style 1 Auto Off", trigger("z") == "backdash1styleoff")

bd["style"] = "Low Ping"
bd["auto_activate"] = True
check("Low Ping Auto On", trigger("z") == "backdash1low")
bd["auto_activate"] = False
check("Low Ping Auto Off", trigger("z") == "backdash1lowstyleoff")

state.super_jump.update(
    enabled=True, hotkey="c", style="Style 1", direction="Left Dash")
check("Super Jump Style 1 Left Dash", trigger("c") == "superjumpleft")
state.super_jump["direction"] = "Right Dash"
check("Super Jump Style 1 Right Dash", trigger("c") == "superjumpright")

state.super_jump.update(style="Tab Mode", direction="Left Dash")
state.super_jump["wait_times"]["wait28"] = 42
check("Super Jump Tab Mode Left Dash", trigger("c") == "superjumplefttab")
check("Tab Mode Left Dash wait28 uygulandi", M.WAIT_TIMES["wait28"] == 42,
      str(M.WAIT_TIMES["wait28"]))
state.super_jump["direction"] = "Right Dash"
state.super_jump["wait_times"]["wait29"] = 43
check("Super Jump Tab Mode Right Dash", trigger("c") == "superjumprighttab")
check("Tab Mode Right Dash wait29 uygulandi", M.WAIT_TIMES["wait29"] == 43,
      str(M.WAIT_TIMES["wait29"]))

runs.clear()
state.macros_on = False
h._trigger("z")
h._trigger("c")
check("Master kapaliyken hicbir makro calismaz", runs == [], str(runs))

state.macros_on = True
state.super_jump["enabled"] = False
bd["style"] = "Style 1"
bd["auto_activate"] = True
check("Kapali Super Jump tetiklenmez", trigger("c") is None)

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
