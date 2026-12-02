"""
Jaharia — Test Makro (GUI'siz, tek basina calisir)

Calistir:  python macro_test.py
Tetik:     'e'  ->  testmacro()
Cikis:     'esc'

Deneme kodlarini testmacro() icine yaz. Bu dosya GUI'den bagimsizdir ve
girdi katmani olarak engine.input'i kullanir.
"""

import atexit
import threading

import keyboard

from engine.input import (
    _send,
    INPUT,
    INPUT_KEYBOARD,
    INPUT_MOUSE,
    KEYEVENTF_KEYUP,
    KEYEVENTF_SCANCODE,
    MOUSEEVENTF_ABSOLUTE,
    MOUSEEVENTF_LEFTDOWN,
    MOUSEEVENTF_LEFTUP,
    MOUSEEVENTF_MOVE,
    MOUSEEVENTF_VIRTUALDESK,
    MOUSEINPUT,
    SCAN_CODES,
    KEYBDINPUT,
    _UNION,
    click_mouse,
    hold,
    key_down,
    key_up,
    lock,
    mouse_down,
    mouse_move,
    mouse_moveXY,
    mouse_move_abs,
    mouse_up,
    press_key,
    release_all,
    sleep_ms,
    user32,
    winmm,
    _abs_coords,
    _key,
    _scan,
    _xy_lock,
    _xy_lock_worker,
)
from engine.macros import run_macro

# ---------------------------------------------------------------- makrolar

WAIT_TIMES = {
    "wait1": 110,
    "wait2": 10,
    "wait3": 7,
}


def testmacro():
    press_key("q")
    sleep_ms(160)
    for _ in range(10):
        mouse_move(-120)
        sleep_ms(7)
    for _ in range(10):
        mouse_move(30)
        sleep_ms(7)

    # --- mouse_moveXY ornek kullanim (silinebilir) ---
    mouse_moveXY(700, 400)        # imlec tek atimda (700, 400) konumuna isinlanir
    sleep_ms(120)
    mouse_moveXY(700, 400, lock)  # 1 sn boyunca (700, 400)'e surekli gonderilir;
                                  # arka planda calisir -> asagidaki satirlar beklemez
    sleep_ms(30)
    press_key("q")


# ---------------------------------------------------------------- algilayici

_stop = threading.Event()
_down_keys = set()


def _on_release(event):
    name = (getattr(event, "name", "") or "").lower()
    if name:
        _down_keys.discard(name)


def _on_key(event):
    """Kanitlanmis algilama yontemi (GUI ile ayni): on_press + isim kontrolu."""
    try:
        name = (event.name or "").lower()
        if name in _down_keys:
            return  # auto-repeat korumasi
        _down_keys.add(name)
        if name == "e":
            run_macro(testmacro)
        elif name == "esc":
            _stop.set()
    except Exception as exc:
        print(f"[macro_test] tus hatasi: {exc}")


def main():
    atexit.register(release_all)
    winmm.timeBeginPeriod(1)
    try:
        keyboard.on_press(_on_key)
        keyboard.on_release(_on_release)
        print("Test makro hazir.  Tetik: E   |   Cikis: ESC")
        _stop.wait()
    finally:
        release_all()
        winmm.timeEndPeriod(1)


if __name__ == "__main__":
    main()
