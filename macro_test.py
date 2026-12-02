"""
Jaharia — Test Makro (GUI'siz, tek basina calisir)

Calistir:  python macro_test.py
Tetik:     'e'  ->  testmacro()
Cikis:     'esc'

Deneme kodlarini testmacro() icine yaz. Bu dosya GUI'den bagimsizdir.
"""

import atexit
import ctypes
import threading
import time
from contextlib import contextmanager
from ctypes import wintypes

import keyboard

user32 = ctypes.WinDLL("user32", use_last_error=True)
winmm = ctypes.WinDLL("winmm")

ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ULONG_PTR)]


class _UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _UNION)]


user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_ABSOLUTE = 0x8000     # dx/dy mutlak koordinat (0..65535)
MOUSEEVENTF_VIRTUALDESK = 0x4000  # koordinatlar tum monitorleri kapsayan sanal masaustune gore
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

SCAN_CODES = {
    "q": 0x10, "w": 0x11, "e": 0x12, "r": 0x13, "a": 0x1E,
    "s": 0x1F, "d": 0x20, "f": 0x21, "b": 0x30,
    "space": 0x39, "shift": 0x2A, "ctrl": 0x1D,
    "z": 0x2C, "x": 0x2D, "c": 0x2E, "v": 0x2F,
    # rakamlar (1-0) - silah slotu/secme tuslari icin
    "1": 0x02, "2": 0x03, "3": 0x04, "4": 0x05, "5": 0x06,
    "6": 0x07, "7": 0x08, "8": 0x09, "9": 0x0A, "0": 0x0B,
}


def _send(*items):
    arr = (INPUT * len(items))(*items)
    if user32.SendInput(len(items), arr, ctypes.sizeof(INPUT)) != len(items):
        raise ctypes.WinError(ctypes.get_last_error())


def mouse_move(dx: int, dy: int = 0):
    _send(INPUT(type=INPUT_MOUSE,
                u=_UNION(mi=MOUSEINPUT(dx, dy, 0, MOUSEEVENTF_MOVE, 0, 0))))


# ------------------------------------------- fare: mutlak konum - mouse_moveXY
# mouse_moveXY(x, y)       -> imlec ekrandaki (x, y) noktasina ISINLANIR.
# mouse_moveXY(x, y, lock) -> lock truthy ise (True / 1 / "lock" ...) imlec
#                             1 saniye boyunca o noktaya surekli gonderilir.
#                             Bu is ARKA PLANDA yapilir: makronun geri kalani
#                             BEKLEMEZ, hemen devam eder.
#                             Sureyi degistirmek icin 3. argumani sayi ver:
#                             mouse_moveXY(x, y, 750) -> 750 ms (4. arguman
#                             lock_ms de ayni isi yapar).

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

user32.GetSystemMetrics.argtypes = (ctypes.c_int,)
user32.GetSystemMetrics.restype = ctypes.c_int


def _abs_coords(x: int, y: int):
    """Ekran koordinatini SendInput'un istedigi 0..65535 araligina cevirir."""
    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = max(1, user32.GetSystemMetrics(SM_CXVIRTUALSCREEN))
    vh = max(1, user32.GetSystemMetrics(SM_CYVIRTUALSCREEN))
    ax = int(round((int(x) - vx) * 65535.0 / max(1, vw - 1)))
    ay = int(round((int(y) - vy) * 65535.0 / max(1, vh - 1)))
    return max(0, min(65535, ax)), max(0, min(65535, ay))


def mouse_move_abs(x: int, y: int):
    """Imleci verilen mutlak ekran koordinatina isinla (tek atim)."""
    ax, ay = _abs_coords(x, y)
    _send(INPUT(type=INPUT_MOUSE,
                u=_UNION(mi=MOUSEINPUT(ax, ay, 0,
                                       MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
                                       | MOUSEEVENTF_VIRTUALDESK, 0, 0))))


# Hazir bayrak: makro icinde "mouse_moveXY(x, y, lock)" yazinca 1 saniyelik
# kilit devreye girer. (True / 1 / "lock" yazmak da ayni sonucu verir.)
lock = True


_xy_lock = {"stop": None}


def _xy_lock_worker(x, y, duration_ms, stop_evt):
    """Arka plan: imleci duration_ms boyunca (x, y)'ye surekli gonderir."""
    end = time.perf_counter() + duration_ms / 1000.0
    while not stop_evt.is_set():
        if time.perf_counter() >= end:
            break
        try:
            mouse_move_abs(x, y)
        except Exception:
            break  # pencere/oturum kapanmissa sessizce dur
        time.sleep(0.004)  # ~250 Hz


