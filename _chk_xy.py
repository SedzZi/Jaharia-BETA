"""mouse_moveXY icin dogrulama testi (macro_gui.py + macro_test.py).

GERCEK fare/klavye girdisi GONDERILMEZ: _send ve GetSystemMetrics stub'lanir.
Calistir:  python _chk_xy.py
"""
import io
import os
import sys
import threading
import time
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

import flet as ft

FAILED = []


def check(label, cond, extra=""):
    print(("    OK  " if cond else "    FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


# --------------------------------------------------------------- stub'lar
SCREEN = {"vx": 0, "vy": 0, "vw": 1920, "vh": 1080}


class FakeUser32:
    def GetSystemMetrics(self, idx):
        return {76: SCREEN["vx"], 77: SCREEN["vy"],
                78: SCREEN["vw"], 79: SCREEN["vh"]}[idx]


class ModProxy:
    """Hem exec namespace (dict) hem gercek modul icin attribute proxy.
    Boylece mod._send = ... yazinca fonksiyonlarin gordugu global patch'lenir."""

    def __init__(self, ns):
        object.__setattr__(self, "_ns", ns)

    def __getattr__(self, k):
        ns = object.__getattribute__(self, "_ns")
        return ns[k] if isinstance(ns, dict) else getattr(ns, k)

    def __setattr__(self, k, v):
        ns = object.__getattribute__(self, "_ns")
        if isinstance(ns, dict):
            ns[k] = v
        else:
            setattr(ns, k, v)


def load_modules():
    """macro_test dogrudan, macro_gui ise ft.app notrlestirilerek yuklenir."""
    import macro_test as T

    GUI = os.path.join(ROOT, "macro_gui.py")
    src = io.open(GUI, encoding="utf-8").read()
    orig = ft.app
    ft.app = lambda *a, **k: None
    G = {"__name__": "macro_gui_under_test", "__file__": GUI}
    try:
        exec(compile(src, GUI, "exec"), G)
    finally:
        ft.app = orig
    return [("macro_gui.py", ModProxy(G)), ("macro_test.py", ModProxy(T))]


def instrument(mod):
    """_send kaydedici + sahte user32 tak. (restore fonksiyonu da doner.)"""
    sent = []
    orig_send, orig_user32 = mod._send, mod.user32

    def rec_send(*items):
        for it in items:
            mi = it.u.mi
            sent.append({"t": time.perf_counter(), "type": it.type,
                         "flags": mi.dwFlags, "x": mi.dx, "y": mi.dy})

    mod._send = rec_send
    mod.user32 = FakeUser32()

    def restore():
        mod._send = orig_send
        mod.user32 = orig_user32

    return sent, restore


ABS_FLAGS = 0x0001 | 0x8000 | 0x4000  # MOVE | ABSOLUTE | VIRTUALDESK


def run_suite(name, mod):
    print(f"\n=== {name} ===")
    sent, restore = instrument(mod)
    M = mod.MOUSEEVENTF_MOVE | mod.MOUSEEVENTF_ABSOLUTE | mod.MOUSEEVENTF_VIRTUALDESK
    check("flag sabitleri dogru", M == ABS_FLAGS, hex(M))
    check("hazir 'lock' bayragi tanimli", mod.lock is True)

    # 1) tek atim isinlanma
    sent.clear()
    mod.mouse_moveXY(0, 0)
    check("tek atim: 1 SendInput cagrisi", len(sent) == 1, str(len(sent)))
    e = sent[0]
    check("tek atim: mouse tipi + absolut+virtualdesk flag",
          e["type"] == mod.INPUT_MOUSE and e["flags"] == ABS_FLAGS, str(e))

    sent.clear()
    mod.mouse_moveXY(1919, 1079)
    check("(1919,1079) -> (65535,65535)", (sent[0]["x"], sent[0]["y"]) == (65535, 65535),
          f"{sent[0]['x']},{sent[0]['y']}")

    sent.clear()
    mod.mouse_moveXY(960, 540)
    cx, cy = sent[0]["x"], sent[0]["y"]
    check("(960,540) -> merkez bolge (~32768)", abs(cx - 32768) <= 40 and abs(cy - 32768) <= 40,
          f"{cx},{cy}")

    # geri donusum: gonderilen 0..65535 degeri tekrar piksele cevrilince ayni nokta
    ok_rt = True
    detail = []
    for px, py in ((0, 0), (1, 1), (100, 250), (960, 540), (1918, 1078), (1919, 1079)):
        sent.clear()
        mod.mouse_moveXY(px, py)
        ax, ay = sent[0]["x"], sent[0]["y"]
        bx = round(ax * (SCREEN["vw"] - 1) / 65535.0)
        by = round(ay * (SCREEN["vh"] - 1) / 65535.0)
        detail.append(f"({px},{py})->({ax},{ay})->({bx},{by})")
        if (bx, by) != (px, py):
            ok_rt = False
    check("piksel <-> 65535 donusumu birebir", ok_rt, " | ".join(detail))

    sent.clear()
    mod.mouse_moveXY(-500, 5000)
    check("ekran disi degerler kirpilir (0..65535)",
          (sent[0]["x"], sent[0]["y"]) == (0, 65535), f"{sent[0]['x']},{sent[0]['y']}")

    sent.clear()
    mod.mouse_moveXY(500, 500, 0)
    check("lock=0 -> tek atim (kilit yok)", len(sent) == 1, str(len(sent)))
    sent.clear()
    mod.mouse_moveXY(123, 456, False)
    check("lock=False -> tek atim", len(sent) == 1 and sent[0]["x"] > 0, str(len(sent)))

    # 2) kilit: cagri aninda donmeli (bloklamaz)
    sent.clear()
    base_threads = threading.active_count()
    t0 = time.perf_counter()
    mod.mouse_moveXY(700, 400, mod.lock)
    call_ms = (time.perf_counter() - t0) * 1000
    check("kilit cagrisi ANINDA doner (<30 ms)", call_ms < 30, f"{call_ms:.1f} ms")

    # 3) kilit boyunca surekli gonderim
    time.sleep(0.30)
    mid = len(sent)
    check("kilit surekli gonderiyor (300 ms'de >40 atim)", mid > 40, f"{mid} atim")
    check("kilit dogru konuma gonderiyor", all(s["x"] > 0 for s in sent), "")

    # makronun devami beklemeden calisiyor mu
    marks = []
    tm = time.perf_counter()
    mod.mouse_moveXY(300, 300, mod.lock)  # yeni kilit (oncekini durdurur)
    after = len(sent)
    marks.append(("key", "q"))            # makro devami
    mod.sleep_ms  # dokunma, sadece ornek
    devam_ms = (time.perf_counter() - tm) * 1000
    check("kilit varken makro devami hemen calisti (<30 ms)", devam_ms < 30, f"{devam_ms:.1f} ms")

    time.sleep(0.30)
    check("yeni kilit de gonderiyor", len(sent) > after + 40, f"{len(sent) - after} atim")

    # 4) 1 saniye sonra kendiliginden durur
    time.sleep(0.9)  # ilk kilitten ~1.5 sn sonra
    n1 = len(sent)
    time.sleep(0.25)
    n2 = len(sent)
    check("1 sn sonra durur (yeni atim yok)", n2 == n1, f"{n1} -> {n2}")

    end = time.time() + 2.0
    while threading.active_count() > base_threads and time.time() < end:
        time.sleep(0.02)
    check("kilit thread'i sonlanir (thread sizmasi yok)",
          threading.active_count() <= base_threads, f"{threading.active_count()} vs {base_threads}")

    # 5) sayisal sure: mouse_moveXY(x, y, 400) -> ~400 ms
    sent.clear()
    mod.mouse_moveXY(800, 600, 400)
    time.sleep(0.30)
    early = len(sent)
    time.sleep(0.35)  # toplam 650 ms
    late = len(sent)
    time.sleep(0.20)
    check("sayisal sure 400 ms: once gonderir sonra durur", early > 40 and late == len(sent),
          f"300ms={early}, 650ms+={late - early}")

    # 6) son durum: _xy_lock kaydi
    check("_xy_lock son event'i kayitli", mod._xy_lock["stop"] is not None)
    sent.clear()
    restore()


for nm, md in load_modules():
    run_suite(nm, md)

# --------------------------------------------------- opsiyonel: CANLI test
if "--live" in sys.argv:
    print("\n=== CANLI TEST (gercek imlec: 1 isinlanma + eski konuma geri alma) ===")
    import ctypes
    from ctypes import wintypes

    import macro_test as T

    u32 = ctypes.WinDLL("user32", use_last_error=True)

    class POINT(ctypes.Structure):
        _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]

    def cursor():
        p = POINT()
        u32.GetCursorPos(ctypes.byref(p))
        return (p.x, p.y)

    before = cursor()

    # Bu oturumda imlec gercekten kontrol edilebiliyor mu? (sandbox/headless ise SKIP)
    def controllable():
        u32.SetCursorPos(400, 400)
        time.sleep(0.06)
        moved = cursor()
        u32.SetCursorPos(before[0], before[1])
        time.sleep(0.06)
        return abs(moved[0] - 400) <= 3 and abs(moved[1] - 400) <= 3

    if not controllable():
        print("    SKIP | Bu oturumda imlec kontrolu yok (etkilesimli masaustu degil).")
        print("           Elle dogrulama: python macro_test.py -> E tusu")
        print("           (iminleci once (700,400)'e isinlar, sonra 1 sn o noktada kilitler)")
    else:
        T.mouse_moveXY(120, 120)
        time.sleep(0.05)
        got = cursor()
        check("CANLI: imlec gercekten (120,120)'ye isinladi",
              abs(got[0] - 120) <= 2 and abs(got[1] - 120) <= 2, f"{got}")
        T.mouse_moveXY(before[0], before[1])  # geri al
        time.sleep(0.05)
        back = cursor()
        check("CANLI: imlec eski konuma dondu",
              abs(back[0] - before[0]) <= 2 and abs(back[1] - before[1]) <= 2, f"{back} vs {before}")

        # kilit: 300 ms boyunca baska yere cekilse bile geri getirir mi?
        T.mouse_moveXY(200, 200, 300)
        time.sleep(0.15)
        u32.SetCursorPos(600, 600)  # kilit calisirken imleci baska yere cek
        time.sleep(0.05)
        got2 = cursor()
        check("CANLI: kilit imleci konumda tutuyor (~200,200)",
              abs(got2[0] - 200) <= 3 and abs(got2[1] - 200) <= 3, f"{got2}")
        time.sleep(0.35)
        T.mouse_moveXY(before[0], before[1])  # geri al
        time.sleep(0.05)
        check("CANLI: kilit bitti, imlec serbest kaldi",
              abs(cursor()[0] - before[0]) <= 2, f"{cursor()} vs {before}")

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ")
    for f in FAILED:
        print("  -", f)
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
