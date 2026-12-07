"""Custom Macro calistirma: hotkey tetikleme, adim yurutme ve sag tik testi.

Gercek tusa/mouse'a DOKUNMAZ; motor katmani stub'lanir.
Calistir:  python tests/_custom_macro_run_test.py
"""
import sys
import threading
import time
from types import SimpleNamespace

import _bootstrap  # noqa: F401

import engine.input as engine_input
import engine.macros as engine_macros
import hotkeys
from state import AppState

FAILED = []


def check(label, cond, extra=""):
    line = ("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else "")
    print(line.encode("ascii", "replace").decode("ascii"))
    if not cond:
        FAILED.append(label)


class StubKeyboard:
    def hook(self, cb):
        self.handler = cb

    def is_pressed(self, key):
        return False


def key(manager, name, etype="down"):
    manager._on_event(SimpleNamespace(event_type=etype, name=name))


def tap(manager, name):
    key(manager, name, "down")
    key(manager, name, "up")


# ------------------------------------------------------- hotkey tetikleme
state = AppState()
state.roblox_check = False
macro = state.add_custom_macro()
macro.update(name="Run Me", hotkey="j", enabled=True, mode="once")
macro["steps"] = [{"type": "mouse", "kind": "coordinate", "x": "10", "y": "20"}]

runs = []
original_run_custom = engine_macros.run_custom_macro
engine_macros.run_custom_macro = lambda m: runs.append(m.get("name"))

hotkeys.keyboard = StubKeyboard()
manager = hotkeys.HotkeyManager(state)
manager.start()

tap(manager, "j")
check("Custom macro hotkey calisir", runs == ["Run Me"], str(runs))

macro["enabled"] = False
runs.clear()
tap(manager, "j")
check("Kapali custom macro calismaz", runs == [], str(runs))

macro["enabled"] = True
state.macros_on = False
runs.clear()
tap(manager, "j")
check("Master kapaliyken custom macro calismaz", runs == [], str(runs))

state.macros_on = True
runs.clear()
tap(manager, "x")
check("Farkli tus custom macro tetiklemez", runs == [], str(runs))

# ------------------------------------------------------- hold modu
hold_macro = state.add_custom_macro()
hold_macro.update(name="Hold Me", hotkey="o", enabled=True, mode="hold")
holds = []
original_run_hold = getattr(engine_macros, "run_custom_macro_hold", None)
engine_macros.run_custom_macro_hold = (
    lambda m, stop: holds.append((m.get("name"), stop)) or True
)
key(manager, "o", "down")
check("Hold modu basinca baslar",
      len(holds) == 1 and holds[0][0] == "Hold Me"
      and not holds[0][1].is_set(), str(holds))
key(manager, "o", "up")
check("Hold modu birakinca durur", holds[0][1].is_set(), str(holds[0][1]))
key(manager, "o", "down")
key(manager, "o", "up")
check("Hold tekrar baslatilip durdurulabilir",
      len(holds) == 2 and holds[1][1].is_set(), str(len(holds)))

if original_run_hold is not None:
    engine_macros.run_custom_macro_hold = original_run_hold
    stop_event = threading.Event()
    iterations = []
    original_execute = engine_macros.execute_custom_steps

    def count_steps(steps, stop_event=None):
        iterations.append(1)
        if len(iterations) >= 3:
            stop_event.set()

    engine_macros.execute_custom_steps = count_steps
    engine_macros.execute_custom_hold({"steps": [{"type": "mouse"}]},
                                      stop_event)
    engine_macros.execute_custom_steps = original_execute
    check("Hold dongusu birakilana kadar tekrarlar",
          len(iterations) == 3, str(len(iterations)))

# Keyup olayi kacarsa hold watchdog'u kilit ve tus durumunu kurtarir
engine_macros.run_custom_macro_hold = (
    lambda m, stop: holds.append((m.get("name"), stop)) or True
)
watch_macro = state.add_custom_macro()
watch_macro.update(name="Watch Me", hotkey="p", enabled=True, mode="hold")
key(manager, "p", "down")
time.sleep(0.35)
check("Kacirilan keyup hold'u durdurur",
      holds[-1][0] == "Watch Me" and holds[-1][1].is_set(),
      str(holds[-1]))
check("Kacirilan keyup tus durumunu temizler",
      "p" not in manager._down_keys, str(manager._down_keys))
key(manager, "p", "up")

# ------------------------------------------------------- adim yurutme
calls = []
engine_macros.mouse_moveXY = lambda x, y: calls.append(("xy", x, y))
engine_macros.mouse_move = lambda dx, dy=0: calls.append(("move", dx, dy))
engine_macros.sleep_ms = lambda ms: calls.append(("sleep", ms))
engine_macros.click_mouse = lambda *a, **k: calls.append(("click", a, k))
engine_macros.mouse_down = lambda *a, **k: calls.append(("down", a, k))
engine_macros.mouse_up = lambda *a, **k: calls.append(("up", a, k))
engine_macros.key_down = lambda *a, **k: calls.append(("key_down", a, k))
engine_macros.key_up = lambda *a, **k: calls.append(("key_up", a, k))
engine_macros.press_key = lambda *a, **k: calls.append(("press_key", a, k))


def run_steps(steps):
    calls.clear()
    engine_macros.execute_custom_steps(steps)
    return list(calls)


result = run_steps([{"type": "mouse", "kind": "coordinate",
                     "x": "100", "y": "-50"}])
check("Coordinate mutlak konuma gider", result == [("xy", 100, -50)], str(result))

result = run_steps([{"type": "mouse", "kind": "raw",
                     "raw_x": "500", "raw_y": "100",
                     "x_dir": "left", "y_dir": "up",
                     "step": "10", "step_wait": "2"}])
moves = [c for c in result if c[0] == "move"]
sleeps = [c for c in result if c[0] == "sleep"]
check("Raw 10 parcaya bolunur", moves == [("move", -50, -10)] * 10,
      str(moves))
check("Raw her parcada step wait uygular", sleeps == [("sleep", 2)] * 10,
      str(sleeps))

result = run_steps([{"type": "mouse", "kind": "raw",
                     "raw_x": "500", "raw_y": "100",
                     "x_dir": "right", "y_dir": "down",
                     "step": "1", "step_wait": "5"}])
check("Step 1 tek hareket ve beklemesiz",
      result == [("move", 500, 100)], str(result))

result = run_steps([{"type": "mouse", "kind": "click",
                     "button": "right", "click_mode": "release"}])
check("Right click bas cek", result == [("click", (), {"button": "right"})],
      str(result))

result = run_steps([{"type": "mouse", "kind": "click",
                     "button": "right", "click_mode": "hold"}])
check("Right click basili tut", result == [("down", ("right",), {})],
      str(result))

result = run_steps([{"type": "mouse", "kind": "click",
                     "button": "left", "click_mode": "up"}])
check("Left click birak", result == [("up", (), {})], str(result))

result = run_steps([{"type": "mouse", "kind": "click"}])
check("Click varsayilan left release",
      result == [("click", (), {"button": "left"})], str(result))

result = run_steps([{"type": "keyboard", "key": "q", "action": "release"}])
check("Keyboard release tusu bas cek", result == [("press_key", ("q",), {})],
      str(result))

result = run_steps([{"type": "keyboard", "key": "space", "action": "hold"}])
check("Keyboard hold tusu basili tut",
      result == [("key_down", ("space",), {})], str(result))

result = run_steps([{"type": "keyboard", "key": "ctrl", "action": "up"}])
check("Keyboard up tusu birak", result == [("key_up", ("ctrl",), {})],
      str(result))

result = run_steps([{"type": "keyboard"}])
check("Keyboard varsayilan q release",
      result == [("press_key", ("q",), {})], str(result))

result = run_steps([{"type": "wait_time", "wait_ms": "250"}])
check("Wait Time milisaniye bekler", result == [("sleep", 250)], str(result))

result = run_steps([{"type": "wait_time", "wait_ms": "-5"}])
check("Negatif bekleme calistirilmaz", result == [], str(result))

result = run_steps([{"type": "wait_time"}])
check("Wait Time varsayilan 500 ms", result == [("sleep", 500)], str(result))

# Uctan uca: hotkey -> gercek run_custom_macro -> adimlar
engine_macros.run_custom_macro = original_run_custom
engine_macros.run_macro = lambda fn: fn()
macro["steps"] = [{"type": "mouse", "kind": "coordinate",
                   "x": "7", "y": "8"}]
calls.clear()
tap(manager, "j")
check("Hotkey adimlari gercekten calistirir", calls == [("xy", 7, 8)],
      str(calls))

# ------------------------------------------------------- release / kilit
sent = []
original_send = engine_input._send
engine_input._send = lambda *items: sent.extend(items)
try:
    engine_input._held.clear()
    engine_input.key_down("s")
    release_error = None
    try:
        engine_input.release_all()
    except Exception as exc:  # noqa: BLE001 - testte hatayi raporluyoruz
        release_error = repr(exc)
    check("Basili klavye tusu release_all ile birakilir",
          release_error is None, str(release_error))
    check("release_all bekleme setini temizler",
          engine_input._held == set(), str(engine_input._held))
    key_up_flags = [
        item.u.ki.dwFlags for item in sent
        if item.type == engine_input.INPUT_KEYBOARD
    ]
    check("release_all keyup bayragi gonderir",
          any(flag & engine_input.KEYEVENTF_KEYUP for flag in key_up_flags),
          str(key_up_flags))
finally:
    engine_input._send = original_send
    engine_input._held.clear()

# release_all hata verse bile makro kilidi acilmali (yoksa tum makrolar durur)
original_release_all = engine_macros.release_all


def boom_release():
    raise RuntimeError("release failed")


engine_macros.release_all = boom_release
try:
    started = threading.Event()
    engine_macros.run_macro(lambda: started.set())
    started.wait(1.0)
    time.sleep(0.1)
    locked = engine_macros._macro_lock.locked()
    check("release hatasinda run_macro kilidi acilir", not locked,
          str(locked))

    stop_event = threading.Event()
    stop_event.set()
    engine_macros.run_custom_macro_hold({"steps": []}, stop_event)
    deadline = time.time() + 1.0
    while engine_macros._macro_lock.locked() and time.time() < deadline:
        time.sleep(0.01)
    time.sleep(0.1)
    locked = engine_macros._macro_lock.locked()
    check("release hatasinda hold kilidi acilir", not locked, str(locked))
finally:
    engine_macros.release_all = original_release_all
    if engine_macros._macro_lock.locked():
        engine_macros._macro_lock.release()

# ------------------------------------------------------- sag tik bayraklari
sent = []
original_send = engine_input._send
engine_input._send = lambda *items: sent.extend(items)
try:
    engine_input._held.clear()
    engine_input.mouse_down("right")
    engine_input.mouse_up("right")
    flags = [item.u.mi.dwFlags for item in sent]
    check("Right down bayragi gonderilir",
          engine_input.MOUSEEVENTF_RIGHTDOWN in flags, str(flags))
    check("Right up bayragi gonderilir",
          engine_input.MOUSEEVENTF_RIGHTUP in flags, str(flags))

    sent.clear()
    engine_input.click_mouse(button="left")
    flags = [item.u.mi.dwFlags for item in sent]
    check("Left click varsayilan bayraklari",
          engine_input.MOUSEEVENTF_LEFTDOWN in flags
          and engine_input.MOUSEEVENTF_LEFTUP in flags, str(flags))
finally:
    engine_input._send = original_send
    engine_input._held.clear()

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
