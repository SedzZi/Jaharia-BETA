import atexit
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from ctypes import wintypes

import flet as ft
import keyboard

import config_manager

# ========================================================================
#  Sensitivity hesaplayicisinin urettigi degiskenler (baslangic: 0.0)
#  roblox_sensitivity_calculator() her sens yazisinda bunlari gunceller.
#  Makrolarda direkt kullan: mouse_move(int(S1)), sleep_ms(abs(T1)) vb.
# ========================================================================
S1 = S2 = S3 = S4 = S5 = S6 = S7 = S8 = S9 = S10 = 0.0

# ==================== MACRO MOTORU (eski macro.py, artik tek dosyada) ====================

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


def sleep_ms(ms: float):
    """Hibrit bekleme: buyuk kismi uyur, son ~1.5 ms spin ile hassaslasir."""
    end = time.perf_counter() + ms / 1000.0
    remain = end - time.perf_counter() - 0.0015
    if remain > 0:
        time.sleep(remain)
    while time.perf_counter() < end:
        pass


def _scan(name: str) -> int:
    scan = SCAN_CODES.get(name.lower())
    if scan is None:
        raise KeyError(f"'{name}' haritada yok")
    return scan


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


# -------------------------------------------------- fare sol tik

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


def click_mouse(hold_ms: float = 20):
    """Duz sol tik: bas + bekle + birak (press_key'in fare karsiligi)."""
    mouse_down()
    sleep_ms(max(hold_ms, 15))
    mouse_up()


# -------------------------------------------------- Roblox onplan kontrolu
# AHK'deki WinActive("ahk_exe RobloxPlayerBeta.exe") karsiligi.

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
kernel32.QueryFullProcessImageNameW.argtypes = (
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
)
kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def _foreground_process_name() -> str:
    """On plandaki pencerenin process adini dondurur (ornek: 'RobloxPlayerBeta.exe')."""
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return ""
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not handle:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(512)
            size = wintypes.DWORD(512)
            if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                return (buf.value or "").rsplit("\\", 1)[-1].lower()
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        pass
    return ""


def is_roblox_active() -> bool:
    """Roblox (RobloxPlayerBeta.exe) su an on plandaysa True doner."""
    return _foreground_process_name() == "robloxplayerbeta.exe"


# ==================== GUI ====================


