"""
Jaharia - HUD Overlay (GUI'den bagimsiz, her zaman ustte gercek overlay)

- GUI (macro_gui.py) hud_state.json dosyasina durum yazar
- Bu process dosyayi okuyup pencereyi cizer/gunceller
- LOCKED: tıklamalar pencereden GECER (WS_EX_TRANSPARENT) -> saf goruntu
- FREE: mouse ile suruklenebilir (ekran sinirlari icinde)
- Roblox Check aciksa yalnizca Roblox on plandayken gorunur
"""

import ctypes
import json
import os
import threading
import time
from ctypes import wintypes

import tkinter as tk
from tkinter import font as tkfont

BASE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(BASE, "hud_state.json")


def write_pos(x, y):
    # Konumu state dosyasına gömer (diğer anahtarları koruyarak)
    with _state_lock:
        state["pos"] = {"x": int(x), "y": int(y)}
    try:
        with _state_lock:
            data = dict(state)
        with open(STATE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass

# -------------------------------------------------- win32 (onplan + click-through)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
LWA_COLORKEY = 0x00000001
LWA_ALPHA = 0x00000002

GRID = 30          # sürükleme ızgarası (px)
WINDOW_ALPHA = 180  # ~%70 opak -> kutu yarı şeffaf görünür
BOX_FILL = "#050505"  # satır kutusu (transparentcolor'dan farklı olmalı!)

user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
kernel32.QueryFullProcessImageNameW.argtypes = (
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
)
kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

user32.GetWindowLongW.restype = wintypes.LONG
user32.GetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int)
user32.SetWindowLongW.restype = wintypes.LONG
user32.SetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int, wintypes.LONG)


def _foreground_process_name():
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


def is_roblox_active():
    return _foreground_process_name() == "robloxplayerbeta.exe"


# -------------------------------------------------- durum

DEFAULT_STATE = {
    "visible": False,
    "locked": True,
    "roblox_check": False,
    "macros": [],
}

_ACCENT = "#26A69A"
_HOTKEY = "#64D8CB"
_NAME = "#FFFFFF"
_SEP = "#6E6E6E"
_TRANS = "#000000"  # transparentcolor: siyah = seffaf

state = dict(DEFAULT_STATE)
_state_lock = threading.Lock()


def load_state():
    global state
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            data = json.load(f)
        with _state_lock:
            state = {**DEFAULT_STATE, **data}
    except Exception:
        pass


def macros_enabled():
    with _state_lock:
        return [m for m in state.get("macros", []) if m.get("enabled")]


# -------------------------------------------------- overlay pencere

class HudOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)           # çerçevesiz
        self.root.attributes("-topmost", True)      # her zaman üstte
        self.root.attributes("-transparentcolor", _TRANS)  # siyah = şeffaf
        self.root.config(bg=_TRANS)
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(
            self.root, bg=_TRANS, highlightthickness=0, width=200, height=40,
        )
        self.canvas.pack(fill="both", expand=True)

        self.font_name = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.font_hot = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.font_sep = tkfont.Font(family="Segoe UI", size=10)

        self.hwnd = None
        self.drag_offset = None
        self.last_signature = None
        p = state.get("pos")
        self.saved_pos = [int(p["x"]), int(p["y"])] if p and "x" in p else None  # önceki konum (state dosyasından)
        self.placed_once = False
        self._last_save = 0.0

        # sürükleme (yalnızca FREE modda işler; LOCKED'ta tıklamalar geçer)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_motion)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        self.apply_flags()
        self.redraw()

    # ---- win32 pencere stili (click-through anahtarı) ----
    def _get_hwnd(self):
        if self.hwnd is None:
            self.root.update_idletasks()
            self.hwnd = user32.GetParent(self.root.winfo_id())
        return self.hwnd

    def _apply_alpha(self):
        # Hem renk anahtarı (siyah = tam şeffaf) hem pencere alfası:
        # kutular #050505 -> yarı şeffaf siyah görünür, arka plan tam şeffaf.
        try:
            hwnd = self._get_hwnd()
            if hwnd:
                user32.SetLayeredWindowAttributes(
                    hwnd, wintypes.COLORREF(0x000000), WINDOW_ALPHA,
                    LWA_COLORKEY | LWA_ALPHA,
                )
        except Exception:
            pass

    def apply_flags(self):
        try:
            hwnd = self._get_hwnd()
            if not hwnd:
                return
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style |= WS_EX_LAYERED | WS_EX_TOOLWINDOW  # alt-tab'da görünmesin
            if state.get("locked"):
                style |= WS_EX_TRANSPARENT  # tıklamalar GEÇER (saf görüntü)
            else:
                style &= ~WS_EX_TRANSPARENT
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            self._apply_alpha()  # tkinter stil değiştirince alfa sıfırlanabilir
        except Exception:
            pass

    # ---- sürükleme (FREE) ----
    def on_press(self, event):
        if state.get("locked"):
            return
        self.drag_offset = (event.x, event.y)

    def on_motion(self, event):
        if state.get("locked") or self.drag_offset is None:
            return
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = self.canvas.winfo_width() or 200
        h = self.canvas.winfo_height() or 40
        x = self.root.winfo_x() + (event.x - self.drag_offset[0])
        y = self.root.winfo_y() + (event.y - self.drag_offset[1])
        # ekran dışına çıkamaz
        x = max(0, min(x, sw - w))
        y = max(0, min(y, sh - h))
        # 30px ızgaraya yapıştır (tüm ekran küçük çizgilere bölünmüş gibi)
        x = round(x / GRID) * GRID
        y = round(y / GRID) * GRID
        x = max(0, min(x, sw - w))
        y = max(0, min(y, sh - h))
        self.root.geometry(f"+{x}+{y}")
        self.redraw()  # yarı değişmiş olabilir -> hizalama güncellensin
        # konumu ara sıra kaydet (process yeniden başlasa da kalsın)
        if time.time() - self._last_save > 0.5:
            self._last_save = time.time()
            write_pos(x, y)

    # ---- çizim ----
    def redraw(self):
        self.canvas.delete("all")
        macros = macros_enabled()

        show = bool(state.get("visible")) and bool(macros)
        if show and state.get("roblox_check") and not is_roblox_active():
            show = False

        if not show:
            self.root.withdraw()
            return

        self.root.deiconify()

        align_right = self._should_align_right()

        # 1) Once metin olculeri
        line_specs = []
        for m in macros:
            name = m.get("name") or "?"
            hk = (m.get("hotkey") or "?").upper()
            w_name = self.font_name.measure(name)
            w_sep = self.font_sep.measure("  >>  ")
            w_hk = self.font_hot.measure(hk)
            content_w = 3 + 7 + w_name + w_sep + w_hk  # çubuk + boşluk + metinler
            line_specs.append((name, hk, w_name, w_sep, w_hk, content_w))

        # 2) Canvas/pencere boyutu (kutu tam kapsasın diye önce genişlet)
        pad = 6
        width = max(
            60,
            max((s[5] for s in line_specs), default=0) + pad * 2,
        )
        height = max(30, len(line_specs) * 18 + 12)
        self.canvas.config(width=width, height=height)
        self._place(width, height)

        # 3) Vurgu çubukları + metinler + HER SATIRIN KENDİ kutusu
        #    (kutu: satırdaki öğelerin GERÇEK bbox'ı + başından/sonundan
        #     eşit uzaklıkta pad)
        y = 6
        for (name, hk, w_name, w_sep, w_hk, content_w) in line_specs:
            x = (width - pad - content_w) if align_right else pad
            ids = []
            if align_right:
                # sağ hizada: çubuk metinlerin SAĞINA (ayna)
                ids.append(self.canvas.create_rectangle(
                    x + content_w - 3, y + 2, x + content_w, y + 16,
                    fill=_ACCENT, width=0,
                ))
                tx = x
            else:
                ids.append(self.canvas.create_rectangle(
                    x, y + 2, x + 3, y + 16, fill=_ACCENT, width=0,
                ))
                tx = x + 3 + 7
            ids.append(self.canvas.create_text(tx, y + 9, text=name, fill=_NAME,
                                    font=self.font_name, anchor="w"))
            tx += w_name
            ids.append(self.canvas.create_text(tx, y + 9, text="  >>  ", fill=_SEP,
                                    font=self.font_sep, anchor="w"))
            tx += w_sep
            ids.append(self.canvas.create_text(tx, y + 9, text=hk, fill=_HOTKEY,
                                    font=self.font_hot, anchor="w"))

            # satırın kendi kutusu (gerçek bbox + eşit pad, en arkaya iner)
            x0 = min(self.canvas.bbox(i)[0] for i in ids)
            x1 = max(self.canvas.bbox(i)[2] for i in ids)
            y0 = min(self.canvas.bbox(i)[1] for i in ids)
            y1 = max(self.canvas.bbox(i)[3] for i in ids)
            rect = self.canvas.create_rectangle(
                x0 - 5, y0 - 3, x1 + 5, y1 + 3, fill=BOX_FILL, width=0,
            )
            self.canvas.tag_lower(rect)
            y += 18

    def _should_align_right(self):
        # Ekranın sağ yarısındaysa sağa yapışık, sol yarısındaysa sola
        sw = self.root.winfo_screenwidth()
        w = self.canvas.winfo_width() or 200
        x = self.root.winfo_x()
        return (x + w / 2) > sw / 2

    def _place(self, width, height):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        if self.saved_pos is not None:
            # önceki konum varsa onu kullan (bir kez)
            x, y = self.saved_pos
            self.saved_pos = None
        else:
            x = self.root.winfo_x()
            y = self.root.winfo_y()
            if not self.placed_once:
                # ilk açılış: sağ üst
                x = sw - width - 12
                y = 8
        x = max(0, min(x, sw - width))
        y = max(0, min(y, sh - height))
        self.placed_once = True
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def on_release(self, event):
        # sürükleme bitince konumu kalıcı kaydet
        try:
            write_pos(self.root.winfo_x(), self.root.winfo_y())
        except Exception:
            pass

    # ---- döngü ----
    def poll(self):
        load_state()
        self.apply_flags()  # stil sıfırlanmalarına karşı her döngüde uygula
        # Roblox Check açıkken ön plan değişimi de yeniden çizim tetikler
        fg = is_roblox_active() if state.get("roblox_check") else None
        sig = json.dumps(state, sort_keys=True) + "|" + str(fg)
        if sig != self.last_signature:
            self.last_signature = sig
            self.redraw()
        self.root.after(150, self.poll)

    def run(self):
        self.root.after(150, self.poll)
        self.root.mainloop()


if __name__ == "__main__":
    load_state()
    HudOverlay().run()
