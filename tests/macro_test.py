"""
Jaharia — Test Makro (GUI'siz, tek basina calisir)

Calistir:  python tests/macro_test.py
Tetik:     'e'  ->  testmacro()
Cikis:     'esc'

Deneme kodlarini testmacro() icine yaz. Bu dosya GUI'den bagimsizdir ve
girdi katmani olarak engine.input'i kullanir.
"""

import atexit
import threading

import _bootstrap  # noqa: F401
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
    # press_key("q")
    mouse_move(-600, 50)
    # sleep_ms(170)
    # mouse_move(-930)
    
    # with hold("Space"):
    #     press_key("3")
    #     with hold("q"):
    #         pass
    #     sleep_ms(15)
    #     with hold("mouse_left"):
    #         pass
    #     sleep_ms(15)
    #     press_key("3")
    
    # click_mouse()
    # sleep_ms(600)
    # with hold("space"):
    #     sleep_ms(20)
    #     with hold("mouse_left"):
    #         sleep_ms(360)
    #         press_key("q")
    #         sleep_ms(50)
    
    # with hold("mouse_left"):
    #     sleep_ms(50)
    #     with hold("space"):
    #         sleep_ms(10)


    # press_key("q")
    # with hold("d"):
    #     sleep_ms(5)
    #     press_key("q")


    # with hold("a"):
    #     sleep_ms(3)
    #     with hold("q", "space"):
    #         sleep_ms(30)
    #         mouse_moveXY(540, 10)
    #         with hold("mouse_left"):
    #             sleep_ms(WAIT_TIMES["wait28"])

        
        

    # press_key("1")
    # sleep_ms(10)
    # with hold("mouse_left"):
    #     pass
    # with hold("s"):
    #     with hold("q"):
    #         pass
    # sleep_ms(10)
    # press_key("1")

    # press_key("1")sq1e1
    # with hold("s"):
    #     press_key("q")
    

    # press_key("q")
    # sleep_ms(160)
    # for _ in range(10):
    #     mouse_move(-120)
    #     sleep_ms(7)
    # for _ in range(10):
    #     mouse_move(30)
    #     sleep_ms(7)


    # --- mouse_moveXY ornek kullanim (silinebilir) ---
    # mouse_moveXY(700, 400)        # imlec tek atimda (700, 400) konumuna isinlanir
    # sleep_ms(120)
    # mouse_moveXY(700, 400, lock)  # 1 sn boyunca (700, 400)'e surekli gonderilir;
    #                               # arka planda calisir -> asagidaki satirlar beklemez
    # sleep_ms(30)
    # press_key("q")


# ---------------------------------------------------------------- algilayici

_stop = threading.Event()
_down_keys = set()


def _on_key(event):
    """Tek hook: hem down hem up. on_press/on_release birlikte kullanilamaz."""
    try:
        etype = (getattr(event, "event_type", "") or "").lower()
        name = (getattr(event, "name", "") or "").lower()
        if not name:
            return
        if etype == "up":
            _down_keys.discard(name)
            return
        if etype != "down":
            return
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
        keyboard.hook(_on_key)
        print("Test makro hazir.  Tetik: E   |   Cikis: ESC")
        _stop.wait()
    finally:
        release_all()
        winmm.timeEndPeriod(1)


if __name__ == "__main__":
    main()
