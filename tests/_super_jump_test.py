"""Super Jump sekmesi: stil, hotkey, capture ve HUD entegrasyonu testi.

Gercek tusa/mouse'a DOKUNMAZ; motor ve clipboard katmanlari stub'lanir.
"""
import io
import json
import os
import shutil
import sys
import time
from types import SimpleNamespace

import _bootstrap

ROOT = _bootstrap.APP_DIR

import flet as ft

HUD = os.path.join(ROOT, "hud_state.json")
HUD_BAK = HUD + ".sjbak"
if os.path.exists(HUD):
    shutil.copy2(HUD, HUD_BAK)

import main as app_main
import engine.input as engine_input
import engine.macros as engine_macros
import hotkeys as hotkeys_mod
import hud_bridge
from ui import theme


class StubKeyboard:
    def __init__(self):
        self.hook_handlers = []

    def hook(self, cb, *a, **k):
        self.hook_handlers.append(cb)

    def is_pressed(self, key):
        return False

    def on_press(self, cb, *a, **k):
        self.hook_handlers.append(cb)

    def on_release(self, cb, *a, **k):
        pass

    def add_hotkey(self, *a, **k):
        pass

    def unhook_all(self, *a, **k):
        pass


kb = StubKeyboard()
hotkeys_mod.keyboard = kb

sleeps, keys, moves = [], [], []


def rec_sleep(ms):
    sleeps.append(ms)


def rec_key_down(name):
    keys.append(("down", name))


def rec_key_up(name):
    keys.append(("up", name))


def rec_mouse_down():
    keys.append(("mousedown", "left"))


def rec_mouse_up():
    keys.append(("mouseup", "left"))


engine_input.sleep_ms = rec_sleep
engine_macros.sleep_ms = rec_sleep
engine_input.key_down, engine_input.key_up = rec_key_down, rec_key_up
engine_input.mouse_down, engine_input.mouse_up = rec_mouse_down, rec_mouse_up
engine_input._send = lambda *a: None
engine_input.mouse_move = lambda *a, **k: None
engine_input.mouse_moveXY = lambda *a, **k: None
engine_macros.mouse_move = lambda *a, **k: None
engine_macros.mouse_moveXY = lambda x, y, *a, **k: moves.append((x, y))
engine_macros.release_all = lambda: None
M = engine_macros


class FakePage:
    def __init__(self):
        self.title = ""
        self.bgcolor = None
        self.padding = None
        self.margin = None
        self.window = SimpleNamespace()
        self.overlay = []
        self.roots = []
        self.opened = []
        self.snacks = []

    def add(self, *controls):
        for c in controls:
            attach(c, self)
            self.roots.append(c)

    def update(self, *a, **k):
        pass

    def open(self, d):
        d.page = self
        self.opened.append(d)

    def close(self, d=None):
        pass

    def show_snack_bar(self, s):
        self.snacks.append(getattr(getattr(s, "content", None), "value", str(s)))


def kids(node):
    if node is None:
        return []
    out = []
    try:
        items = list(vars(node).items())
    except TypeError:
        return out
    for k, v in items:
        if k == "page":
            continue
        if isinstance(v, ft.Control):
            out.append(v)
        elif isinstance(v, list):
            out.extend(x for x in v if isinstance(x, ft.Control))
    return out


def attach(node, page):
    if not isinstance(node, ft.Control):
        return
    try:
        node.page = page
    except Exception:
        pass
    for k in kids(node):
        attach(k, page)


def walk(node, seen=None):
    if seen is None:
        seen = set()
    if id(node) in seen or not isinstance(node, ft.Control):
        return
    seen.add(id(node))
    yield node
    for k in kids(node):
        yield from walk(k, seen)


def texts(node):
    return [c.value for c in walk(node) if isinstance(c, ft.Text)]


def find(root, pred):
    return [c for c in walk(root) if pred(c)]


def has_text(node, *wanted):
    return any(t in wanted for t in texts(node))


def preview_aligned(node):
    rows = [
        c for c in walk(node)
        if isinstance(c, ft.Row) and len(c.controls) == 2
        and isinstance(c.controls[0], ft.Container)
        and c.controls[0].width == theme.PREVIEW_OFFSET
        and has_text(c.controls[1], "Preview")
    ]
    return len(rows) == 1


