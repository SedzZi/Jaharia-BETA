"""Low Ping ve Super Jump makro govdelerinin olay sirasi testi."""
import sys
from contextlib import contextmanager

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


M.hold = rec_hold
M.press_key = rec_press
M.sleep_ms = rec_sleep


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
        ("tap", num), ("sleep", 10),
        ("down", "mouse_left"), ("up", "mouse_left"),
        ("down", "s"), ("down", "q"), ("up", "q"), ("up", "s"),
        ("sleep", 10), ("tap", num),
    ]
    got = run(getattr(M, f"backdash{n}lowstyleoff"))
    check(f"Backdash {n} Low Ping Off", got == expected_off, str(got))

expected_left = [
    ("down", "a"), ("sleep", 5), ("down", "space"), ("tap", "q"),
    ("sleep", 10), ("up", "space"), ("up", "a"),
]
check("Super Jump Left Dash", run(M.superjumpleft) == expected_left,
      str(run(M.superjumpleft)))

expected_right = [
    ("down", "d"), ("sleep", 5), ("down", "space"), ("tap", "q"),
    ("sleep", 10), ("up", "space"), ("up", "d"),
]
check("Super Jump Right Dash", run(M.superjumpright) == expected_right,
      str(run(M.superjumpright)))

for n in (1, 2, 3, 4):
    name = f"Backdash + {n}"
    check(f"Low On tablosu {name}",
          M.BACKDASH_LOW_MACROS_ON[name].__name__ == f"backdash{n}low")
    check(f"Low Off tablosu {name}",
          M.BACKDASH_LOW_MACROS_OFF[name].__name__ == f"backdash{n}lowstyleoff")

check("Super Jump tablosu Left Dash",
      M.SUPER_JUMP_MACROS["Left Dash"].__name__ == "superjumpleft")
check("Super Jump tablosu Right Dash",
      M.SUPER_JUMP_MACROS["Right Dash"].__name__ == "superjumpright")

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
