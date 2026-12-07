"""Custom macro tests: state, UI, step labels, arrows, reorder, card/editor reuse."""
import os
import sys

import _bootstrap  # noqa: F401

ROOT = _bootstrap.APP_DIR
sys.path.insert(0, os.path.join(ROOT, "Macro File"))
sys.path.insert(0, ROOT)

import flet as ft

from state import AppState, CUSTOM_MACRO_LIMIT, CUSTOM_MACRO_MODES, CUSTOM_MACRO_NAME
from ui.tab_custom_macro import (
    build_custom_macro_cards,
    build_custom_macro_editor,
    _step_label,
    _step_direction,
    _clean_value,
    _RAW_DIR_LABELS,
)


# ----- test harness helpers -----
class FakePage:
    def __init__(self):
        self.overlay = []
        self.controls = []
        self.snack_bar = None

    def update(self):
        pass

    def open(self, dlg):
        self.snack_bar = dlg

    def close(self, dlg):
        pass

    def show_snack_bar(self, bar):
        self.snack_bar = bar


def find(root, pred):
    """Recursively find all controls matching pred."""
    out = []
    if pred(root):
        out.append(root)
    if hasattr(root, "controls"):
        for c in root.controls:
            out.extend(find(c, pred))
    if hasattr(root, "content") and root.content:
        out.extend(find(root.content, pred))
    return out


def texts(root):
    out = []
    if isinstance(root, ft.Text):
        out.append(root.value)
    if hasattr(root, "controls"):
        for c in root.controls:
            out.extend(texts(c))
    if hasattr(root, "content") and root.content:
        out.extend(texts(root.content))
    return out


def check(desc, cond, detail=""):
    if not cond:
        raise AssertionError(f"FAIL | {desc} -> {detail}")
    print(f"  OK  | {desc}")


def attach(root, page):
    """Simulate adding to page so dialogs can open."""
    if hasattr(page, "open"):
        pass


# ----- tests for extracted functions -----
def test_build_custom_macro_cards_returns_column():
    page = FakePage()
    state = AppState()
    macro = state.add_custom_macro()
    macro.update(name="Test Macro", hotkey="e", mode="hold", enabled=True)

    ctx = type("Ctx", (), {
        "refresh_hud": lambda: None,
        "snack": lambda m: None,
        "safe_update": lambda c: None,
        "set_tab_hooks": lambda n, **k: None,
        "begin_capture": lambda o, d: None,
        "cancel_capture": lambda o: None,
    })()

    cards_col = build_custom_macro_cards(page, state, ctx, state.custom_macros, lambda m: None, lambda m: None)
    check("build_custom_macro_cards returns ft.Column", isinstance(cards_col, ft.Column))
    check("Column has 3 sub-columns (3 cols)", len(cards_col.controls) == 3)
    check("First sub-column has 1 card", len(cards_col.controls[0].controls) == 1)


def test_build_custom_macro_editor_returns_container():
    page = FakePage()
    state = AppState()
    macro = state.add_custom_macro()
    macro.update(name="Test Macro", hotkey="e", mode="hold", enabled=True)

    ctx = type("Ctx", (), {
        "refresh_hud": lambda: None,
        "snack": lambda m: None,
        "safe_update": lambda c: None,
        "set_tab_hooks": lambda n, **k: None,
        "begin_capture": lambda o, d: None,
        "cancel_capture": lambda o: None,
    })()

    editor = build_custom_macro_editor(page, state, ctx, macro, lambda: None, lambda: None, lambda: None)
    check("build_custom_macro_editor returns ft.Container", isinstance(editor, ft.Container))


def test_step_label_raw_abbreviated():
    """Raw step labels use abbreviated direction letters."""
    step = {"type": "mouse", "kind": "raw", "raw_y": "100", "raw_x": "500", "y_dir": "up", "x_dir": "left", "step": "2"}
    label = _step_label(step)
    check("Raw label uses abbreviated dirs", label == "Mouse u:100 l:500 step:2", label)

    step2 = {"type": "mouse", "kind": "raw", "raw_y": "0", "raw_x": "0", "y_dir": "down", "x_dir": "right", "step": "1"}
    label2 = _step_label(step2)
    check("Raw label down/right abbreviated", label2 == "Mouse d:0 r:0 step:1", label2)


def test_step_label_click():
    step = {"type": "mouse", "kind": "click", "button": "left", "click_mode": "hold"}
    label = _step_label(step)
    check("Click label simple", label == "Mouse click left", label)

    step2 = {"type": "mouse", "kind": "click", "button": "right", "click_mode": "release"}
    label2 = _step_label(step2)
    check("Click right label", label2 == "Mouse click right", label2)


def test_step_label_coordinate():
    step = {"type": "mouse", "kind": "coordinate", "x": "300", "y": "500"}
    label = _step_label(step)
    check("Coordinate label", label == "Mouse x:300 y:500", label)


def test_step_label_keyboard():
    step = {"type": "keyboard", "key": "space", "action": "hold"}
    label = _step_label(step)
    check("Keyboard label with Space", label == "Keyboard Space Hold", label)

    step2 = {"type": "keyboard", "key": "q", "action": "release"}
    label2 = _step_label(step2)
    check("Keyboard label Q Release", label2 == "Keyboard Q Release", label2)


def test_step_label_wait():
    step = {"type": "wait_time", "wait_ms": "750"}
    label = _step_label(step)
    check("Wait label", label == "Wait 750 ms", label)


def test_step_direction_raw():
    step = {"type": "mouse", "kind": "raw", "y_dir": "up"}
    check("Raw up direction", _step_direction(step) == "up")

    step2 = {"type": "mouse", "kind": "raw", "y_dir": "down"}
    check("Raw down direction", _step_direction(step2) == "down")

    step3 = {"type": "mouse", "kind": "raw", "y_dir": "left"}  # not up/down
    check("Raw left returns None", _step_direction(step3) is None)


def test_step_direction_click():
    step = {"type": "mouse", "kind": "click", "click_mode": "hold"}
    check("Click hold -> down", _step_direction(step) == "down")

    step2 = {"type": "mouse", "kind": "click", "click_mode": "up"}
    check("Click up -> up", _step_direction(step2) == "up")

    step3 = {"type": "mouse", "kind": "click", "click_mode": "release"}
    check("Click release -> None", _step_direction(step3) is None)


def test_step_direction_keyboard():
    step = {"type": "keyboard", "action": "hold"}
    check("Keyboard hold -> down", _step_direction(step) == "down")

    step2 = {"type": "keyboard", "action": "up"}
    check("Keyboard up -> up", _step_direction(step2) == "up")

    step3 = {"type": "keyboard", "action": "release"}
    check("Keyboard release -> None", _step_direction(step3) is None)


def test_clean_value():
    check("clean_value strips", _clean_value("  123  ", "0") == "123")
    check("clean_value fallback", _clean_value("", "500") == "500")
    check("clean_value None fallback", _clean_value(None, "1") == "1")


if __name__ == "__main__":
    print("Running extracted function tests...")
    test_build_custom_macro_cards_returns_column()
    test_build_custom_macro_editor_returns_container()
    test_step_label_raw_abbreviated()
    test_step_label_click()
    test_step_label_coordinate()
    test_step_label_keyboard()
    test_step_label_wait()
    test_step_direction_raw()
    test_step_direction_click()
    test_step_direction_keyboard()
    test_clean_value()
    print("ALL TESTS PASSED")