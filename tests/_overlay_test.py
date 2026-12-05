"""Overlay: tek parca arka plan, Super Jump satiri ve sag kenar sabitligi."""
import sys
import time

import _bootstrap  # noqa: F401
import macro_hud

FAILED = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


macro_hud.state = {
    **macro_hud.DEFAULT_STATE,
    "visible": True,
    "locked": True,
    "roblox_check": False,
    "macros": [
        {"name": "Backdash + 1", "hotkey": "z", "enabled": True},
        {"name": "Backdash + 2", "hotkey": "x", "enabled": True},
        {"name": "Backdash + 3", "hotkey": "c", "enabled": True},
        {"name": "Backdash + 4", "hotkey": "v", "enabled": True},
        {"name": "Super Jump", "hotkey": "c", "enabled": True},
    ],
    "macros_on": True,
    "macro_toggle_ts": 0,
}

ov = macro_hud.HudOverlay()
try:
    ov.root.update()
    ov.redraw()
    ov.root.update()

    width = ov.root.winfo_width()
    height = ov.root.winfo_height()

    rects = []
    texts = []
    for item in ov.canvas.find_all():
        kind = ov.canvas.type(item)
        if kind == "rectangle":
            rects.append(item)
        elif kind == "text":
            texts.append(ov.canvas.itemcget(item, "text"))

    bg = [i for i in rects if ov.canvas.itemcget(i, "fill") == macro_hud.BOX_FILL]
    check("Her satir icin ayri kutu var", len(bg) == 5, f"adet={len(bg)}")
    check("Super Jump satiri cizildi", "Super Jump" in texts, str(texts))

    inside = True
    symmetric = True
    for box in bg:
        x0, y0, x1, y1 = ov.canvas.coords(box)
        if x0 < -0.5 or x1 > width + 0.5:
            inside = False
        content = []
        for item in ov.canvas.find_all():
            if item == box:
                continue
            kind = ov.canvas.type(item)
            if kind not in ("rectangle", "text"):
                continue
            bx0, by0, bx1, by1 = ov.canvas.bbox(item)
            cy = (by0 + by1) / 2
            if y0 <= cy <= y1:
                content.append((bx0, bx1))
        if not content:
            continue
        left_pad = min(c[0] for c in content) - x0
        right_pad = x1 - max(c[1] for c in content)
        if abs(left_pad - right_pad) > 1:
            symmetric = False
            print(f"    kutu {ov.canvas.coords(box)} pad {left_pad}/{right_pad}")
    check("Kutular pencere icinde (kirpilmiyor)", inside)
    check("Kutularin sag/sol boslugu esit", symmetric)

    # Sag kenar sabitligi: toggle satiri gorunup kaybolunca sag kenar oynamasin.
    sw = ov.root.winfo_screenwidth()
    ov.root.geometry(f"+{sw - 300}+80")
    ov.root.update()
    macro_hud.state["macro_toggle_ts"] = 0
    ov.redraw()
    ov.root.update()
    right0 = ov.root.winfo_x() + ov.root.winfo_width()

    macro_hud.state["macro_toggle_ts"] = time.time()
    ov.redraw()
    ov.root.update()
    right1 = ov.root.winfo_x() + ov.root.winfo_width()
    check("Toggle satiri eklenince sag kenar sabit",
          abs(right1 - right0) <= 1, f"{right0} vs {right1}")

    macro_hud.state["macro_toggle_ts"] = 0
    ov.redraw()
    ov.root.update()
    right2 = ov.root.winfo_x() + ov.root.winfo_width()
    check("Toggle satiri kaybolunca sag kenar sabit",
          abs(right2 - right0) <= 1, f"{right0} vs {right2}")

    # Gri/aktif renkler korunuyor mu (macros_on False -> gri metin).
    macro_hud.state["macros_on"] = False
    ov.redraw()
    ov.root.update()
    gray = [i for i in ov.canvas.find_all()
            if ov.canvas.type(i) == "text"
            and ov.canvas.itemcget(i, "text") == "Super Jump"]
    check("Makro kapaliyken Super Jump gri",
          gray and ov.canvas.itemcget(gray[0], "fill") == macro_hud._GRAY,
          ov.canvas.itemcget(gray[0], "fill") if gray else "yok")
finally:
    ov.root.destroy()

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
