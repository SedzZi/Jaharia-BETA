"""Backdash wait-time / hotkey / config akisini GERCEK GUI kapanislari uzerinden
uclu uca test eder. Gercek tusa/mouse'a DOKUNMAZ (motor stub'lanir)."""
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from types import SimpleNamespace

import _bootstrap

ROOT = _bootstrap.APP_DIR

import flet as ft

GUI = os.environ.get("BD_GUI") or os.path.join(ROOT, "macro_gui.py")
HUD = os.path.join(ROOT, "hud_state.json")
HUD_BAK = HUD + ".testbak"
if os.path.exists(HUD):
    shutil.copy2(HUD, HUD_BAK)

# ---------- 1) yeni modulleri yukle ----------
import main as app_main
import config_manager
import engine.input as engine_input
import engine.macros as engine_macros
import hotkeys as hotkeys_mod
from ui import theme


# ---------- 2) klavye / motor stub'lari ----------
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

sleeps, keys = [], []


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


# Makrolar engine.input uzerinden calisir; tum giris noktalarini stub'la.
engine_input.sleep_ms = rec_sleep
engine_macros.sleep_ms = rec_sleep
engine_input.key_down, engine_input.key_up = rec_key_down, rec_key_up
engine_input.mouse_down, engine_input.mouse_up = rec_mouse_down, rec_mouse_up
engine_input._send = lambda *a: None          # gercek SendInput olmasin
engine_input.mouse_move = lambda *a, **k: None
engine_macros.mouse_move = lambda *a, **k: None
engine_macros.release_all = lambda: None
M = engine_macros


# ---------- 3) Fake page + agac yardimcilari ----------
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
        try:
            self.snacks.append(s.content.value)
        except Exception:
            self.snacks.append(str(s))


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


FAILED = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)

page = FakePage()
app_main.main(page)
root = page.roots[0]
print("\n=== Backdash bug-hunt testi ===")

# Backdash sekmesine gec (listener bu sekme kurulurken kayit edilir)
tab = find(root, lambda c: getattr(c, "data", None) == "backdash" and getattr(c, "on_click", None))
check("Backdash sekmeleri bulundu", len(tab) == 1)
tab[0].on_click(SimpleNamespace(control=tab[0]))
attach(root, page)  # yeni alt-agac FakePage'e baglanir
check("Kalici listener kayitli", len(kb.hook_handlers) == 1, f"listener={len(kb.hook_handlers)}")

listener = kb.hook_handlers[-1]


def press(name):
    listener(SimpleNamespace(event_type="down", name=name))
    listener(SimpleNamespace(event_type="up", name=name))

subs = find(root, lambda c: str(getattr(c, "data", "")).startswith("Backdash + ") and getattr(c, "on_click", None))
check("4 alt-sekme butonu var", len(subs) == 4, str([s.data for s in subs]))
sub_by_name = {s.data: s for s in subs}


def reattach():
    # Flet gercek uygulamada yeni alt-agaci kendiliginden sayfaya baglar;
    # FakePage'de bunu elle yapiyoruz (update() cagrilari patlamasin).
    attach(root, page)


def select(sub_name):
    sub_by_name[sub_name].on_click(None)
    reattach()


def fields():
    return [c for c in walk(root) if isinstance(c, ft.TextField)]


def enable_cb():
    cbs = [c for c in walk(root) if isinstance(c, ft.Checkbox)]
    assert len(cbs) == 1, f"checkbox sayisi {len(cbs)}"
    return cbs[0]


def set_enabled(val):
    cb = enable_cb()
    cb.value = val
    cb.on_change(SimpleNamespace(control=cb))


def hotkey_box():
    boxes = [c for c in walk(root) if isinstance(c, ft.Container)
             and getattr(c, "on_click", None) is not None and has_text(c, "Hotkey:") and "Press a key..." not in texts(c)]
    assert len(boxes) == 1, f"hotkey box {len(boxes)}"
    return boxes[0]