def main(page: ft.Page):
    # Temel pencere ayarları
    page.title = "Jaharia"
    page.bgcolor = "#0D0D0D"
    page.window.title_bar_hidden = True  # Windows başlık çubuğunu gizle
    page.window.title_bar_height = 0  # Başlık çubuğu yüksekliğini sıfırla
    page.window.width = 900
    page.window.height = 600
    page.window.resizable = False
    # Uygulama/taskbar logosu
    page.window.icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assest", "logo.ico")
    page.padding = 0
    page.margin = 0

    # Makro için hassas zamanlayıcı
    try:
        winmm.timeBeginPeriod(1)
        atexit.register(winmm.timeEndPeriod, 1)
        atexit.register(release_all)  # uygulama kapanirken tuslari birak
    except Exception:
        pass  # winmm sadece Windows'ta vardır

    # Başlangıç sens değeriyle hesaplayıcıyı bir kez çalıştır (0.4 default)
    roblox_sensitivity_calculator(0.4)

    # General sekmesindeki "Roblox Check" durumunu tutar (tum sekmeler erisir)
    roblox_check = {"enabled": False}
    # General sekmesindeki Overlay checkbox durumu (LOCKED/FREE)
    overlay_state = {"enabled": False, "locked": True}

    # Config Apply sonrasi sekmelerin UI'ini state'ten yenileyen fonksiyonlar.
    ui_sync = {}

    def _safe_update(c):
        # Sekme sayfada degilken update() hata verir; sessizce atla.
        try:
            if c is not None and c.page is not None:
                c.update()
        except Exception:
            pass

    # ------------------- SEKME İÇERİKLERİ -------------------

    def general_content():
        # Sekme her geçişte yeniden kurulmasın: aynı instance cache'ten döner.
        if getattr(general_content, "_ui", None) is not None:
            return general_content._ui

        def on_sens_changed(e):
            # Edit kutusuna HER yazışta hesaplayıcı çalışır
            roblox_sensitivity_calculator(sens_field.value)

        def on_roblox_check_changed(e):
            # Acikken macrolar yalnizca Roblox on plandayken calisir
            roblox_check["enabled"] = bool(e.control.value)
            refresh_hud()  # Roblox Check HUD gorunurlugunu de etkiler

        def on_overlay_changed(e):
            overlay_state["enabled"] = bool(e.control.value)
            overlay_btn.visible = overlay_state["enabled"]
            overlay_btn.update()
            if overlay_state["enabled"]:
                _write_hud_state()
                _start_hud_process()
            else:
                _stop_hud_process()
            refresh_hud()

        def toggle_overlay_lock(e):
            # LOCKED: sabit + saf görüntü / FREE: sürüklenebilir
            overlay_state["locked"] = not overlay_state["locked"]
            overlay_btn_text.value = "LOCKED" if overlay_state["locked"] else "FREE"
            overlay_btn_text.update()
            _write_hud_state()

        overlay_btn_text = ft.Text(
            "LOCKED",
            size=12,
            weight=ft.FontWeight.BOLD,
            color="#26A69A",
        )

        overlay_btn = ft.Container(
            content=overlay_btn_text,
            visible=False,
            padding=ft.padding.only(left=10, right=10, top=6, bottom=6),
            border_radius=6,
            border=ft.border.all(1, "#26A69A"),
            ink=True,
            on_click=toggle_overlay_lock,
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        )

        sens_field = ft.TextField(
            value="0.4",
            width=110,
            height=44,
            text_align=ft.TextAlign.CENTER,
            input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9.]*$"),  # sadece sayı ve nokta
            text_style=ft.TextStyle(color="#CFCFCF"),
            border_color="#4A4A4A",
            bgcolor="#1A1A1A",
            content_padding=ft.padding.only(top=14),
            on_change=on_sens_changed,
        )
        # Config sekmesi hassasiyeti okuyabilsin diye cache'le.
        general_content._sens_field = sens_field

        # Config Apply sync'inin kullanacagi checkbox'lar (listeye referans verilir).
        roblox_cb = ft.Checkbox(
            label="Roblox Check",
            value=roblox_check["enabled"],
            active_color="#26A69A",
            label_style=ft.TextStyle(color="#EAEAEA"),
            on_change=on_roblox_check_changed,
        )

        overlay_cb = ft.Checkbox(
            label="Overlay",
            value=overlay_state["enabled"],
            active_color="#26A69A",
            label_style=ft.TextStyle(color="#EAEAEA"),
            on_change=on_overlay_changed,
        )

        general_ui = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        "General",
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color="#EAEAEA",
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Roblox Sensitivity :", size=14, color="#9A9A9A"),
                            sens_field,
                        ],
                        spacing=10,
                    ),
                    roblox_cb,
                    ft.Row(
                        controls=[
                            overlay_cb,
                            overlay_btn,  # sadece Overlay acikken gorunur
                        ],
                        spacing=10,
                    ),
                ],
                spacing=16,
            ),
            expand=True,
            alignment=ft.alignment.top_center,
        )

        # Config Apply sonrasi General UI'ini state'ten yenile.
        def _sync_general():
            roblox_cb.value = roblox_check["enabled"]
            overlay_cb.value = overlay_state["enabled"]
            overlay_btn.visible = overlay_state["enabled"]
            overlay_btn_text.value = "LOCKED" if overlay_state["locked"] else "FREE"
            _safe_update(roblox_cb)
            _safe_update(overlay_cb)
            _safe_update(overlay_btn)
            _safe_update(overlay_btn_text)

        ui_sync["general"] = _sync_general

        general_content._ui = general_ui
        return general_ui

    def lethal_content():
        name_hint = "Lethal"
        # Sekme her geçişte yeniden kurulmasın: aynı instance cache'ten döner.
        if getattr(lethal_content, "_ui", None) is not None:
            return lethal_content._ui

        # ---- Lethal sekmesi stateful içeriği ----
        state = {
            "enabled": False,
            "hotkey": "r",
            "style": "Dash Style 1",
            "capturing": False,
        }
        hud_registry[name_hint] = state  # HUD kaydi

        # Her Dash Style'ın kendine özel bekleme değeri:
        # Style 1 -> wait4, Style 2 -> wait5 (GUI'de ikisi de "Wait Time 1" görünür)
        STYLES = ("Dash Style 1", "Dash Style 2", "Dash Style 3")
        lethal_wait_times = {
            s: {
                "wait4": WAIT_TIMES.get("wait4", 200),
                "wait5": WAIT_TIMES.get("wait5", 200),
                "wait11": WAIT_TIMES.get("wait11", 190),
            }
            for s in STYLES
        }
        # Style -> (bekleme anahtari, makro fonksiyonu)
        _LETHAL_MAP = {
            "Dash Style 1": ("wait4", lethaldashstyle1),
            "Dash Style 2": ("wait5", lethaldashstyle2),
            "Dash Style 3": ("wait11", lethaldashstyle3),
        }
        _MODIFIERS = (
            "ctrl", "alt", "shift",
            "left ctrl", "right ctrl", "left alt", "right alt",
            "left shift", "right shift",
            "left windows", "right windows", "left cmd", "right cmd",
        )

        def _finish_capture(combo):
            state["capturing"] = False
            try:
                if combo in (None, "", "esc"):
                    # ESC iptal eder, eski hotkey kalır
                    hotkey_btn_text.value = state["hotkey"].upper()
                else:
                    state["hotkey"] = combo
                    hotkey_btn_text.value = combo.upper()  # ekranda büyük harf
                hotkey_box.update()
                refresh_hud()
            except Exception:
                pass  # UI kapatılmış olabilir

        def _on_lethal_key_global(event):
            # Uygulama boyunca TEK SEFER kurulan kalıcı dinleyici.
            try:
                if event.event_type != "down":
                    return
                name = (event.name or "").lower()
                if not name:
                    return

                if state["capturing"]:
                    if name == "esc":
                        threading.Thread(target=_finish_capture, args=(None,), daemon=True).start()
                        return
                    if name in _MODIFIERS:
                        return  # modifier tek başına; kombinasyon beklenir
                    mods = [m for m in ("ctrl", "alt", "shift") if keyboard.is_pressed(m)]
                    combo = "+".join(mods + [name])
                    threading.Thread(target=_finish_capture, args=(combo,), daemon=True).start()
                    return

                style = state["style"]
                # Şimdilik makrosu olan style'lar: 1 -> wait4, 2 -> wait5
                # (Dash Style 3 makrosu eklenince _LETHAL_MAP'e ekle)
                if not state["enabled"] or style not in _LETHAL_MAP:
                    return
                hk = state["hotkey"] or "r"

                parts = hk.split("+")
                need_mods, key = parts[:-1], parts[-1]
                if name != key:
                    return
                for m in need_mods:
                    if not keyboard.is_pressed(m):
                        return
                if not need_mods:
                    for m in ("ctrl", "alt", "shift"):
                        if keyboard.is_pressed(m):
                            return  # istenmeyen modifier basılı
                wait_key, macro_fn = _LETHAL_MAP[style]
                # Aktif Dash Style'ın kendi bekleme süresini makroya uygula
                WAIT_TIMES[wait_key] = lethal_wait_times[style][wait_key]
                # Roblox Check aciksa: yalnizca Roblox on plandayken calisir
                if roblox_check["enabled"] and not is_roblox_active():
                    return
                run_macro(macro_fn)
            except Exception:
                pass

        # Kalıcı dinleyicileri yalnızca 1 kez kur
        if not getattr(lethal_content, "_listeners", False):
            keyboard.on_press(_on_lethal_key_global)
            lethal_content._listeners = True

        def on_enable_changed(e):
            state["enabled"] = e.control.value
            refresh_hud()

        def on_style_changed_ui(style):
            # Style değişince: state güncellenir, bekleme süresi o style'a
            # ait kendi değeriyle yeniden kurulur (eski ayarlar gizlenir).
            state["style"] = style
            try:
                dropdown_label.value = style
                dropdown_label.update()
                settings_area.content = build_settings(style)
                settings_area.update()
                preview_area.content = build_preview(style)  # adim listesi de guncellenir
                preview_area.update()
            except Exception:
                pass  # UI kapatılmış olabilir

        # ---- Hotkey yakalama (klavye) ----
        def start_capture(e):
            if state["capturing"]:
                # Tekrar tıklanırsa dinlemeyi iptal et
                threading.Thread(target=_finish_capture, args=(None,), daemon=True).start()
                return
            state["capturing"] = True
            hotkey_btn_text.value = "Press a key..."
            hotkey_box.update()
            refresh_hud()

        hotkey_btn_text = ft.Text(
            state["hotkey"].upper(),  # ekranda büyük harf
            size=14,
            color="#CFCFCF",
        )

        hotkey_box = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text("Hotkey:", size=14, color="#9A9A9A"),
                    hotkey_btn_text,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            width=180,
            height=44,
            border=ft.border.all(1, "#4A4A4A"),
            border_radius=6,
            bgcolor="#1A1A1A",
            on_click=start_capture,
            ink=True,
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        )
        hotkey_box.on_hover = lambda e: (
            setattr(e.control, "border", ft.border.all(1, "#7A7A7A")),
            e.control.update(),
        )

        # ---- Dash Style seçici (custom dropdown) ----
        dropdown_label = ft.Text(state["style"], size=14, color="#CFCFCF")

        def _style_item(style):
            return ft.PopupMenuItem(
                content=ft.Text(style, size=14, color="#CFCFCF"),
                on_click=lambda e, s=style: on_style_changed_ui(s),
            )

        dropdown = ft.PopupMenuButton(
            content=ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Text("Dash Style:", size=14, color="#9A9A9A"),
                        dropdown_label,
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                width=190,
                height=44,
                border=ft.border.all(1, "#4A4A4A"),
                border_radius=6,
                bgcolor="#1A1A1A",
                padding=ft.padding.only(left=10, right=10),
                animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            ),
            items=[_style_item(s) for s in STYLES],
            bgcolor="#1E1E1E",
            menu_position=ft.PopupMenuPosition.UNDER,
            tooltip="",  # mouse gelince "Show menu" yazisini gizle
        )

        # ---- Macro Settings (tek ayar: wait4) ----
        def _round_btn(label, cb):
            btn = ft.Container(
                content=ft.Text(
                    label,
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color="#CFCFCF",
                ),
                width=30,
                height=30,
                border_radius=15,
                bgcolor="#1E1E1E",
                alignment=ft.alignment.center,
                ink=True,
                on_click=cb,
                animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
            )
            btn.on_hover = lambda e: (
                setattr(e.control, "bgcolor", "#2E2E2E" if e.data == "true" else "#1E1E1E"),
                e.control.update(),
            )
            return btn

        def make_wait_control(idx, style, label=None):
            def current_val():
                try:
                    return max(0, int(field.value))
                except (TypeError, ValueError):
                    return None

            def save():
                val = current_val()
                if val is not None:
                    lethal_wait_times[style][f"wait{idx}"] = val

            def on_change(e):
                save()

            def on_blur(e):
                val = current_val()
                if val is None:
                    val = lethal_wait_times[style][f"wait{idx}"]
                lethal_wait_times[style][f"wait{idx}"] = val
                field.value = str(val)
                field.update()

            def inc(e):
                cur = current_val()
                if cur is None:
                    cur = lethal_wait_times[style][f"wait{idx}"]
                field.value = str(cur + 1)
                save()
                field.update()

            def dec(e):
                cur = current_val()
                if cur is None:
                    cur = lethal_wait_times[style][f"wait{idx}"]
                field.value = str(max(0, cur - 1))
                save()
                field.update()

            field = ft.TextField(
                value=str(lethal_wait_times[style][f"wait{idx}"]),
                width=110,
                height=44,
                text_align=ft.TextAlign.CENTER,
                input_filter=ft.NumbersOnlyInputFilter(),  # sadece sayı girilebilir
                text_style=ft.TextStyle(color="#CFCFCF"),
                border_color="#4A4A4A",
                bgcolor="#1A1A1A",
                content_padding=ft.padding.only(top=14),
                on_change=on_change,   # yazarken otomatik kaydet
                on_blur=on_blur,       # alandan çıkınca normalize et
            )

            return ft.Column(
                controls=[
                    ft.Text(label or f"Wait Time {idx}", size=14, color="#9A9A9A"),
                    ft.Row(
                        controls=[field, _round_btn("-", dec), _round_btn("+", inc)],
                        spacing=8,
                    ),
                ],
                spacing=6,
            )

        def build_settings(style):
            # Her style'ın ayarları birbirinden bağımsız tutulur.
            # GUI'de "Wait Time 1" gorunur; deger style'a gore wait4/wait5/wait11
            # anahtarına yazılır.
            if style == "Dash Style 1":
                idx = 4
            elif style == "Dash Style 2":
                idx = 5
            else:
                idx = 11  # Dash Style 3

            return ft.Column(
                controls=[
                    ft.Text(
                        f"Macro Settings ({style})",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color="#BFBFBF",
                    ),
                    make_wait_control(idx, style, label="Wait Time 1"),
                ],
                spacing=16,
            )

        # ---- Preview: makronun adim adim aciklamasi ----
        # Her dash style icin ayri adim listesi. ("wait" turundeki adimlar
        # #26A69A renginde vurgulanir; hangi ayarin macroda ne anlama
        # geldigini kullaniciya gosterir.)
        PREVIEW_STEPS = {
            "Dash Style 1": [
                ("key", "Q"),
                ("key", "Space"),
                ("wait", "Wait 1"),
                ("key", "Flick 180"),
            ],
            "Dash Style 2": [
                ("key", "Q"),
                ("key", "Space"),
                ("wait", "Wait 1"),
                ("key", "Shift"),
            ],
            "Dash Style 3": [
                ("key", "Q"),
                ("key", "Space"),
                ("key", "Flick"),
                ("wait", "Wait 1"),
                ("key", "Flick"),
            ],
        }

        def build_preview(style):
            rows = []
            steps = PREVIEW_STEPS.get(style)
            if steps:
                for i, (kind, label) in enumerate(steps, start=1):
                    is_wait = kind == "wait"
                    rows.append(ft.Row(
                        controls=[
                            ft.Text(f"{i} - ", size=14, color="#9A9A9A"),
                            ft.Text(
                                label,
                                size=14,
                                color="#26A69A" if is_wait else "#CFCFCF",
                                weight=ft.FontWeight.W_600 if is_wait else ft.FontWeight.NORMAL,
                            ),
                        ],
                        spacing=0,
                    ))
            else:
                rows.append(ft.Text(
                    "No preview available for this style yet.",
                    size=13,
                    color="#6A6A6A",
                ))
            return ft.Column(
                controls=[
                    ft.Text("Preview", size=15, weight=ft.FontWeight.BOLD, color="#BFBFBF"),
                    *rows,
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            )

        preview_area = ft.Container(
            content=build_preview(state["style"]),
            margin=ft.margin.only(left=40),  # hafif saga alindi
        )

        settings_area = ft.Container(content=build_settings(state["style"]))

        enable_cb = ft.Checkbox(
            label="ON MACRO",
            value=state["enabled"],
            active_color="#26A69A",
            label_style=ft.TextStyle(color="#EAEAEA"),
            on_change=on_enable_changed,
        )

        lethal_ui = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        "Lethal",
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color="#EAEAEA",
                    ),
                    enable_cb,
                    ft.Row(
                        controls=[
                            # SOL: hotkey + dash style + settings (dikey akis;
                            # preview'in yuksekliginden etkilenmez)
                            ft.Column(
                                controls=[
                                    ft.Row(
                                        controls=[
                                            hotkey_box,
                                            dropdown,
                                        ],
                                        spacing=10,
                                    ),
                                    ft.Container(height=4),
                                    settings_area,
                                ],
                                spacing=16,
                                horizontal_alignment=ft.CrossAxisAlignment.START,
                            ),
                            # SAG: preview (dash style secicinin saginda,
                            # kendi yuksekliginde buyur, settings'i kaydirmaz)
                            preview_area,
                        ],
                        alignment=ft.MainAxisAlignment.START,
                        vertical_alignment=ft.CrossAxisAlignment.START,  # preview dash style kutusuyla ayni hizadan baslar
                        spacing=10,
                    ),
                ],
                spacing=16,
            ),
            expand=True,
            alignment=ft.alignment.top_center,
        )

        # Wait time ayarlari config'e kaydedilsin diye state'e baglanir.
        state["_wait_times"] = lethal_wait_times

        # Config Apply sonrasi Lethal UI'ini state'ten yenile.
        def _sync_lethal():
            enable_cb.value = state["enabled"]
            dropdown_label.value = state["style"]
            hotkey_btn_text.value = (state.get("hotkey") or "").upper()
            wt = state.get("_wait_times")
            if isinstance(wt, dict):
                lethal_wait_times.clear()
                lethal_wait_times.update(wt)
                state["_wait_times"] = lethal_wait_times  # ayni referans kalsin
            settings_area.content = build_settings(state["style"])
            preview_area.content = build_preview(state["style"])
            _safe_update(enable_cb)
            _safe_update(dropdown_label)
            _safe_update(hotkey_btn_text)
            _safe_update(settings_area)
            _safe_update(preview_area)

        ui_sync["lethal"] = _sync_lethal

        lethal_content._ui = lethal_ui
        return lethal_ui

    def twist_content():
        name_hint = "Twist"
        # Sekme her geçişte yeniden kurulmasın: aynı instance cache'ten döner.
        # (Yoksa checkbox OFF görünür ama eski hotkey hook'u çalışmaya devam eder!)
        if getattr(twist_content, "_ui", None) is not None:
            return twist_content._ui

        # ---- Twist sekmesi stateful içeriği ----
        state = {
            "enabled": False,
            "hotkey": "e",
            "style": "Dash Style 1",
            "capturing": False,
        }
        hud_registry[name_hint] = state  # HUD kaydi

        # Her Dash Style'ın kendine özel bekleme süreleri.
        # Style 1 -> wait1/2/3, Style 2 -> wait7/8/9 (wait4/5 Lethal'e ait!)
        STYLES = ("Dash Style 1", "Dash Style 2", "Dash Style 3")
        _TWIST_WAIT_KEYS = {
            "Dash Style 1": ("wait1", "wait2", "wait3"),
            "Dash Style 2": ("wait7", "wait8", "wait9"),
            "Dash Style 3": ("wait10",),  # tek bekleme suresi
        }
        style_wait_times = {
            s: {k: WAIT_TIMES.get(k, 0) for k in _TWIST_WAIT_KEYS[s]} for s in STYLES
        }
        _MODIFIERS = (
            "ctrl", "alt", "shift",
            "left ctrl", "right ctrl", "left alt", "right alt",
            "left shift", "right shift",
            "left windows", "right windows", "left cmd", "right cmd",
        )

        def _finish_capture(combo):
            state["capturing"] = False
            try:
                if combo in (None, "", "esc"):
                    # ESC iptal eder, eski hotkey kalır
                    hotkey_btn_text.value = state["hotkey"].upper()
                else:
                    state["hotkey"] = combo
                    hotkey_btn_text.value = combo.upper()  # ekranda büyük harf
                hotkey_box.update()
                refresh_hud()
            except Exception:
                pass  # UI kapatılmış olabilir

        def _on_key_global(event):
            # Uygulama boyunca TEK SEFER kurulan kalıcı dinleyici.
            # Dinamik add_hotkey/remove_hotkey yerine state'e bakılır -> bug yok.
            try:
                if event.event_type != "down":
                    return
                name = (event.name or "").lower()
                if not name:
                    return

                if state["capturing"]:
                    if name == "esc":
                        threading.Thread(target=_finish_capture, args=(None,), daemon=True).start()
                        return
                    if name in _MODIFIERS:
                        return  # modifier tek başına; kombinasyon beklenir
                    mods = [m for m in ("ctrl", "alt", "shift") if keyboard.is_pressed(m)]
                    combo = "+".join(mods + [name])
                    threading.Thread(target=_finish_capture, args=(combo,), daemon=True).start()
                    return

                style = state["style"]
                # Makrosu olan style'lar (Dash Style 3 makrosu eklenince buraya ekle)
                _TWIST_MAP = {
                    "Dash Style 1": twistdashstyle1,
                    "Dash Style 2": twistdashstyle2,
                    "Dash Style 3": twistdashstyle3,
                }
                if not state["enabled"] or style not in _TWIST_MAP:
                    return
                hk = state["hotkey"] or "e"

                parts = hk.split("+")
                need_mods, key = parts[:-1], parts[-1]
                if name != key:
                    return
                for m in need_mods:
                    if not keyboard.is_pressed(m):
                        return
                if not need_mods:
                    for m in ("ctrl", "alt", "shift"):
                        if keyboard.is_pressed(m):
                            return  # istenmeyen modifier basılı
                # Aktif Dash Style'ın bekleme sürelerini makroya uygula
                WAIT_TIMES.update(style_wait_times[style])
                # Roblox Check aciksa: yalnizca Roblox on plandayken calisir
                if roblox_check["enabled"] and not is_roblox_active():
                    return
                run_macro(_TWIST_MAP[style])
            except Exception:
                pass

        # Kalıcı dinleyicileri yalnızca 1 kez kur
        if not getattr(twist_content, "_listeners", False):
            keyboard.on_press(_on_key_global)
            twist_content._listeners = True

        def on_enable_changed(e):
            state["enabled"] = e.control.value
            refresh_hud()
            # Tetikleme, kalıcı dinleyicilerde state'e bakılarak yapılır.
            # Sadece Dash Style 1 seçiliyken tetiklenir; başka style seçilince
            # macro otomatik durur (checkbox durumu korunur).

        def on_style_changed_ui(style):
            # Style değişince: state güncellenir, bekleme süreleri o style'a
            # ait kendi değerleriyle yeniden kurulur (eski ayarlar gizlenir).
            state["style"] = style
            try:
                dropdown_label.value = style
                dropdown_label.update()
                settings_area.content = build_settings(style)
                settings_area.update()
                preview_area.content = build_preview(style)  # adim listesi de guncellenir
                preview_area.update()
            except Exception:
                pass  # UI kapatılmış olabilir

        # ---- Hotkey yakalama (klavye) ----
        # Yakalama, yukarıdaki kalıcı global dinleyiciler üzerinden yapılır.
        def start_capture(e):
            if state["capturing"]:
                # Tekrar tıklanırsa dinlemeyi iptal et
                threading.Thread(target=_finish_capture, args=(None,), daemon=True).start()
                return
            state["capturing"] = True
            hotkey_btn_text.value = "Press a key..."
            hotkey_box.update()

        hotkey_btn_text = ft.Text(
            state["hotkey"].upper(),  # ekranda büyük harf
            size=14,
            color="#CFCFCF",
        )

        hotkey_box = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text("Hotkey:", size=14, color="#9A9A9A"),
                    hotkey_btn_text,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            width=180,
            height=44,
            border=ft.border.all(1, "#4A4A4A"),
            border_radius=6,
            bgcolor="#1A1A1A",
            on_click=start_capture,
            ink=True,
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        )
        hotkey_box.on_hover = lambda e: (
            setattr(e.control, "border", ft.border.all(1, "#7A7A7A")),
            e.control.update(),
        )

        # ---- Dash Style seçici (custom dropdown) ----
        # ft.Dropdown'un tıklayınca açılıp kapanmama bug'ı yerine güvenilir
        # çalışan PopupMenuButton kullanılır.
        dropdown_label = ft.Text(state["style"], size=14, color="#CFCFCF")

        def _style_item(style):
            return ft.PopupMenuItem(
                content=ft.Text(style, size=14, color="#CFCFCF"),
                on_click=lambda e, s=style: on_style_changed_ui(s),
            )

        dropdown = ft.PopupMenuButton(
            content=ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Text("Dash Style:", size=14, color="#9A9A9A"),
                        dropdown_label,
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                width=190,
                height=44,
                border=ft.border.all(1, "#4A4A4A"),
                border_radius=6,
                bgcolor="#1A1A1A",
                padding=ft.padding.only(left=10, right=10),
                animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            ),
            items=[_style_item(s) for s in STYLES],
            bgcolor="#1E1E1E",
            menu_position=ft.PopupMenuPosition.UNDER,
            tooltip="",  # mouse gelince "Show menu" yazisini gizle
        )

        # ---- Macro Settings (bekleme süreleri) ----
        def _round_btn(label, cb):
            btn = ft.Container(
                content=ft.Text(
                    label,
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color="#CFCFCF",
                ),
                width=30,
                height=30,
                border_radius=15,
                bgcolor="#1E1E1E",
                alignment=ft.alignment.center,
                ink=True,
                on_click=cb,
                animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
            )
            btn.on_hover = lambda e: (
                setattr(e.control, "bgcolor", "#2E2E2E" if e.data == "true" else "#1E1E1E"),
                e.control.update(),
            )
            return btn

        def make_wait_control(idx, style, key=None, label=None):
            # key verilmezse wait{idx} kullanılır; label verilmezse "Wait Time {idx}"
            wkey = key or f"wait{idx}"

            def current_val():
                """Alandaki değeri oku; boş/geçersiz yazımda None döner."""
                try:
                    return max(0, int(field.value))
                except (TypeError, ValueError):
                    return None

            def save():
                """Geçerli değeri BU style'ın kendi ayarına yazar."""
                val = current_val()
                if val is not None:
                    style_wait_times[style][wkey] = val

            def on_change(e):
                # Yazarken otomatik kaydet (boş/geçersiz yazımda dokunma)
                save()

            def on_blur(e):
                # Alandan çıkınca değeri normalize et ve kaydet
                val = current_val()
                if val is None:
                    val = style_wait_times[style][wkey]
                style_wait_times[style][wkey] = val
                field.value = str(val)
                field.update()

            def inc(e):
                cur = current_val()
                if cur is None:
                    cur = style_wait_times[style][wkey]
                field.value = str(cur + 1)
                save()
                field.update()

            def dec(e):
                cur = current_val()
                if cur is None:
                    cur = style_wait_times[style][wkey]
                field.value = str(max(0, cur - 1))
                save()
                field.update()

            field = ft.TextField(
                value=str(style_wait_times[style][wkey]),
                width=110,
                height=44,
                text_align=ft.TextAlign.CENTER,
                input_filter=ft.NumbersOnlyInputFilter(),  # sadece sayı girilebilir
                text_style=ft.TextStyle(color="#CFCFCF"),
                border_color="#4A4A4A",
                bgcolor="#1A1A1A",
                content_padding=ft.padding.only(top=14),
                on_change=on_change,   # yazarken otomatik kaydet
                on_blur=on_blur,       # alandan çıkınca normalize et
            )

            return ft.Column(
                controls=[
                    ft.Text(f"Wait Time {idx}", size=14, color="#9A9A9A"),
                    ft.Row(
                        controls=[field, _round_btn("-", dec), _round_btn("+", inc)],
                        spacing=8,
                    ),
                ],
                spacing=6,
            )

        def build_settings(style):
            # Her style'ın ayarları birbirinden bağımsız tutulur.
            # Style 1 -> wait1/2/3, Style 2 -> wait7/8/9, Style 3 -> wait10 (tek).
            keys = _TWIST_WAIT_KEYS.get(style, ())
            if style not in ("Dash Style 1", "Dash Style 2", "Dash Style 3"):
                return ft.Column(controls=[], spacing=16)

            return ft.Column(
                controls=[
                    ft.Text(
                        f"Macro Settings ({style})",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color="#BFBFBF",
                    ),
                    # GUI'de hepsi "Wait Time 1/2/3..." görünür; yazdıkları anahtar
                    # seçili style'a göre değişir. Style 3'te tek kontrol olur.
                    *[make_wait_control(i + 1, style, key=k, label=f"Wait Time {i + 1}")
                      for i, k in enumerate(keys)],
                ],
                spacing=16,
            )

        # ---- Preview: makronun adim adim aciklamasi ----
        # Her dash style icin ayri adim listesi. ("wait" turundeki adimlar
        # #26A69A renginde vurgulanir.)
        PREVIEW_STEPS = {
            "Dash Style 1": [
                ("key", "Q"),
                ("wait", "Wait 1"),
                ("key", "Flick"),
                ("wait", "Wait 2"),
                ("key", "Flick"),
                ("wait", "Wait 3"),
                ("key", "Flick"),
            ],
            "Dash Style 2": [
                ("key", "Q"),
                ("wait", "Wait 1"),
                ("key", "Flick"),
                ("wait", "Wait 2"),
                ("key", "Flick"),
                ("wait", "Wait 3"),
                ("key", "Flick"),
            ],
            "Dash Style 3": [
                ("key", "Q"),
                ("key", "Flick"),
                ("wait", "Wait 1"),
                ("key", "Flick"),
            ],
        }

        def build_preview(style):
            rows = []
            steps = PREVIEW_STEPS.get(style)
            if steps:
                for i, (kind, label) in enumerate(steps, start=1):
                    is_wait = kind == "wait"
                    rows.append(ft.Row(
                        controls=[
                            ft.Text(f"{i} - ", size=14, color="#9A9A9A"),
                            ft.Text(
                                label,
                                size=14,
                                color="#26A69A" if is_wait else "#CFCFCF",
                                weight=ft.FontWeight.W_600 if is_wait else ft.FontWeight.NORMAL,
                            ),
                        ],
                        spacing=0,
                    ))
            else:
                rows.append(ft.Text(
                    "No preview available for this style yet.",
                    size=13,
                    color="#6A6A6A",
                ))
            return ft.Column(
                controls=[
                    ft.Text("Preview", size=15, weight=ft.FontWeight.BOLD, color="#BFBFBF"),
                    *rows,
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            )

        preview_area = ft.Container(
            content=build_preview(state["style"]),
            margin=ft.margin.only(left=40),  # hafif saga alindi
        )

        settings_area = ft.Container(content=build_settings(state["style"]))

        enable_cb = ft.Checkbox(
            label="ON MACRO",
            value=state["enabled"],
            active_color="#26A69A",
            label_style=ft.TextStyle(color="#EAEAEA"),
            on_change=on_enable_changed,
        )

        twist_ui = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        "Twist",
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color="#EAEAEA",
                    ),
                    enable_cb,
                    ft.Row(
                        controls=[
                            # SOL: hotkey + dash style + settings (dikey akis;
                            # preview'in yuksekliginden etkilenmez)
                            ft.Column(
                                controls=[
                                    ft.Row(
                                        controls=[
                                            hotkey_box,
                                            dropdown,
                                        ],
                                        spacing=10,
                                    ),
                                    ft.Container(height=4),
                                    settings_area,
                                ],
                                spacing=16,
                                horizontal_alignment=ft.CrossAxisAlignment.START,
                            ),
                            # SAG: preview (dash style secicinin saginda,
                            # settings'i kaydirmaz)
                            preview_area,
                        ],
                        alignment=ft.MainAxisAlignment.START,
                        vertical_alignment=ft.CrossAxisAlignment.START,  # preview dash style kutusuyla ayni hizadan baslar
                        spacing=10,
                    ),
                ],
                spacing=16,
            ),
            expand=True,
            alignment=ft.alignment.top_center,
        )

        # Wait time ayarlari config'e kaydedilsin diye state'e baglanir.
        state["_wait_times"] = style_wait_times

        # Config Apply sonrasi Twist UI'ini state'ten yenile.
        def _sync_twist():
            enable_cb.value = state["enabled"]
            dropdown_label.value = state["style"]
            hotkey_btn_text.value = (state.get("hotkey") or "").upper()
            wt = state.get("_wait_times")
            if isinstance(wt, dict):
                style_wait_times.clear()
                style_wait_times.update(wt)
                state["_wait_times"] = style_wait_times  # ayni referans kalsin
            settings_area.content = build_settings(state["style"])
            preview_area.content = build_preview(state["style"])
            _safe_update(enable_cb)
            _safe_update(dropdown_label)
            _safe_update(hotkey_btn_text)
            _safe_update(settings_area)
            _safe_update(preview_area)

        ui_sync["twist"] = _sync_twist

        twist_content._ui = twist_ui
        return twist_ui

    def backdash_content():
        # Basligin altinda 4 alt-sekme: "Backdash + 1..4". Her birinin kendi
        # ON MACRO, Auto Activate (On/Off) ve hotkey'i vardir. Macro
        # icerikleri/ayarari kullanici makrolari verince eklenecek.
        if getattr(backdash_content, "_ui", None) is not None:
            return backdash_content._ui

        SUBS = ["Backdash + 1", "Backdash + 2", "Backdash + 3", "Backdash + 4"]
        active = {"name": SUBS[0]}

        # Auto Activate On/Off -> hangi makro calisir ve hangi wait anahtarlari
        # kullanilir (GUI'de "Wait Time 1" / "Wait Time 2" olarak gorunur).
        BACKDASH_WAIT_KEYS = {
            "Backdash + 1": (("wait12", "wait13"), ("wait20", "wait21")),
            "Backdash + 2": (("wait14", "wait15"), ("wait22", "wait23")),
            "Backdash + 3": (("wait16", "wait17"), ("wait24", "wait25")),
            "Backdash + 4": (("wait18", "wait19"), ("wait26", "wait27")),
        }
        BACKDASH_NUMS = {
            "Backdash + 1": "1", "Backdash + 2": "2",
            "Backdash + 3": "3", "Backdash + 4": "4",
        }

        # Varsayilan hotkey'ler: sirayla z, x, c, v
        DEFAULT_HOTKEYS = {
            "Backdash + 1": "z", "Backdash + 2": "x",
            "Backdash + 3": "c", "Backdash + 4": "v",
        }

        # Her alt sekmenin kendi state'i (config'e otomatik kaydedilir).
        sub_states = {}
        for name in SUBS:
            auto_keys, off_keys = BACKDASH_WAIT_KEYS[name]
            st = {
                "enabled": False,
                "hotkey": DEFAULT_HOTKEYS[name],
                "auto_activate": True,
                "capturing": False,
                "_wait_times": {k: WAIT_TIMES.get(k, 10) for k in auto_keys + off_keys},
            }
            hud_registry[name] = st
            sub_states[name] = st

        # Hotkey yakalamasini BASLATAN alt-sekme (sekme degisse bile dogru
        # sekmenin state'ine yazilsin).
        capture_owner = {"name": None}

        def _ensure_wait_keys(name):
            """Alt-sekmenin _wait_times'i Auto On/Off anahtarlarinin TAMAMINI
            icersin (config'ten eksik dict gelirse KeyError olmasin)."""
            st = sub_states[name]
            wt = st.get("_wait_times")
            if not isinstance(wt, dict):
                wt = {}
                st["_wait_times"] = wt
            auto_keys, off_keys = BACKDASH_WAIT_KEYS[name]
            for k in auto_keys + off_keys:
                try:
                    val = max(0, int(wt[k]))
                except (KeyError, TypeError, ValueError):
                    val = max(0, int(WAIT_TIMES.get(k, 10)))
                wt[k] = val
            return wt

        def _push_wait_times(name):
            """Alt-sekmenin GUI wait degerlerini makrolarin okudugu WAIT_TIMES'a
            aktarir. (Koskoyu burada kur; yoksa GUI degerleri makroya ulasmaz.)"""
            wt = _ensure_wait_keys(name)
            WAIT_TIMES.update(
                {k: v for k, v in wt.items()
                 if isinstance(k, str) and k.startswith("wait")}
            )
            return wt

        for _n in SUBS:
            _push_wait_times(_n)  # baslangicta WAIT_TIMES guncel olsun

        _MODIFIERS = (
            "ctrl", "alt", "shift",
            "left ctrl", "right ctrl", "left alt", "right alt",
            "left shift", "right shift",
            "left windows", "right windows", "left cmd", "right cmd",
        )

        def _finish_capture(combo):
            # Yakalamayi BASLATAN alt-sekme kullanilir (aktif sekme degismis olabilir).
            owner = capture_owner["name"] or active["name"]
            capture_owner["name"] = None
            st = sub_states[owner]
            st["capturing"] = False
            try:
                if combo in (None, "", "esc"):
                    # ESC iptal eder, eski hotkey kalir
                    label = (st["hotkey"] or "").upper()
                else:
                    st["hotkey"] = combo
                    label = combo.upper()  # ekranda buyuk harf
                if owner == active["name"]:
                    hotkey_btn_text.value = label
                    hotkey_box.update()
                refresh_hud()  # overlay'e yeni hotkey'i hemen bildir
            except Exception:
                pass  # UI kapatilmis olabilir

        def _on_backdash_key_global(event):
            # Uygulama boyunca TEK SEFER kurulan kalic dinleyici.
            try:
                if event.event_type != "down":
                    return
                name = (event.name or "").lower()
                if not name:
                    return

                cap = capture_owner["name"]
                if cap and sub_states[cap]["capturing"]:
                    if name == "esc":
                        threading.Thread(target=_finish_capture, args=(None,), daemon=True).start()
                        return
                    if name in _MODIFIERS:
                        return  # modifier tek basina; kombinasyon beklenir
                    mods = [m for m in ("ctrl", "alt", "shift") if keyboard.is_pressed(m)]
                    combo = "+".join(mods + [name])
                    threading.Thread(target=_finish_capture, args=(combo,), daemon=True).start()
                    return

                # Tum alt sekmeler kontrol edilir; eslesen her makro tetiklenir.
                # (Auto Activate: On -> backdashN, Off -> backdashNstyleoff.)
                for sub in SUBS:
                    s = sub_states[sub]
                    if not s["enabled"]:
                        continue
                    hk = s["hotkey"] or "s"
                    parts = hk.split("+")
                    need_mods, key = parts[:-1], parts[-1]
                    if name != key:
                        continue
                    ok = all(keyboard.is_pressed(m) for m in need_mods)
                    if ok:
                        for m in ("ctrl", "alt", "shift"):
                            if m not in need_mods and keyboard.is_pressed(m):
                                ok = False  # istenmeyen modifier basili
                                break
                    if ok and roblox_check["enabled"] and not is_roblox_active():
                        continue  # Roblox Check acik: yalnizca Roblox on planda
                    if ok:
                        # GUI'deki wait ayarlari makrolarin okudugu WAIT_TIMES'a
                        # aktarilir (koskoyu burada kur; yoksa GUI degerleri
                        # makroya hic ulasmaz).
                        _push_wait_times(sub)
                        macros = BACKDASH_MACROS_ON if s["auto_activate"] else BACKDASH_MACROS_OFF
                        run_macro(macros[sub])
            except Exception:
                pass

        # Kalici dinleyici yalnizca 1 kez kurulur
        if not getattr(backdash_content, "_listeners", False):
            keyboard.on_press(_on_backdash_key_global)
            backdash_content._listeners = True

        def on_enable_changed(e):
            sub_states[active["name"]]["enabled"] = e.control.value
            refresh_hud()

        # ---- Hotkey yakalama (aktif alt-sekme icin) ----
        def start_capture(e):
            name = active["name"]
            st = sub_states[name]
            if st["capturing"]:
                # Tekrar tiklanirsa dinlemeyi iptal et
                threading.Thread(target=_finish_capture, args=(None,), daemon=True).start()
                return
            capture_owner["name"] = name  # yakalama bu alt-sekmeye ait
            st["capturing"] = True
            hotkey_btn_text.value = "Press a key..."
            hotkey_box.update()
            refresh_hud()  # capturing durumu HUD listesine yansisin

        hotkey_btn_text = ft.Text(
            sub_states[active["name"]]["hotkey"].upper(),  # ekranda buyuk harf
            size=14,
            color="#CFCFCF",
        )

        hotkey_box = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text("Hotkey:", size=14, color="#9A9A9A"),
                    hotkey_btn_text,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            width=180,
            height=44,
            border=ft.border.all(1, "#4A4A4A"),
            border_radius=6,
            bgcolor="#1A1A1A",
            on_click=start_capture,
            ink=True,
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        )
        hotkey_box.on_hover = lambda e: (
            setattr(e.control, "border", ft.border.all(1, "#7A7A7A")),
            e.control.update(),
        )

        # ---- Auto Activate secici (dash style secici gibi) ----
        auto_label = ft.Text("On", size=14, color="#CFCFCF")

        def _set_auto(val):
            sub_states[active["name"]]["auto_activate"] = val
            auto_label.value = "On" if val else "Off"
            # Auto Activate degisince hem wait anahtarlari hem preview adimlari
            # degisir -> ikisi de yeniden kurulur.
            settings_area.content = _build_settings()
            preview_area.content = _build_preview()
            _safe_update(auto_label)
            _safe_update(settings_area)
            _safe_update(preview_area)

        auto_popup = ft.PopupMenuButton(
            content=ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Text("Auto Activate:", size=14, color="#9A9A9A"),
                        auto_label,
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                width=190,
                height=44,
                border=ft.border.all(1, "#4A4A4A"),
                border_radius=6,
                bgcolor="#1A1A1A",
                padding=ft.padding.only(left=10, right=10),
                animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            ),
            items=[
                ft.PopupMenuItem(
                    content=ft.Text("On", size=14, color="#CFCFCF"),
                    on_click=lambda e: _set_auto(True),
                ),
                ft.PopupMenuItem(
                    content=ft.Text("Off", size=14, color="#CFCFCF"),
                    on_click=lambda e: _set_auto(False),
                ),
            ],
            bgcolor="#1E1E1E",
            menu_position=ft.PopupMenuPosition.UNDER,
            tooltip="",
        )

        # ---- Macro Settings (Wait Time 1/2; Auto Activate'a gore anahtarlar) ----
        def _round_btn(label, cb):
            btn = ft.Container(
                content=ft.Text(
                    label,
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color="#CFCFCF",
                ),
                width=30,
                height=30,
                border_radius=15,
                bgcolor="#1E1E1E",
                alignment=ft.alignment.center,
                ink=True,
                on_click=cb,
                animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
            )
            btn.on_hover = lambda e: (
                setattr(e.control, "bgcolor", "#2E2E2E" if e.data == "true" else "#1E1E1E"),
                e.control.update(),
            )
            return btn

        def make_wait_control(wkey, label):
            def _wts():
                # Aktif alt-sekmenin wait dict'i HER SEFERINDE taze okunur;
                # alt-sekme/config apply sonrasi eski referansa yazilmasin.
                return sub_states[active["name"]].get("_wait_times", {})

            def current_val():
                try:
                    return max(0, int(field.value))
                except (TypeError, ValueError):
                    return None

            def save():
                val = current_val()
                if val is None:
                    return
                wts = _wts()
                if wkey in wts:  # alt-sekme degistiyse eski alan yazmasin
                    wts[wkey] = val

            def on_change(e):
                save()

            def on_blur(e):
                wts = _wts()
                val = current_val()
                if val is None:
                    val = wts.get(wkey, 10)
                if wkey in wts:
                    wts[wkey] = val
                field.value = str(val)
                try:
                    field.update()  # alan sayfadan koparilmissa hata verme
                except Exception:
                    pass

            def inc(e):
                cur = current_val()
                if cur is None:
                    cur = _wts().get(wkey, 10)
                field.value = str(cur + 1)
                save()
                field.update()

            def dec(e):
                cur = current_val()
                if cur is None:
                    cur = _wts().get(wkey, 10)
                field.value = str(max(0, cur - 1))
                save()
                field.update()

            field = ft.TextField(
                value=str(_wts().get(wkey, WAIT_TIMES.get(wkey, 10))),
                width=110,
                height=44,
                text_align=ft.TextAlign.CENTER,
                input_filter=ft.NumbersOnlyInputFilter(),  # sadece sayi girilebilir
                text_style=ft.TextStyle(color="#CFCFCF"),
                border_color="#4A4A4A",
                bgcolor="#1A1A1A",
                content_padding=ft.padding.only(top=14),
                on_change=on_change,   # yazarken otomatik kaydet
                on_blur=on_blur,       # alandan cikinca normalize et
            )

            return ft.Column(
                controls=[
                    ft.Text(label, size=14, color="#9A9A9A"),
                    ft.Row(
                        controls=[field, _round_btn("-", dec), _round_btn("+", inc)],
                        spacing=8,
                    ),
                ],
                spacing=6,
            )

        def _build_settings():
            st = sub_states[active["name"]]
            auto_keys, off_keys = BACKDASH_WAIT_KEYS[active["name"]]
            # Eksik anahtar (ornek: config'ten kismi dict geldi) varsa tamamla.
            _ensure_wait_keys(active["name"])
            keys = auto_keys if st["auto_activate"] else off_keys
            return ft.Column(
                controls=[
                    ft.Text(
                        "Macro Settings",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color="#BFBFBF",
                    ),
                    make_wait_control(keys[0], "Wait Time 1"),
                    make_wait_control(keys[1], "Wait Time 2"),
                ],
                spacing=16,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            )

        settings_area = ft.Container(content=_build_settings())

        # ---- Preview: adim adim aciklama (Wait'ler #26A69A) ----
        def _build_preview():
            st = sub_states[active["name"]]
            num = BACKDASH_NUMS[active["name"]]
            if st["auto_activate"]:
                steps = [
                    ("key", "S"),
                    ("wait", "Wait 1"),
                    ("key", num),
                    ("wait", "Wait 2"),
                    ("key", "Q"),
                ]
            else:
                steps = [
                    ("key", num),
                    ("key", "S"),
                    ("wait", "Wait 1"),
                    ("key", "Click"),
                    ("wait", "Wait 2"),
                    ("key", "Q"),
                    ("key", num),
                ]
            rows = []
            for i, (kind, label) in enumerate(steps, start=1):
                is_wait = kind == "wait"
                rows.append(ft.Row(
                    controls=[
                        ft.Text(f"{i} - ", size=14, color="#9A9A9A"),
                        ft.Text(
                            label,
                            size=14,
                            color="#26A69A" if is_wait else "#CFCFCF",
                            weight=ft.FontWeight.W_600 if is_wait else ft.FontWeight.NORMAL,
                        ),
                    ],
                    spacing=0,
                ))
            return ft.Column(
                controls=[
                    ft.Text("Preview", size=15, weight=ft.FontWeight.BOLD, color="#BFBFBF"),
                    *rows,
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            )

        preview_area = ft.Container(
            content=_build_preview(),
            margin=ft.margin.only(left=40),  # hafif saga alindi
        )

        # ---- Alt-sekme butonlari (basligin hemen altinda yan yana) ----
        def _refresh_active_ui():
            st = sub_states[active["name"]]
            enable_cb.value = st["enabled"]
            hotkey_btn_text.value = (st["hotkey"] or "s").upper()
            auto_label.value = "On" if st["auto_activate"] else "Off"
            # Config Apply yeni dict getirmis olabilir: eksik anahtarlari
            # tamamla ve TUM alt-sekmenlerin degerlerini WAIT_TIMES'a aktar
            # (makrolar bu dict'i okur).
            for _n in SUBS:
                _push_wait_times(_n)
            settings_area.content = _build_settings()
            preview_area.content = _build_preview()
            _safe_update(enable_cb)
            _safe_update(hotkey_btn_text)
            _safe_update(auto_label)
            _safe_update(settings_area)
            _safe_update(preview_area)

        def _select_sub(name):
            # Bekleyen hotkey yakalamasi yeni sekmenin hotkey'ini ezmesin.
            for _n, _s in sub_states.items():
                if _n != name and _s.get("capturing"):
                    _s["capturing"] = False
            if capture_owner["name"] not in (None, name):
                capture_owner["name"] = None
            active["name"] = name
            _refresh_active_ui()
            for b in sub_buttons:
                is_active = b.data == name
                b.bgcolor = "#1E1E1E" if is_active else None
                b.content.color = "#FFFFFF" if is_active else "#8A8A9A"
                b.content.weight = ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL
                _safe_update(b)

        def _make_sub_btn(name):
            is_active = name == active["name"]
            btn = ft.Container(
                data=name,
                bgcolor="#1E1E1E" if is_active else None,
                padding=ft.padding.only(left=12, right=12, top=8, bottom=8),
                border_radius=6,
                ink=True,
                animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                on_click=lambda e, n=name: _select_sub(n),
                content=ft.Text(
                    name,
                    size=13,
                    color="#FFFFFF" if is_active else "#8A8A9A",
                    weight=ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL,
                ),
            )
            btn.on_hover = lambda e, b=btn: (
                setattr(b, "bgcolor",
                        "#1E1E1E" if b.data == active["name"] else
                        ("#1A1A1A" if e.data == "true" else None)),
                _safe_update(b),
            )
            return btn

        sub_buttons = [_make_sub_btn(n) for n in SUBS]

        enable_cb = ft.Checkbox(
            label="ON MACRO",
            value=sub_states[active["name"]]["enabled"],
            active_color="#26A69A",
            label_style=ft.TextStyle(color="#EAEAEA"),
            on_change=on_enable_changed,
        )

        backdash_ui = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        "Backdash Cancel",
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color="#EAEAEA",
                    ),
                    ft.Row(controls=sub_buttons, spacing=8),  # basligin hemen altinda yan yana
                    enable_cb,
                    ft.Row(
                        controls=[
                            # SOL: hotkey + auto activate + settings (dikey akis)
                            ft.Column(
                                controls=[
                                    ft.Row(
                                        controls=[hotkey_box, auto_popup],
                                        spacing=10,
                                    ),
                                    ft.Container(height=4),
                                    settings_area,
                                ],
                                spacing=16,
                                horizontal_alignment=ft.CrossAxisAlignment.START,
                            ),
                            # SAG: preview (auto activate kutusuyla ayni hizadan baslar)
                            preview_area,
                        ],
                        alignment=ft.MainAxisAlignment.START,
                        vertical_alignment=ft.CrossAxisAlignment.START,  # ustten hizali: preview title = auto activate satiri
                        spacing=10,
                    ),
                ],
                spacing=16,
            ),
            expand=True,
            alignment=ft.alignment.top_left,
        )

        _refresh_active_ui()

        # Config Apply sonrasi aktif alt-sekmenin UI'ini state'ten yenile.
        def _sync_backdash():
            # Apply tum alt-sekmenlerin wait degerlerini degistirmis olabilir.
            for _n in SUBS:
                _push_wait_times(_n)
            _refresh_active_ui()

        ui_sync["backdash"] = _sync_backdash

        backdash_content._ui = backdash_ui
        return backdash_ui

            # ------------------- İÇERİK ALANI -------------------

    # ================== CONFIG TAB (Save / Apply / Replace) ==================
    # Tum durum (acik macro'lar, dash style'lar, overlay, roblox check,
    # hassasiyet, overlay konumu) tek dict olarak configs/*.json icine kaydedilir.
    # Not: "pos" hud_state.json'dan gelir (overlay sürüklemesi).

    def _snack(msg):
        try:
            page.show_snack_bar(ft.SnackBar(ft.Text(msg)))
        except Exception:
            page.snack_bar = ft.SnackBar(ft.Text(msg))
            page.snack_bar.open = True
            page.update()

    def _open_dialog(d):
        if hasattr(page, "open"):
            page.open(d)
        else:
            d.open = True
            page.update()

    def _close_dialog(d):
        if hasattr(page, "close"):
            page.close(d)
        else:
            d.open = False
            page.update()

    def _confirm_dialog(title, message, confirm_text, on_confirm):
        # Ortak onay penceresi: koyu tema, okunur yesil buton.
        def _do(e):
            _close_dialog(dlg)
            try:
                on_confirm()
            except Exception as ex:
                _snack(f"Error: {ex}")

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#1E1E1E",
            title=ft.Text(title, color="#EAEAEA", weight=ft.FontWeight.W_600),
            content=ft.Text(message, color="#B0B0B0"),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e2: _close_dialog(dlg),
                              style=ft.ButtonStyle(color="#9A9A9A")),
                ft.ElevatedButton(confirm_text, bgcolor="#26A69A", color="#0D0D0A",
                                  on_click=_do),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        _open_dialog(dlg)

    def _warn_dialog(title, message):
        def _ok(e):
            _close_dialog(dlg)

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#1E1E1E",
            title=ft.Text(title, color="#EAEAEA", weight=ft.FontWeight.W_600),
            content=ft.Text(message, color="#B0B0B0"),
            actions=[
                ft.ElevatedButton("OK", bgcolor="#26A69A", color="#0D0D0A", on_click=_ok),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        _open_dialog(dlg)

    def gather_state():
        macros = []
        for n in sorted(hud_registry):
            s = {k: v for k, v in dict(hud_registry[n]).items() if k != "capturing"}
            s["name"] = n
            macros.append(s)
        pos = None
        try:
            with open(_HUD_STATE_PATH, encoding="utf-8") as f:
                pos = json.load(f).get("pos")
        except Exception:
            pass
        sens_field = getattr(general_content, "_sens_field", None)
        roblox_sensitivity = sens_field.value if sens_field is not None else "0.4"
        return {
            "macros": macros,
            "overlay_enabled": overlay_state["enabled"],
            "overlay_locked": overlay_state["locked"],
            "roblox_check": roblox_check["enabled"],
            "roblox_sensitivity": roblox_sensitivity,
            "hud_pos": pos,
        }

    def apply_state(cfg):
        for m in cfg.get("macros", []):
            n = m.get("name")
            if n in hud_registry:
                for k, v in m.items():
                    if k not in ("name", "capturing"):
                        hud_registry[n][k] = v
        overlay_state["enabled"] = bool(cfg.get("overlay_enabled", False))
        overlay_state["locked"] = bool(cfg.get("overlay_locked", True))
        roblox_check["enabled"] = bool(cfg.get("roblox_check", False))
        pos = cfg.get("hud_pos")
        if pos:
            try:
                with open(_HUD_STATE_PATH, encoding="utf-8") as f:
                    cur = json.load(f)
            except Exception:
                cur = {}
            cur["pos"] = {"x": int(pos.get("x", 0)), "y": int(pos.get("y", 0))}
            with open(_HUD_STATE_PATH, "w", encoding="utf-8") as f:
                json.dump(cur, f)
        sens_field = getattr(general_content, "_sens_field", None)
        rs = str(cfg.get("roblox_sensitivity", sens_field.value if sens_field is not None else "0.4"))
        roblox_sensitivity_calculator(rs)
        if sens_field is not None:
            sens_field.value = rs
            # Sens kutusu General sekmesindedir; baska sekmedeyken update etmek
            # "control must be added to page" hatasi verir -> guard'li update.
            if sens_field.page is not None:
                try:
                    sens_field.update()
                except Exception:
                    pass
        _write_hud_state()
        # Overlay acik/kapali durumuna gore harici overlay process yonet.
        if overlay_state["enabled"]:
            _start_hud_process()
        else:
            _stop_hud_process()
        # Tum sekmelerin UI'ini yeni state'ten yenile (checkbox, dash style,
        # hotkey, wait time alanlari artik config'deki degerleri gosterir).
        for fn in list(ui_sync.values()):
            try:
                fn()
            except Exception:
                pass
        refresh_hud()
        _snack("Config applied")

    def config_content():
        if getattr(config_content, "_ui", None) is not None:
            return config_content._ui

        name_field = ft.TextField(label="Config Name", hint_text="e.g. lethal_roblox", width=260)

        def _clear_hint(e):
            # Kutuya tiklaninca 'e.g. lethal_roblox' ipucunu kaldir.
            if name_field.hint_text:
                name_field.hint_text = ""
                name_field.update()

        name_field.on_focus = _clear_hint
        # ---- Saved Configs secici (PopupMenuButton) ----
        # ft.Dropdown'un tiklayinca acilip kapanmama bug'i yerine, dash style
        # secicideki gibi guvenilir PopupMenuButton kullanilir.
        # Secim widget'tan DEGIL, _sel["name"] degiskeninden okunur; silinen
        # config boylece bir daha "secili" gibi gorunmez (bug 1'in fix'i).
        _sel = {"name": None}
        _configs = {"names": []}

        selector_label = ft.Text("No configs", size=14, color="#7A7A7A")

        selector_box = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text("Config:", size=14, color="#9A9A9A"),
                    selector_label,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            width=240,
            height=44,
            border=ft.border.all(1, "#4A4A4A"),
            border_radius=6,
            bgcolor="#1A1A1A",
            padding=ft.padding.only(left=10, right=10),
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        )
        selector_box.on_hover = lambda e: (
            setattr(e.control, "border", ft.border.all(1, "#7A7A7A" if e.data == "true" else "#4A4A4A")),
            _safe_update(e.control),
        )

        # ---- Config Listbox (gostergenin altinda her zaman gorunur) ----
        # Popup yerine sabit listbox: tikla-sec otomatik. ft.ListView +
        # ScrollMode.ALWAYS -> kaydirma cubugu her zaman gorunur ve fare ile
        # suruklenebilir (bug'siz, Flutter'in stabil scrollbar'i).
        config_list = ft.Column(
            controls=[],
            spacing=4,
            scroll=ft.ScrollMode.ALWAYS,  # kaydirma cubugu her zaman gorunur
            expand=True,
        )

        config_list_box = ft.Container(
            content=config_list,
            width=240,
            height=200,
            margin=ft.margin.only(top=6),
            padding=ft.padding.all(6),
            bgcolor="#1A1A1A",
            border=ft.border.all(1, "#4A4A4A"),
            border_radius=6,
        )

        def _pick_config(name):
            _sel["name"] = name
            refresh_dropdown()

        def _config_item(n):
            is_active = n == _sel["name"]
            item = ft.Container(
                data=is_active,
                content=ft.Row(
                    controls=[
                        ft.Icon("check" if is_active else "description", size=14,
                                color="#26A69A" if is_active else "#6A6A6A"),
                        ft.Text(n, size=13, color="#CFCFCF" if is_active else "#9A9A9A"),
                    ],
                    spacing=8,
                ),
                width=228,
                height=34,
                padding=ft.padding.only(left=10),
                border_radius=4,
                bgcolor="#232323" if is_active else None,
                ink=True,
                animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
                on_click=lambda e, s=n: _pick_config(s),
            )
            item.on_hover = lambda e, c=item: (
                setattr(c, "bgcolor", "#2E2E2E" if e.data == "true" else ("#232323" if c.data else None)),
                _safe_update(c),
            )
            return item

        def refresh_dropdown():
            _configs["names"] = config_manager.list_configs()
            # Secili config listede yoksa (silinmis/refresh edilmisse) secimi
            # tamamen temizle -> listbox artik eski ismi gostermesin.
            if _sel["name"] not in _configs["names"]:
                _sel["name"] = None
            if _sel["name"]:
                selector_label.value = _sel["name"]
                selector_label.color = "#CFCFCF"
            elif _configs["names"]:
                selector_label.value = "Select a config..."
                selector_label.color = "#7A7A7A"
            else:
                selector_label.value = "No configs"
                selector_label.color = "#7A7A7A"
            config_list.controls = [_config_item(n) for n in _configs["names"]]
            _safe_update(selector_label)
            _safe_update(config_list)

        refresh_dropdown()


        def _open_save_dialog(e):
            name = (name_field.value or "").strip()
            if not name:
                _snack("Please enter a config name")
                return
            # Ayni isimle tekrar kayit engellenir.
            if config_manager.config_exists(name):
                _warn_dialog("Config already exists",
                             f"A config named '{name}' already exists.\n"
                             "Please choose a different name.")
                return
            config_manager.save_config(name, gather_state())
            _sel["name"] = name  # yeni kaydedilen config secili olsun
            name_field.value = ""
            name_field.update()
            refresh_dropdown()
            _snack(f"Config '{name}' saved")

        def _open_apply_dialog(e):
            sel = _sel["name"]
            if not sel:
                _warn_dialog("No config selected",
                             "Please select a config from the list first.")
                return
            _confirm_dialog(
                "Apply config",
                f"Apply config '{sel}'?\nThis will overwrite your current settings.",
                "Apply",
                lambda: apply_state(config_manager.load_config(sel)),
            )

        def _do_replace(sel):
            config_manager.save_config(sel, gather_state())
            refresh_dropdown()
            print(f"[config] replaced '{sel}'")
            _snack(f"Config '{sel}' updated")

        def _open_replace_dialog(e):
            sel = _sel["name"]
            if not sel:
                _warn_dialog("No config selected",
                             "Please select a config from the list first.")
                return
            _confirm_dialog(
                "Replace config",
                f"Overwrite config '{sel}' with the current settings?",
                "Replace",
                lambda: _do_replace(sel),
            )

        def _do_delete(sel):
            config_manager.delete_config(sel)
            refresh_dropdown()
            print(f"[config] deleted '{sel}'")
            _snack(f"Config '{sel}' deleted")

        def _open_delete_dialog(e):
            sel = _sel["name"]
            if not sel:
                _warn_dialog("No config selected",
                             "Please select a config from the list first.")
                return
            _confirm_dialog(
                "Delete config",
                f"Delete config '{sel}' permanently?\nThis cannot be undone.",
                "Delete",
                lambda: _do_delete(sel),
            )

        refresh_btn = ft.IconButton(icon="refresh", tooltip="Refresh config list",
                                    on_click=lambda e: refresh_dropdown())

        config_ui = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text("Config", size=26, weight=ft.FontWeight.BOLD),
                    ft.Divider(height=10, color="#2A2A2A"),
                    ft.Column(controls=[
                        name_field,
                        ft.ElevatedButton(text="Save New Config", icon="save",
                                          bgcolor="#26A69A", color="#0D0D0A", on_click=_open_save_dialog),
                    ], spacing=8),
                    ft.Divider(height=16, color="#2A2A2A"),
                    ft.Row(controls=[
                        selector_box,
                        ft.ElevatedButton(text="Apply", icon="check", on_click=_open_apply_dialog),
                        ft.ElevatedButton(text="Replace", icon="save", on_click=_open_replace_dialog),
                        ft.ElevatedButton(text="Delete", icon="delete", on_click=_open_delete_dialog),
                        ft.Container(expand=True),  # refresh butonunu en saga iter
                        refresh_btn,
                    ], spacing=12),
                    config_list_box,
                ],
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            ),
            expand=True,
            alignment=ft.alignment.top_center,
        )
        config_content._ui = config_ui
        return config_ui
    content_switcher = ft.AnimatedSwitcher(
        content=general_content(),
        transition=ft.AnimatedSwitcherTransition.FADE,
        duration=250,
        reverse_duration=250,
        switch_in_curve=ft.AnimationCurve.EASE_OUT,
        switch_out_curve=ft.AnimationCurve.EASE_IN,
    )

    content_area = ft.Container(
        content=content_switcher,
        expand=True,
        padding=ft.padding.only(left=30, right=30, top=15, bottom=30),
        bgcolor="#151515",
        animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
        opacity=0,  # açılışta görünmez, animasyonla gelir
        animate_opacity=ft.Animation(400, ft.AnimationCurve.EASE_OUT),
        border_radius=6,
        margin=ft.margin.only(left=10, top=10, right=10, bottom=10),
    )

    def switch_tab(e):
        tab_name = e.control.data
        _active_tab["name"] = tab_name
        for btn in tab_buttons:
            is_active = btn.data == tab_name
            btn.bgcolor = "#1E1E1E" if is_active else None
            # Vurgu çubuğu fade + yazı rengi/ağırlığı
            btn.content.controls[0].opacity = 1 if is_active else 0
            btn.content.controls[2].color = "#FFFFFF" if is_active else "#8A8A9A"
            btn.content.controls[2].weight = (
                ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL
            )
        tab_buttons_container.update()

        if tab_name == "general":
            content_switcher.content = general_content()
        elif tab_name == "config":
            content_switcher.content = config_content()
        elif tab_name == "lethal":
            content_switcher.content = lethal_content()
        elif tab_name == "twist":
            content_switcher.content = twist_content()
        elif tab_name == "backdash":
            content_switcher.content = backdash_content()

        content_area.update()


    # ------------------- SOL MENÜ (SEKMELER) -------------------

    _active_tab = {"name": "general"}  # hover animasyonunun aktif sekmeyi bilmesi için

    def make_tab_button(name, label):
        active = name == "general"
        btn = ft.Container(
            data=name,
            bgcolor="#1E1E1E" if active else None,
            padding=ft.padding.only(left=12, top=10, bottom=10),
            border_radius=6,
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            ink=True,
            on_click=switch_tab,
            content=ft.Row(
                controls=[
                    # Aktif sekme vurgu çubuğu (fade ile açılır/kapanır)
                    ft.Container(
                        width=3,
                        height=16,
                        border_radius=2,
                        bgcolor="#26A69A",
                        opacity=1 if active else 0,
                        animate_opacity=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                    ),
                    ft.Container(width=8),
                    ft.Text(
                        label,
                        size=14,
                        color="#FFFFFF" if active else "#8A8A9A",
                        weight=ft.FontWeight.W_600 if active else ft.FontWeight.NORMAL,
                    ),
                ],
                spacing=0,
            ),
        )

        def _tab_hover(e):
            # Hover: yumuşak zemin + hafif büyüme (aktif sekme zemini korunur)
            hovering = e.data == "true"
            is_active = btn.data == _active_tab["name"]
            try:
                btn.scale = ft.Scale(1.0 if (hovering and is_active) or not hovering else 1.03)
                if not is_active:
                    btn.bgcolor = "#1A1A1A" if hovering else None
                btn.update()
            except Exception:
                pass

        btn.on_hover = _tab_hover
        return btn

    tab_buttons = [
        make_tab_button("general", "General"),
        make_tab_button("config", "Config"),
        make_tab_button("lethal", "Lethal"),
        make_tab_button("twist", "Twist"),
        make_tab_button("backdash", "Backdash Cancel"),
    ]

    tab_buttons_container = ft.Column(
        controls=tab_buttons,
        spacing=4,
    )

    sidebar = ft.Container(
        content=ft.Column(
            controls=[
                ft.Container(height=10),
                tab_buttons_container,
            ],
            spacing=0,
        ),
        width=170,  # "Backdash Cancel" etiketi sigsin diye genisletildi
        expand=False,
        bgcolor="#0D0D0D",
        padding=ft.padding.only(left=8, right=8),
        offset=ft.Offset(-1.3, 0),  # açılışta soldan kayar
        animate_offset=ft.Animation(450, ft.AnimationCurve.EASE_OUT),
    )

    # ------------------- PENCERE KONTROLLERİ -------------------

    def close_window(e):
        page.window.destroy()
        page.update()

    def minimize_window(e):
        page.window.minimized = True
        page.update()

    close_btn = ft.Container(
        content=ft.Text("✕", size=13, color="#CFCFCF"),
        width=34,
        height=28,
        alignment=ft.alignment.center,
        border_radius=5,
        on_click=close_window,
        ink=True,
    )
    close_btn.on_hover = lambda e: (
        setattr(e.control, "bgcolor", "#E81123" if e.data == "true" else None),
        setattr(e.control.content, "color", "#FFFFFF" if e.data == "true" else "#CFCFCF"),
        e.control.update(),
    )

    minimize_btn = ft.Container(
        content=ft.Text("—", size=12, color="#CFCFCF"),
        width=34,
        height=28,
        alignment=ft.alignment.center,
        border_radius=5,
        on_click=minimize_window,
        ink=True,
    )
    minimize_btn.on_hover = lambda e: (
        setattr(e.control, "bgcolor", "#3A3A3A" if e.data == "true" else None),
        e.control.update(),
    )

    # ------------------- ÜST BAR -------------------

    title_bar = ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.Container(width=12),
                        ft.Text(
                            "Jaharia",
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color="#EAEAEA",
                        ),
                    ],
                    spacing=0,
                ),
                ft.Row(
                    controls=[
                        minimize_btn,
                        close_btn,
                        ft.Container(width=8),  # butonları hafifçe sola kaydırır
                    ],
                    spacing=0,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        height=42,
        bgcolor="#0D0D0D",
        padding=0,
        offset=ft.Offset(0, -1.2),  # açılışta yukarıdan kayar
        animate_offset=ft.Animation(450, ft.AnimationCurve.EASE_OUT),
    )

    separator = ft.Container(
        height=1,
        bgcolor="#3A3A3A",
        margin=ft.margin.only(left=10, right=10),
    )

    def drag_start(e):
        page.window.start_dragging()

    draggable_area = ft.GestureDetector(
        drag_interval=10,
        on_pan_start=drag_start,
        content=title_bar,
    )

    # Kök yapı — açılış animasyonu için opacity 0'dan başlar
        # ------------------- HUD / Overlay (harici process) -------------------
    # Overlay checkbox aciksa macro_hud.py process'i calisir (gercek overlay).
    # Pencere ici HUD KALDIRILDI - yalnizca harici overlay kullanilir.
    hud_registry = {}

    _HUD_STATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hud_state.json")
    _hud_process = {"proc": None}

    def _write_hud_state():
        # Harici overlay process'ine durum gonder (json dosyasi uzerinden).
        # "pos" overlay'in kendisinin sürüklemesiyle state dosyasına yazılır;
        # GUI her yazdığında eski pos'u korur ki overlay konumu sıfırlanmasın.
        try:
            macros = [
                {
                    "name": n,
                    "hotkey": hud_registry[n].get("hotkey") or "",
                    "enabled": bool(hud_registry[n].get("enabled")),
                }
                for n in sorted(hud_registry)
            ]
            pos = None
            try:
                with open(_HUD_STATE_PATH, encoding="utf-8") as f:
                    old = json.load(f)
                pos = old.get("pos")
            except Exception:
                pass
            data = {
                "visible": overlay_state["enabled"],
                "locked": overlay_state["locked"],
                "roblox_check": roblox_check["enabled"],
                "macros": macros,
                "pos": pos,
            }
            with open(_HUD_STATE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass

    def _start_hud_process():
        try:
            p = _hud_process["proc"]
            if p is None or p.poll() is not None:
                _hud_process["proc"] = subprocess.Popen(
                    [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "macro_hud.py")],
                    cwd=os.path.dirname(os.path.abspath(__file__)),
                )
        except Exception:
            pass

    def _stop_hud_process():
        try:
            p = _hud_process["proc"]
            if p is not None and p.poll() is None:
                p.terminate()
        except Exception:
            pass
        _hud_process["proc"] = None

    def refresh_hud(e=None):
        # Durumu harici overlay process'ine gonder; pencere ici HUD yoktur.
        try:
            _write_hud_state()
            if overlay_state["enabled"]:
                _start_hud_process()
            else:
                _stop_hud_process()
        except Exception:
            pass

    root = ft.Container(
        content=ft.Stack(
            controls=[
                ft.Column(
                    controls=[
                        draggable_area,
                        separator,
                        ft.Row(
                            controls=[sidebar, content_area],
                            spacing=0,
                            expand=True,
                        ),
                    ],
                    spacing=0,
                    expand=True,
                ),
            ],
            expand=True,
        ),
        expand=True,
        opacity=0,
        animate_opacity=ft.Animation(350, ft.AnimationCurve.EASE_OUT),
    )

    page.add(root)
    page.update()

    # ------------------- AÇILIŞ ANİMASYONU -------------------
    # Kademeli (staggered): 1) pencere fade-in  2) başlık yukarıdan kayar
    # 3) menü soldan gelir  4) içerik paneli fade-in
    def _intro(step):
        try:
            if step == 0:
                root.opacity = 1
            elif step == 1:
                title_bar.offset = ft.Offset(0, 0)
            elif step == 2:
                sidebar.offset = ft.Offset(0, 0)
            elif step == 3:
                content_area.opacity = 1
            page.update()
        except Exception:
            pass  # pencere kapatılmış olabilir

    for delay, step in ((0.05, 0), (0.18, 1), (0.30, 2), (0.42, 3)):
        threading.Timer(delay, _intro, args=(step,)).start()

    # Overlay HUD: Roblox Check icin on plan izleyici (arka plan thread'i)
    atexit.register(_stop_hud_process)  # overlay process'i de kapansin


