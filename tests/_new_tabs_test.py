"""Side Front Dash ve Hit x Jump sekmeleri testi.

Makro sirasi, state/config, hotkey dagitimi ve sekme arayuzunu dogrular.
Gercek tusa/mouse'a DOKUNMAZ; motor ve klavye katmani stub'lanir.
"""
import sys
from contextlib import contextmanager
from types import SimpleNamespace

import _bootstrap  # noqa: F401

import flet as ft
import engine.macros as M
from state import AppState

FAILED = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


# ------------------------------------------------------------- makro sirasi
events = []


@contextmanager
def rec_hold(*names):
    for name in names:
        events.append(("down", name))
    try:
        yield
    finally:
        for name in reversed(names):
            events.append(("up", name))


def rec_press(name, hold_ms=20):
    events.append(("tap", name))


def rec_sleep(ms):
    events.append(("sleep", ms))


M.hold = rec_hold
M.press_key = rec_press
M.sleep_ms = rec_sleep


def run(fn):
    events.clear()
    fn()
    return list(events)


check("Side Front Dash sol makrosu var", hasattr(M, "sidefrontdashleft"))
check("Side Front Dash sag makrosu var", hasattr(M, "sidefrontdashright"))
check("Hit x Jump makrosu var", hasattr(M, "hitxjump"))

if hasattr(M, "sidefrontdashleft"):
    expected_left = [
        ("tap", "q"), ("down", "a"), ("sleep", 5), ("tap", "q"), ("up", "a"),
    ]
    check("Side Front Dash sol sirasi", run(M.sidefrontdashleft) == expected_left,
          str(run(M.sidefrontdashleft)))

    expected_right = [
        ("tap", "q"), ("down", "d"), ("sleep", 5), ("tap", "q"), ("up", "d"),
    ]
    check("Side Front Dash sag sirasi", run(M.sidefrontdashright) == expected_right,
          str(run(M.sidefrontdashright)))

if hasattr(M, "hitxjump"):
    expected_hit = [
        ("down", "mouse_left"), ("sleep", M.WAIT_TIMES["wait30"]),
        ("down", "space"), ("sleep", 10),
        ("up", "space"), ("up", "mouse_left"),
    ]
    check("Hit x Jump sirasi", run(M.hitxjump) == expected_hit,
          str(run(M.hitxjump)))

check("Side Front Dash yon tablosu",
      getattr(M, "SIDE_FRONT_DASH_MACROS", {}).get("Left Dash") is
      getattr(M, "sidefrontdashleft", None)
      and getattr(M, "SIDE_FRONT_DASH_MACROS", {}).get("Right Dash") is
      getattr(M, "sidefrontdashright", None))

# -------------------------------------------------------------------- state
s = AppState()
check("Side Front Dash varsayilanlari",
      getattr(s, "side_front_dash", None) == {
          "enabled": False,
          "hotkey": "g",
          "direction": "Left Dash",
      },
      str(getattr(s, "side_front_dash", None)))
check("Hit x Jump varsayilanlari",
      getattr(s, "hit_x_jump", None) == {
          "enabled": False,
          "hotkey": "h",
          "wait_times": {"wait30": M.WAIT_TIMES["wait30"]},
      },
      str(getattr(s, "hit_x_jump", None)))
check("owner_names yeni sekmeleri iceriyor",
      "Side Front Dash" in s.owner_names() and "Hit x Jump" in s.owner_names(),
      str(s.owner_names()))
check("macro_settings yeni sekmeleri donduruyor",
      s.macro_settings("Side Front Dash") is s.side_front_dash
      and s.macro_settings("Hit x Jump") is s.hit_x_jump)

s.from_dict({
    "macros": [
        {"name": "Side Front Dash", "enabled": True, "hotkey": "j",
         "direction": "Right Dash"},
        {"name": "Hit x Jump", "enabled": True, "hotkey": "k",
         "_wait_times": {"wait30": 123}},
    ],
})
check("Side Front Dash config yuklendi",
      s.side_front_dash["enabled"] is True
      and s.side_front_dash["hotkey"] == "j"
      and s.side_front_dash["direction"] == "Right Dash",
      str(s.side_front_dash))
check("Hit x Jump config yuklendi",
      s.hit_x_jump["enabled"] is True
      and s.hit_x_jump["hotkey"] == "k"
      and s.hit_x_jump["wait_times"]["wait30"] == 123,
      str(s.hit_x_jump))