# ---------- 5) Auto ON + wait degerleri makroya ulasiyor mu ----------
select("Backdash + 1")
check("Alt-sekme 1 secildi (Auto=On)", has_text(root, "Wait Time 1") and has_text(root, "Wait Time 2"))
check("Backdash preview Backdash style hizasinda", preview_aligned(root))

fs = fields()
check("2 wait alani var", len(fs) == 2, str([f.value for f in fs]))
fs[0].value, fs[1].value = "321", "654"
fs[0].on_change(None)
fs[1].on_change(None)

set_enabled(True)
check("ON MACRO isaretlendi", enable_cb().value is True)

# Auto-repeat: tus birakilmadan ikinci down yeni makro baslatmamali.
sleeps.clear(); keys.clear()
listener(SimpleNamespace(event_type="down", name="z"))
wait_macro()
first_burst = list(sleeps)
listener(SimpleNamespace(event_type="down", name="z"))
time.sleep(0.05)
check("Auto-repeat korumasi: tus birakilmadan ikinci tetik yok",
      sleeps == first_burst, f"{first_burst} vs {sleeps}")
listener(SimpleNamespace(event_type="up", name="z"))

sleeps.clear(); keys.clear()
press("z")
wait_macro()
check("Auto=On: Wait Time 1 GUI degeri makroya ulasti", sleeps[:1] == [321], str(sleeps))
check("Auto=On: Wait Time 2 GUI degeri makroya ulasti", 654 in sleeps, str(sleeps))
check("Auto=On adimlari: s tut -> 1 -> q", [k[1] for k in keys if k[0] == "down"] == ["s", "1", "q"],
      str(keys))

# ---------- 6) Alt-sekme izolasyonu (sub2 kendi degerleri) ----------
select("Backdash + 2")
fs2 = fields()
check("Alt-sekme 2 varsayilanlari 10/10", [f.value for f in fs2] == ["10", "10"], str([f.value for f in fs2]))
fs2[0].value = "77"
fs2[0].on_change(None)
set_enabled(True)
sleeps.clear(); keys.clear()
press("x")  # varsayilan hotkey X
wait_macro()
check("Alt-sekme 2 kendi wait degerini kullaniyor", sleeps[:1] == [77] and 321 not in sleeps, str(sleeps))
check("Alt-sekme 2 makrosu 2 tusunu basiyor", "2" in [k[1] for k in keys if k[0] == "down"], str(keys))

select("Backdash + 1")
check("Alt-sekme 1 degeri korunuyor (321)", fields()[0].value == "321", fields()[0].value)
sleeps.clear()
press("z")
wait_macro()
check("Alt-sekme 1 hala 321 kullaniyor", sleeps[:1] == [321], str(sleeps))

# ---------- 7) Auto Activate OFF -> styleoff makrosu + kendi wait'leri ----------
auto_popups = [c for c in walk(root) if isinstance(c, ft.PopupMenuButton)
               and has_text(c, "Auto Activate:")]
check("Auto Activate secici var", len(auto_popups) == 1)
auto_popups[0].items[1].on_click(None)  # Off
reattach()
check("Auto Activate Off oldu", has_text(root, "Off"))

fs_off = fields()
fs_off[0].value = "555"
fs_off[0].on_change(None)
sleeps.clear(); keys.clear()
press("z")
wait_macro()
check("Auto=Off: Wait Time 1 (555) makroya ulasti",
      sleeps[:2] == [20, 555] and 555 in sleeps, str(sleeps))
check("Auto=Off adimlari: 1 -> s tut -> click -> q -> 1",
      [k[1] for k in keys if k[0] in ("down", "mousedown")] == ["1", "s", "left", "q", "1"], str(keys))

# ---------- 8) HUD/overlay hotkey ANINDA guncelleniyor mu ----------
def hud_entry(name):
    try:
        with io.open(HUD, encoding="utf-8") as f:
            data = json.load(f)
        for m in data.get("macros", []):
            if m.get("name") == name:
                return m
    except Exception as ex:
        return {"error": str(ex)}
    return None