# ========================================================================
#              MAKRO FONKSIYONLARI  (BURADAN DUZENLE / EKLE)
#
#  Yeni makro fonksiyonlarini buraya ekle. GUI'den tetiklemek icin
#  yukaridaki _on_key_global icindeki run_macro(...) cagrisini
#  istedigin fonksiyona bagla.
# ========================================================================

# GUI'den ayarlanabilir bekleme sureleri (milisaniye)
WAIT_TIMES = {
    "wait1": 110,  # q'ya bastiktan sonraki bekleme
    "wait2": 10,   # mouse fazlari arasindaki bekleme
    "wait3": 7,    # son mouse fazindan onceki bekleme
    "wait4" : 200,
    "wait5" : 200,
    "wait7" : 90,  # Twist Dash Style 2 - q'ya bastiktan sonraki bekleme
    "wait8" : 60,   # Twist Dash Style 2 - mouse fazlari arasindaki bekleme
    "wait9" : 68,    # Twist Dash Style 2 - son mouse fazindan onceki bekleme
    "wait10" : 120,
    "wait11" : 170,

    "wait12" : 10,
    "wait13" : 10,
    "wait14" : 10,
    "wait15" : 10,
    "wait16" : 10,
    "wait17" : 10,
    "wait18" : 10,
    "wait19" : 10,
    "wait20" : 10,
    "wait21" : 10,
    "wait22" : 10,
    "wait23" : 10,
    "wait24" : 10,
    "wait25" : 10,
    "wait26" : 10,
    "wait27" : 10,


}