def wait_macro(timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        if not M._macro_lock.locked():
            time.sleep(0.05)
            return True
        time.sleep(0.01)
    return False


def hud_entry(name):
    try:
        with io.open(HUD, encoding="utf-8") as f:
            data = json.load(f)
        for m in data.get("macros", []):
            if m.get("name") == name:
                return m
    except Exception as exc:
        return {"error": str(exc)}
    return None


FAILED = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


page = FakePage()
app_main.main(page)
root = page.roots[0]
print("\n=== Super Jump testi ===")

tab_btn = find(root, lambda c: getattr(c, "data", None) == "super_jump"
               and getattr(c, "on_click", None))
check("Super Jump sekme butonu var", len(tab_btn) == 1)
tab_btn[0].on_click(SimpleNamespace(control=tab_btn[0]))
attach(root, page)

check("Super Jump basligi var", has_text(root, "Super Jump"))
check("ON MACRO var", any(isinstance(c, ft.Checkbox) and c.label == "ON MACRO"
                         for c in walk(root)))
check("Varsayilan hotkey C", has_text(root, "C"))
check("Left Dash ve Right Dash yonleri var",
      has_text(root, "Left Dash") and has_text(root, "Right Dash"))
check("Style 1 ve Tab Mode stilleri var",
      has_text(root, "Style 1") and has_text(root, "Tab Mode"))
check("Varsayilan baslik Macro Settings (Style 1)",
      has_text(root, "Macro Settings (Style 1)"))
check("Style 1 wait alani yok",
      not any(isinstance(c, ft.TextField) for c in walk(root)),
      str([c.value for c in walk(root) if isinstance(c, ft.TextField)]))
check("Style 1 sabit zamanlama notu var", has_text(root, "Fixed timings."))
check("Super Jump preview Backdash hizasinda", preview_aligned(root))

listener = kb.hook_handlers[-1]


def press(name):
    listener(SimpleNamespace(event_type="down", name=name))
    listener(SimpleNamespace(event_type="up", name=name))


def cbs():
    return [c for c in walk(root) if isinstance(c, ft.Checkbox)
            and c.label == "ON MACRO"]


def enable(val):
    cb = cbs()[0]
    cb.value = val
    cb.on_change(SimpleNamespace(control=cb))


def popup_by_text(fragment):
    matches = [c for c in walk(root) if isinstance(c, ft.PopupMenuButton)
               and has_text(c, fragment)]
    assert len(matches) == 1, f"{fragment} popup {len(matches)}"
    return matches[0]


def direction_popup():
    return popup_by_text("Dash:")


def style_popup():
    return popup_by_text("Style:")


def fields():
    return [c for c in walk(root) if isinstance(c, ft.TextField)]


def hotkey_box():
    boxes = [c for c in walk(root) if isinstance(c, ft.Container)
             and getattr(c, "on_click", None) is not None
             and has_text(c, "Hotkey:")]
    assert len(boxes) == 1, f"hotkey box {len(boxes)}"
    return boxes[0]


enable(True)
check("ON MACRO isaretlendi", cbs()[0].value is True)

sleeps.clear(); keys.clear()
press("c")
wait_macro()
check("Style 1 Left Dash makrosu: a -> q+space -> q",
      [k[1] for k in keys if k[0] == "down"] == ["a", "q", "space", "q"], str(keys))
check("Style 1 Left Dash zamanlamalari 2/20/10", sleeps == [2, 20, 10], str(sleeps))

direction_popup().items[1].on_click(None)  # Right Dash
attach(root, page)
check("Right Dash yonu secildi", has_text(direction_popup(), "Right Dash"))
sleeps.clear(); keys.clear()
press("c")
wait_macro()
check("Style 1 Right Dash makrosu d tusu kullaniyor",
      [k[1] for k in keys if k[0] == "down"] == ["d", "q", "space", "q"], str(keys))

style_popup().items[1].on_click(None)  # Tab Mode
attach(root, page)
check("Tab Mode secildi", has_text(style_popup(), "Tab Mode"))
check("Tab Mode basligi Macro Settings (Tab Mode)",
      has_text(root, "Macro Settings (Tab Mode)"))
check("Tab Mode tek wait alani gosterir", len(fields()) == 1,
      str([f.value for f in fields()]))
check("Tab Mode preview mouse adimini gosterir", has_text(root, "Mouse 540, 10"))

fld = fields()[0]
fld.value = "250"
fld.on_change(None)
sleeps.clear(); keys.clear(); moves.clear()
press("c")
wait_macro()
tab_downs = [k[1] for k in keys if k[0] in ("down", "mousedown")]
tab_ups = [k[1] for k in keys if k[0] in ("up", "mouseup")]
check("Tab Mode Right Dash tuslari",
      tab_downs == ["d", "q", "space", "left"]
      and tab_ups == ["left", "space", "q", "d"],
      f"{tab_downs} / {tab_ups}")
check("Tab Mode Right Dash zamanlamalari 3/30/250",
      sleeps == [3, 30, 250], str(sleeps))
check("Tab Mode mouse (540, 10) konumuna gitti", moves == [(540, 10)], str(moves))

direction_popup().items[0].on_click(None)  # Left Dash
attach(root, page)
check("Tab Mode Left Dash secildi", has_text(direction_popup(), "Left Dash"))
check("Tab Mode Left Dash wait alani var", len(fields()) == 1)
fields()[0].value = "111"
fields()[0].on_change(None)
sleeps.clear(); keys.clear(); moves.clear()
press("c")
wait_macro()
check("Tab Mode Left Dash a tusu kullaniyor",
      [k[1] for k in keys if k[0] in ("down", "mousedown")]
      == ["a", "q", "space", "left"],
      str(keys))
check("Tab Mode Left Dash kendi wait degerini kullaniyor",
      sleeps == [3, 30, 111], str(sleeps))

# Cakisma testi icin Style 1 / Right Dash'e don.
style_popup().items[0].on_click(None)
attach(root, page)
direction_popup().items[1].on_click(None)
attach(root, page)

# Cakisma: Backdash + 3 de varsayilan C ile aktif edilirse Super Jump kazanmali.
bd_btn = find(root, lambda c: getattr(c, "data", None) == "backdash"
              and getattr(c, "on_click", None))
bd_btn[0].on_click(SimpleNamespace(control=bd_btn[0]))
attach(root, page)
sub3 = [s for s in find(root, lambda c: str(getattr(c, "data", ""))
                        == "Backdash + 3" and getattr(c, "on_click", None))]
check("Backdash + 3 alt-sekmesi bulundu", len(sub3) == 1)
sub3[0].on_click(None)
attach(root, page)
bd_cb = [c for c in walk(root) if isinstance(c, ft.Checkbox)
         and c.label == "ON MACRO"][0]
bd_cb.value = True
bd_cb.on_change(SimpleNamespace(control=bd_cb))
check("Cakisma uyarisi verildi",
      any("also used by Super Jump" in str(s) for s in page.snacks),
      str(page.snacks))

super_btn = find(root, lambda c: getattr(c, "data", None) == "super_jump"
                 and getattr(c, "on_click", None))
super_btn[0].on_click(SimpleNamespace(control=super_btn[0]))
attach(root, page)
sleeps.clear(); keys.clear()
press("c")
wait_macro()
downs = [k[1] for k in keys if k[0] == "down"]
check("Cakismada Super Jump kazanir (Backdash + 3 degil)",
      downs[:4] == ["d", "q", "space", "q"] and "3" not in downs, str(downs))

# Hotkey capture
box = hotkey_box()
box.on_click(None)
check("Capture modu acildi", box.content.controls[1].value == "Press a key...")
keys.clear()
press("k")
time.sleep(0.4)
attach(root, page)
check("Hotkey K olarak kaydedildi", hotkey_box().content.controls[1].value == "K",
      hotkey_box().content.controls[1].value)
ent = hud_entry("Super Jump")
check("HUD'da Super Jump kaydi var", ent is not None, str(ent))
check("HUD hotkey K", ent and ent.get("hotkey") == "k", str(ent))
check("HUD enabled true", ent and ent.get("enabled") is True, str(ent))

sleeps.clear(); keys.clear()
press("c")
wait_macro()
old_downs = [k[1] for k in keys if k[0] == "down"]
check("Eski hotkey (C) artik Super Jump'i tetiklemiyor",
      "d" not in old_downs and "a" not in old_downs, str(old_downs))
sleeps.clear(); keys.clear()
press("k")
wait_macro()
check("Yeni hotkey (K) tetikliyor", "d" in [k[1] for k in keys if k[0] == "down"],
      str(keys))

# Master toggle gates super jump
listener(SimpleNamespace(event_type="down", name="f4"))
listener(SimpleNamespace(event_type="up", name="f4"))
sleeps.clear()
press("k")
wait_macro()
check("Master kapaliyken Super Jump calismaz", sleeps == [], str(sleeps))
listener(SimpleNamespace(event_type="down", name="f4"))
listener(SimpleNamespace(event_type="up", name="f4"))

# Exit butonu kaldirildi
exit_btn = find(root, lambda c: getattr(c, "data", None) == "exit"
                and getattr(c, "on_click", None))
check("Exit butonu yok", exit_btn == [], str(exit_btn))

# Cleanup
if os.path.exists(HUD_BAK):
    shutil.move(HUD_BAK, HUD)

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