by_name = {m["name"]: m for m in s.to_dict()["macros"]}
check("to_dict Side Front Dash", by_name["Side Front Dash"]["direction"] == "Right Dash",
      str(by_name["Side Front Dash"]))
check("to_dict Hit x Jump wait", by_name["Hit x Jump"]["_wait_times"] == {"wait30": 123},
      str(by_name["Hit x Jump"]))

s.from_dict({"macros": [{"name": "Side Front Dash", "direction": "Bogus"}]})
check("Gecersiz yon varsayilana duser",
      s.side_front_dash["direction"] == "Left Dash", str(s.side_front_dash))

# ------------------------------------------------------------------ hotkeys
import hotkeys


class StubKeyboard:
    def hook(self, cb, *a, **k):
        pass

    def is_pressed(self, key):
        return False


hotkeys.keyboard = StubKeyboard()
runs = []
M.run_macro = lambda fn: runs.append(fn.__name__)

hs = AppState()
hs.roblox_check = False
hs.side_front_dash.update(enabled=True, hotkey="j", direction="Right Dash")
hs.hit_x_jump.update(enabled=True, hotkey="k")
hs.hit_x_jump["wait_times"]["wait30"] = 77
h = hotkeys.HotkeyManager(hs)


def trigger(key):
    runs.clear()
    h._trigger(key)
    return runs[-1] if runs else None


check("Side Front Dash sag hotkey", trigger("j") == "sidefrontdashright")
hs.side_front_dash["direction"] = "Left Dash"
check("Side Front Dash sol hotkey", trigger("j") == "sidefrontdashleft")
check("Hit x Jump hotkey", trigger("k") == "hitxjump")
check("Hit x Jump wait30 uygulandi", M.WAIT_TIMES["wait30"] == 77,
      str(M.WAIT_TIMES["wait30"]))

hs.side_front_dash["enabled"] = False
check("Kapali Side Front Dash tetiklenmez", trigger("j") is None)
hs.macros_on = False
check("Master kapaliyken Hit x Jump calismaz", trigger("k") is None)

# ----------------------------------------------------------------------- UI
class FakePage:
    def __init__(self):
        self.title = ""
        self.bgcolor = None
        self.padding = None
        self.margin = None
        self.window = SimpleNamespace()
        self.overlay = []
        self.roots = []
        self.snacks = []

    def add(self, *controls):
        for c in controls:
            attach(c, self)
            self.roots.append(c)

    def update(self, *a, **k):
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
        and c.controls[0].width == 390
        and has_text(c.controls[1], "Preview")
    ]
    return len(rows) == 1


import main as app_main

page = FakePage()
app_main.main(page)
root = page.roots[0]

side_btn = find(root, lambda c: getattr(c, "data", None) == "side_front_dash"
                and getattr(c, "on_click", None))
hit_btn = find(root, lambda c: getattr(c, "data", None) == "hit_x_jump"
               and getattr(c, "on_click", None))
check("Side Front Dash sekme butonu var", len(side_btn) == 1)
check("Hit x Jump sekme butonu var", len(hit_btn) == 1)

if side_btn:
    side_btn[0].on_click(SimpleNamespace(control=side_btn[0]))
    attach(root, page)
    check("Side Front Dash basligi var", has_text(root, "Side Front Dash"))
    check("Side Front Dash varsayilan hotkey G", has_text(root, "G"))
    check("Side Front Dash yon secimi var",
          any(isinstance(c, ft.PopupMenuButton) and has_text(c, "Dash:")
              for c in walk(root)))
    check("Side Front Dash preview hizali", preview_aligned(root))
    check("Side Front Dash wait alani yok",
          not any(isinstance(c, ft.TextField) for c in walk(root)))

if hit_btn:
    hit_btn[0].on_click(SimpleNamespace(control=hit_btn[0]))
    attach(root, page)
    check("Hit x Jump basligi var", has_text(root, "Hit x Jump"))
    check("Hit x Jump varsayilan hotkey H", has_text(root, "H"))
    fields = [c for c in walk(root) if isinstance(c, ft.TextField)]
    check("Hit x Jump tek wait alani gosterir", len(fields) == 1,
          str([f.value for f in fields]))
    check("Hit x Jump varsayilan wait 50", fields and fields[0].value == "50",
          str([f.value for f in fields]))
    check("Hit x Jump preview hizali", preview_aligned(root))
    check("Hit x Jump preview adimlari var",
          has_text(root, "Hold Mouse Left") and has_text(root, "Space"))

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