# ---- Backdash Cancel makrolari ----
# Auto Activate: On  -> backdash1..4
# Auto Activate: Off -> backdash1..4styleoff


def backdash1():
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait12"])
        press_key("1")
        sleep_ms(WAIT_TIMES["wait13"])
        press_key("q")


def backdash2():
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait14"])
        press_key("2")
        sleep_ms(WAIT_TIMES["wait15"])
        press_key("q")


def backdash3():
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait16"])
        press_key("3")
        sleep_ms(WAIT_TIMES["wait17"])
        press_key("q")


def backdash4():
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait18"])
        press_key("4")
        sleep_ms(WAIT_TIMES["wait19"])
        press_key("q")


def backdash1styleoff():
    press_key("1")
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait20"])
        click_mouse()
        sleep_ms(WAIT_TIMES["wait21"])
        press_key("q")
        press_key("1")


def backdash2styleoff():
    press_key("2")
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait22"])
        click_mouse()
        sleep_ms(WAIT_TIMES["wait23"])
        press_key("q")
        press_key("2")


def backdash3styleoff():
    press_key("3")
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait24"])
        click_mouse()
        sleep_ms(WAIT_TIMES["wait25"])
        press_key("q")
        press_key("3")


def backdash4styleoff():
    press_key("4")
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait26"])
        click_mouse()
        sleep_ms(WAIT_TIMES["wait27"])
        press_key("q")
        press_key("4")