def mouse_moveXY(x: int, y: int, lock=False, lock_ms: float = 1000):
    """Mouse'u (x, y) ekran konumuna isinlar.

    lock verilmezse tek atimlik isinlanma yapilir ve donulur.
    lock truthy ise imlec lock_ms (varsayilan 1000 ms) boyunca o noktaya
    surekli gonderilir; bu dongu ARKA PLAN thread'inde calisir, yani
    makronun geri kalani bekleme yapmadan calismaya devam eder.
    Yeni bir lock cagrisi bir oncekini otomatik durdurur.
    """
    if not lock:
        mouse_move_abs(x, y)
        return

    # 3. arguman sayi ise (>1) sure kabul edilir: mouse_moveXY(x, y, 750)
    if isinstance(lock, (int, float)) and not isinstance(lock, bool) and lock > 1:
        lock_ms = float(lock)

    prev = _xy_lock["stop"]
    if prev is not None:
        prev.set()  # onceki kilit varsa kapat (ust uste binmesin)

    stop_evt = threading.Event()
    _xy_lock["stop"] = stop_evt
    threading.Thread(target=_xy_lock_worker,
                     args=(x, y, float(lock_ms), stop_evt),
                     daemon=True).start()  # ARKA PLANDA: bekleme yok


def _key(scan: int, up: bool):
    flags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0)
    _send(INPUT(type=INPUT_KEYBOARD, u=_UNION(ki=KEYBDINPUT(0, scan, flags, 0, 0))))


def _scan(name: str) -> int:
    scan = SCAN_CODES.get(name.lower())
    if scan is None:
        raise KeyError(f"'{name}' haritada yok")
    return scan


def sleep_ms(ms: float):
    """Hibrit bekleme: buyuk kismi uyur, son ~1.5 ms spin ile hassaslasir."""
    end = time.perf_counter() + ms / 1000.0
    remain = end - time.perf_counter() - 0.0015
    if remain > 0:
        time.sleep(remain)
    while time.perf_counter() < end:
        pass


# ---------------------------------------------------------------- tus durumu

_held: set = set()
_held_lock = threading.Lock()


def key_down(name: str):
    """Tusu basili birakir. key_up cagrilana kadar basili kalir."""
    scan = _scan(name)
    _key(scan, up=False)
    with _held_lock:
        _held.add(scan)


def key_up(name: str):
    scan = _scan(name)
    _key(scan, up=True)
    with _held_lock:
        _held.discard(scan)


def mouse_down():
    """Sol tiki basili birakir. mouse_up cagrilana kadar basili kalir."""
    _send(INPUT(type=INPUT_MOUSE,
                u=_UNION(mi=MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTDOWN, 0, 0))))
    with _held_lock:
        _held.add("mouse_left")


def mouse_up():
    """Basili sol tiki birakir."""
    _send(INPUT(type=INPUT_MOUSE,
                u=_UNION(mi=MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTUP, 0, 0))))
    with _held_lock:
        _held.discard("mouse_left")


def release_all():
    """Acil durum: basili kalmis tum tuslari VE sol tiki birakir."""
    with _held_lock:
        items = list(_held)
        _held.clear()
    for item in items:
        if item == "mouse_left":
            mouse_up()
        else:
            _key(item, up=True)


@contextmanager
def hold(*names: str):
    """with hold('a'): ... blok icinde 'a' basili kalir, cikista birakilir.
    Sol tik icin: with hold('mouse_left'): ..."""
    pressed = []
    try:
        for n in names:
            if n.lower() == "mouse_left":
                mouse_down()
            else:
                key_down(n)
            pressed.append(n)
        yield
    finally:
        for n in reversed(pressed):
            if n.lower() == "mouse_left":
                mouse_up()
            else:
                key_up(n)


def press_key(name: str, hold_ms: float = 20):
    """Bas + bekle + birak (tek atimlik tus)."""
    key_down(name)
    sleep_ms(max(hold_ms, 15))
    key_up(name)


def click_mouse(hold_ms: float = 20):
    """Duz sol tik: bas + bekle + birak (press_key'in fare karsiligi)."""
    mouse_down()
    sleep_ms(max(hold_ms, 15))
    mouse_up()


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

    
    

    



# ---------------------------------------------------------------- runner

_macro_lock = threading.Lock()


def run_macro(fn):
    """Makroyu ayri thread'de, ust uste binmeden ve guvenli sekilde calistirir."""
    if not _macro_lock.acquire(blocking=False):
        return

    def worker():
        try:
            fn()
        except Exception as exc:
            print(f"Makro hatasi: {exc}")
        finally:
            release_all()
            _macro_lock.release()

    threading.Thread(target=worker, daemon=True).start()


# ---------------------------------------------------------------- algilayici

_stop = threading.Event()
_last_trigger = [0.0]


def _on_key(event):
    """Kanitlanmis algilama yontemi (GUI ile ayni): on_press + isim kontrolu."""
    try:
        name = (event.name or "").lower()
        if name == "e":
            # auto-repeat (tuşu basılı tutma) koruması: 100 ms icinde tek tetik
            now = time.perf_counter()
            if now - _last_trigger[0] < 0.1:
                return
            _last_trigger[0] = now
            run_macro(testmacro)
        elif name == "esc":
            _stop.set()
    except Exception:
        pass


def main():
    atexit.register(release_all)
    winmm.timeBeginPeriod(1)
    try:
        keyboard.on_press(_on_key)
        print("Test makro hazir.  Tetik: E   |   Cikis: ESC")
        _stop.wait()
    finally:
        release_all()
        winmm.timeEndPeriod(1)


if __name__ == "__main__":
    main()