box = hotkey_box()
box.on_click(None)  # capture baslat
check("Capture modu acildi", box.content.controls[1].value == "Press a key...")
sleeps.clear(); keys.clear()
press("c")  # yeni hotkey
time.sleep(0.4)
check("Hotkey 'C' olarak kaydedildi", box.content.controls[1].value == "C",
      box.content.controls[1].value)
ent = hud_entry("Backdash + 1")
check("hud_state.json hotkey ANINDA guncellendi", ent and ent.get("hotkey") == "c", str(ent))
check("hud_state.json enabled dogru", ent and ent.get("enabled") is True, str(ent))
check("Capture sonrasi makro tetiklenmedi (kendi tusunu yemedi)", keys == [], str(keys))

press("z")  # eski hotkey artik calismamali
wait_macro()
check("Eski hotkey (Z) artik tetiklemiyor", sleeps == [], str(sleeps))
sleeps.clear()
press("c")
wait_macro()
check("Yeni hotkey (C) tetikliyor", 555 in sleeps, str(sleeps))

# capture sirasinda alt-sekme degisirse yanlis sekme ezilmesin
select("Backdash + 1")
hotkey_box().on_click(None)
select("Backdash + 3")
press("b")  # capture sahibi sub1 birakildi -> hicbir sey degismemeli
time.sleep(0.3)
ent1 = hud_entry("Backdash + 1")
check("Sekme degisince capture iptal (sub1 hotkey bozulmadi)", ent1.get("hotkey") == "c", str(ent1))

# ---------- 9) Config Apply: kismi _wait_times dict'i (eski config) ----------
tmpcfg = tempfile.mkdtemp(prefix="bd_cfg_")
cm = config_manager
old_dir = cm.CFG_DIR
cm.CFG_DIR = tmpcfg
cfg = {
    "macros": [{
        "name": "Backdash + 1", "enabled": True, "hotkey": "c", "auto_activate": True,
        "_wait_times": {"wait12": 999},  # KISMI: wait13 yok (eski/bozuk config)
    }],
    "overlay_enabled": False, "overlay_locked": True, "roblox_check": False,
    "roblox_sensitivity": 0.4,
}
with io.open(os.path.join(tmpcfg, "partial.json"), "w", encoding="utf-8") as f:
    json.dump(cfg, f)
page.snacks.clear()

cfg_tab = find(root, lambda c: getattr(c, "data", None) == "config" and getattr(c, "on_click", None))
cfg_tab[0].on_click(SimpleNamespace(control=cfg_tab[0]))
reattach()
item = [c for c in walk(root) if getattr(c, "on_click", None) and has_text(c, "partial")]
check("Config listesinde partial gorunuyor", len(item) == 1)
item[0].on_click(None)
apply_btn = [c for c in walk(root) if isinstance(c, ft.ElevatedButton) and getattr(c, "text", "") == "Apply"]
check("Apply butonu bulundu", len(apply_btn) == 1)
apply_btn[0].on_click(None)
dlg = page.opened[-1]
dlg.actions[1].on_click(None)  # onayla
reattach()
check("Apply hata vermedi", not any(str(s).startswith("Error") for s in page.snacks), str(page.snacks))

cfg_tab[0].on_click(SimpleNamespace(control=cfg_tab[0]))
bd_tab = find(root, lambda c: getattr(c, "data", None) == "backdash" and getattr(c, "on_click", None))
bd_tab[0].on_click(SimpleNamespace(control=bd_tab[0]))
reattach()
select("Backdash + 1")
fsx = fields()
check("Kismi config'teki wait12=999 alana yansidi", fsx[0].value == "999", fsx[0].value)
check("Eksik wait13 varsayilanla DOLDURULDU (KeyError yok)", fsx[1].value.isdigit(), fsx[1].value)
set_enabled(True)
sleeps.clear()
press("c")
wait_macro()
check("Kismi config sonrasi makro 999 ile calisti", sleeps[:1] == [999], str(sleeps))
check("Apply/Capture boyunca hata snack'i yok",
      not any(str(s).startswith("Error") for s in page.snacks), str(page.snacks))