BACKDASH_MACROS_ON = {
    "Backdash + 1": backdash1,
    "Backdash + 2": backdash2,
    "Backdash + 3": backdash3,
    "Backdash + 4": backdash4,
}

BACKDASH_MACROS_OFF = {
    "Backdash + 1": backdash1styleoff,
    "Backdash + 2": backdash2styleoff,
    "Backdash + 3": backdash3styleoff,
    "Backdash + 4": backdash4styleoff,
}


def twistdashstyle1():
    """Dash Style 1 twist makrosu — makronun TAMAMI burada. Buradan duzenle."""
    press_key("q")
    sleep_ms(WAIT_TIMES["wait1"])
    for _ in range(15):
        mouse_move(int(S1))
        sleep_ms(2)
    sleep_ms(WAIT_TIMES["wait2"])
    for _ in range(10):
        mouse_move(int(S2))
        sleep_ms(8)
    sleep_ms(WAIT_TIMES["wait3"])
    for _ in range(10):
        mouse_move(int(S3))
        sleep_ms(3)


def twistdashstyle2():
    press_key("q")
    sleep_ms(WAIT_TIMES["wait7"])
    mouse_move(int(S5))
    sleep_ms(WAIT_TIMES["wait8"])
    mouse_move(int(S6))
    sleep_ms(WAIT_TIMES["wait9"])
    mouse_move(int(S5))

