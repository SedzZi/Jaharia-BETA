"""Low Ping ve Super Jump makro govdelerinin olay sirasi testi."""
import sys
from contextlib import contextmanager

import _bootstrap  # noqa: F401
import engine.macros as M

FAILED = []
events = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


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


def rec_xy(x, y, *a, **k):
    events.append(("xy", (x, y)))


M.hold = rec_hold
M.press_key = rec_press
M.sleep_ms = rec_sleep
M.mouse_moveXY = rec_xy


def run(fn):
    events.clear()
    fn()
    return list(events)


for n in (1, 2, 3, 4):
    num = str(n)
    expected = [
        ("down", num), ("up", num),
        ("down", "s"), ("down", "q"), ("up", "q"), ("up", "s"),
    ]
    got = run(getattr(M, f"backdash{n}low"))
    check(f"Backdash {n} Low Ping On", got == expected, str(got))

    expected_off = [
        ("tap", num), ("sleep", 15),
        ("down", "mouse_left"), ("up", "mouse_left"),
        ("down", "s"), ("down", "q"), ("up", "q"), ("up", "s"),
        ("sleep", 15), ("tap", num),
    ]
    got = run(getattr(M, f"backdash{n}lowstyleoff"))
    check(f"Backdash {n} Low Ping Off", got == expected_off, str(got))

expected_left = [
    ("down", "a"), ("sleep", 2), ("down", "q"), ("down", "space"),
    ("tap", "q"), ("sleep", 10),
    ("up", "space"), ("up", "q"), ("up", "a"),
]
check("Super Jump Style 1 Left Dash", run(M.superjumpleft) == expected_left,
      str(run(M.superjumpleft)))

expected_right = [
    ("down", "d"), ("sleep", 2), ("down", "q"), ("down", "space"),
    ("tap", "q"), ("sleep", 10),
    ("up", "space"), ("up", "q"), ("up", "d"),
]
check("Super Jump Style 1 Right Dash", run(M.superjumpright) == expected_right,
      str(run(M.superjumpright)))

expected_tab_left = [
    ("down", "a"), ("sleep", 3),
    ("down", "q"), ("down", "space"), ("sleep", 30),
    ("xy", (540, 10)),
    ("down", "mouse_left"), ("sleep", M.WAIT_TIMES["wait28"]),
    ("up", "mouse_left"),
    ("up", "space"), ("up", "q"), ("up", "a"),
]
check("Super Jump Tab Mode Left Dash",
      run(M.superjumplefttab) == expected_tab_left,
      str(run(M.superjumplefttab)))

expected_tab_right = [
    ("down", "d"), ("sleep", 3),
    ("down", "q"), ("down", "space"), ("sleep", 30),
    ("xy", (540, 10)),
    ("down", "mouse_left"), ("sleep", M.WAIT_TIMES["wait29"]),
    ("up", "mouse_left"),
    ("up", "space"), ("up", "q"), ("up", "d"),
]
check("Super Jump Tab Mode Right Dash",
      run(M.superjumprighttab) == expected_tab_right,
      str(run(M.superjumprighttab)))

for n in (1, 2, 3, 4):
    name = f"Backdash + {n}"
    check(f"Low On tablosu {name}",
          M.BACKDASH_LOW_MACROS_ON[name].__name__ == f"backdash{n}low")
    check(f"Low Off tablosu {name}",
          M.BACKDASH_LOW_MACROS_OFF[name].__name__ == f"backdash{n}lowstyleoff")

check("Super Jump Style 1 tablosu Left Dash",
      M.SUPER_JUMP_STYLE1_MACROS["Left Dash"].__name__ == "superjumpleft")
check("Super Jump Style 1 tablosu Right Dash",
      M.SUPER_JUMP_STYLE1_MACROS["Right Dash"].__name__ == "superjumpright")
check("Super Jump Tab Mode tablosu Left Dash",
      M.SUPER_JUMP_TAB_MACROS["Left Dash"].__name__ == "superjumplefttab")
check("Super Jump Tab Mode tablosu Right Dash",
      M.SUPER_JUMP_TAB_MACROS["Right Dash"].__name__ == "superjumprighttab")

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