# ---------- 9.5) Backdash stil secici: Style 1 / Low Ping ----------
def popup_by_text(fragment):
    matches = [c for c in walk(root) if isinstance(c, ft.PopupMenuButton)
               and has_text(c, fragment)]
    assert len(matches) == 1, f"{fragment} popup sayisi {len(matches)}"
    return matches[0]


style_popup = popup_by_text("Style:")
check("Style secici var", len(style_popup.items) == 2,
      str([i.content.value for i in style_popup.items]))
check("Varsayilan stil Style 1", has_text(style_popup, "Style 1"))
check("Style 1 wait alanlari gorunur", len(fields()) == 2, str(len(fields())))
check("Macro Settings basligi Style 1",
      has_text(root, "Macro Settings (Style 1)"))

style_popup.items[1].on_click(None)  # Low Ping
reattach()
style_popup = popup_by_text("Style:")
check("Low Ping secildi", has_text(style_popup, "Low Ping"))
check("Macro Settings basligi Low Ping",
      has_text(root, "Macro Settings (Low Ping)"))
check("Low Ping wait alanlari gizli", fields() == [], str([f.value for f in fields()]))
check("Low Ping preview S ve Q iceriyor",
      has_text(root, "S") and has_text(root, "Q"))

set_enabled(True)
sleeps.clear(); keys.clear()
press("c")
wait_macro()
check("Low Ping Auto=On adimlari: 1 -> s+q tut",
      [k[1] for k in keys if k[0] == "down"] == ["1", "s", "q"], str(keys))
check("Low Ping Auto=On sabit bekleme kullanmaz (wait alani okunmaz)",
      999 not in sleeps, str(sleeps))

popup_by_text("Auto Activate:").items[1].on_click(None)  # Off
reattach()
sleeps.clear(); keys.clear()
press("c")
wait_macro()
check("Low Ping Auto=Off adimlari: 1 -> click -> s+q -> 1",
      [k[1] for k in keys if k[0] in ("down", "mousedown")]
      == ["1", "left", "s", "q", "1"], str(keys))
check("Low Ping Auto=Off sabit 15 ms beklemeleri",
      sleeps == [20, 15, 15, 20], str(sleeps))

style_popup = popup_by_text("Style:")
style_popup.items[0].on_click(None)  # Style 1
reattach()
check("Style 1'e geri donuldu", has_text(popup_by_text("Style:"), "Style 1"))
popup_by_text("Auto Activate:").items[0].on_click(None)  # On
reattach()
check("Style 1 wait degerleri korundu (999)",
      fields() and fields()[0].value == "999", str([f.value for f in fields()]))

# ---------- 10) Acilmamis sekmeler sonradan sorunsuz kuruluyor mu ----------
for tab_name, title in (("lethal", "Lethal"), ("twist", "Twist")):
    tab_btn = find(root, lambda c, n=tab_name: getattr(c, "data", None) == n
                   and getattr(c, "on_click", None))
    check(f"{title} sekme butonu bulundu", len(tab_btn) == 1)
    tab_btn[0].on_click(SimpleNamespace(control=tab_btn[0]))
    reattach()
    check(f"{title} sekmesi Apply sonrasi kuruldu", has_text(root, title))
    check(f"{title} preview Backdash hizasinda", preview_aligned(root))

# ---------- 11) Temizlik + rapor ----------
cm.CFG_DIR = old_dir
shutil.rmtree(tmpcfg, ignore_errors=True)
if os.path.exists(HUD_BAK):
    shutil.move(HUD_BAK, HUD)

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