def twistdashstyle3():
    press_key("q")
    mouse_move(int(S6))
    sleep_ms(WAIT_TIMES["wait10"])
    mouse_move(int(S7))


def lethaldashstyle1():
    press_key("q")
    with hold("space"):
        sleep_ms(WAIT_TIMES["wait4"])
        mouse_move(int(S4))


def lethaldashstyle2():
    press_key("q")
    with hold("space"):
            sleep_ms(WAIT_TIMES["wait4"])
            press_key("shift")


def lethaldashstyle3():
    press_key("q")
    with hold("space"):
        mouse_move(int(S8))
        sleep_ms(WAIT_TIMES["wait11"])
        mouse_move(int(S9))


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
            release_all()      # hata olsa bile tus basili kalmasin
            _macro_lock.release()

    threading.Thread(target=worker, daemon=True).start()


# -------------------------------------------------- Roblox Sensitivity hesaplayici

# (L1..L4, T1..T3, S1..S6 tanimlari dosyanin basindadir; her sens yazisinda
#  roblox_sensitivity_calculator() tarafindan guncellenir.)

def roblox_sensitivity_calculator(sens_value):
    try:
        sens = float(sens_value)
    except (TypeError, ValueError):
        sens = 0.4
    if sens <= 0:
        sens = 0.4  # gecersiz / negatif degerde AHK'deki gibi default

    # Referans degerler (burayi elle duzenle)
    r1 = -12
    r2 = 36
    r3 = -18
    r4 = 360
    r5 = -100
    r6 = 200
    r7 = -244.4
    r8 = 360
    r9 = 350

    # Hesaplamalar -> modul genelinde makrolar icin kullanilabilir degiskenler
    g = globals()
    g["S1"] = r1 / sens
    g["S2"] = r2 / sens
    g["S3"] = r3 / sens
    g["S4"] = r4 / sens
    g["S5"] = r5 / sens
    g["S6"] = r6 / sens
    g["S7"] = r7 / sens
    g["S8"] = r8 / sens
    g["S9"] = r9 / sens





if __name__ == "__main__":
    ft.app(target=main, view=ft.AppView.FLET_APP)

