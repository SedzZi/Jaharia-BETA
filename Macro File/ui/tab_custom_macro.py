"""Custom Macro sekmesi: 15 kart, ekleme, silme ve tam sayfa ayar editoru."""
import os
import subprocess
import sys

import flet as ft

from state import CUSTOM_MACRO_LIMIT, CUSTOM_MACRO_MODES, CUSTOM_MACRO_NAME
from ui import theme

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _pythonw_executable():
    """Prefer pythonw.exe so the calculator opens without a console window."""
    exe = sys.executable
    if os.path.basename(exe).lower() == "python.exe":
        candidate = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(candidate):
            return candidate
    return exe

_COLUMNS = 3
_ROWS = 5
_CARD_WIDTH = 200
_CARD_HEIGHT = 76
_MODE_LABELS = {"hold": "Hold", "once": "Once"}
_STEP_LABELS = {"mouse": "Mouse", "keyboard": "Keyboard", "wait_time": "Wait Time"}
_ACTION_LABELS = {"hold": "Hold", "up": "Up", "release": "Release"}
_RAW_DIR_LABELS = {"up": "u", "down": "d", "left": "l", "right": "r"}
_KEY_ORDER = (
    "q", "w", "e", "r", "a", "s", "d", "f", "b", "z", "x", "c", "v",
    "space", "shift", "ctrl",
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "0",
)
_KEY_LABELS = {
    "space": "Space",
    "shift": "Shift",
    "ctrl": "Ctrl",
}
_KEYBOARD_STEP_DEFAULTS = {"key": "q", "action": "release"}
_WAIT_STEP_DEFAULTS = {"wait_ms": "500"}
_MOUSE_STEP_DEFAULTS = {
    "kind": "coordinate",
    "x": "0",
    "y": "0",
    "raw_x": "0",
    "raw_y": "0",
    "x_dir": "right",
    "y_dir": "down",
    "step": "1",
    "step_wait": "0",
    "button": "left",
    "click_mode": "release",
}


# ------------------------------------------------------------ Shared Helpers

def _icon_button(icon, tooltip, data, on_click):
    return ft.Container(
        content=ft.Icon(icon, size=16, color=theme.MUTED),
        width=26,
        height=26,
        alignment=ft.alignment.center,
        border_radius=6,
        tooltip=tooltip,
        data=data,
        ink=True,
        on_click=on_click,
    )


def _hover_card(e):
    hovered = str(getattr(e, "data", "")).lower() == "true"
    e.control.border = ft.border.all(1, theme.ACCENT if hovered else "#262626")
    theme.safe_update(e.control)


def _make_toggle_box(macro, on_toggle):
    active = bool(macro.get("enabled"))
    return ft.Container(
        data=f"custom_macro_switch:{macro['id']}",
        width=34,
        height=18,
        border_radius=9,
        bgcolor=theme.ACCENT if active else "#333333",
        padding=ft.padding.all(2),
        alignment=(ft.alignment.center_right if active
                   else ft.alignment.center_left),
        ink=True,
        on_click=lambda e, m=macro: on_toggle(m, e),
        content=ft.Container(
            width=14,
            height=14,
            border_radius=7,
            bgcolor="#FFFFFF",
        ),
    )


def _make_card(macro, on_click, on_delete, on_toggle):
    name = macro.get("name") or "New Macro"
    hotkey = (macro.get("hotkey") or "").upper() or "No hotkey"
    mode = _MODE_LABELS.get(macro.get("mode"), "Once")
    card_box = ft.Container(
        data=f"custom_macro_card:{macro['id']}",
        width=_CARD_WIDTH,
        height=_CARD_HEIGHT,
        padding=ft.padding.symmetric(horizontal=10, vertical=8),
        bgcolor="#141414",
        border=ft.border.all(1, "#262626"),
        border_radius=10,
        on_hover=_hover_card,
    )
    card_box.content = ft.Column(
        spacing=6,
        controls=[
            ft.Row(
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        expand=True,
                        content=ft.Text(
                            name,
                            size=13,
                            color="#EAEAEA",
                            weight=ft.FontWeight.W_600,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ),
                    _make_toggle_box(macro, on_toggle),
                ],
            ),
            ft.Row(
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        content=ft.Text(hotkey, size=10, color="#B8B8B8"),
                        bgcolor="#222222",
                        border_radius=4,
                        padding=ft.padding.symmetric(horizontal=6, vertical=2),
                    ),
                    ft.Text(mode, size=10, color=theme.DIM),
                    ft.Container(expand=True),
                    _icon_button(
                        ft.Icons.SETTINGS,
                        "Settings",
                        f"custom_macro_settings:{macro['id']}",
                        lambda e, m=macro: on_click(m),
                    ),
                    _icon_button(
                        ft.Icons.DELETE_OUTLINE,
                        "Delete",
                        f"custom_macro_delete:{macro['id']}",
                        lambda e, m=macro: on_delete(m),
                    ),
                ],
            ),
        ],
    )
    return card_box


def _step_int(value, fallback=1):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return fallback
    return number if number > 0 else fallback


def _clean_value(value, fallback):
    text = str(value if value is not None else "").strip()
    return text or fallback


def _step_label(step):
    """Adim listesinde gorunen kisa aciklama (ayarlarin ozeti)."""
    kind = step.get("type")
    if kind == "mouse":
        mouse_kind = step.get("kind") or "coordinate"
        if mouse_kind == "raw":
            y_dir = step.get("y_dir") or "down"
            x_dir = step.get("x_dir") or "right"
            return (
                f"Mouse {_RAW_DIR_LABELS.get(y_dir, y_dir)}:"
                f"{_clean_value(step.get('raw_y'), '0')} "
                f"{_RAW_DIR_LABELS.get(x_dir, x_dir)}:"
                f"{_clean_value(step.get('raw_x'), '0')} "
                f"step:{_clean_value(step.get('step'), '1')}"
            )
        if mouse_kind == "click":
            return f"Mouse click {step.get('button') or 'left'}"
        return (
            f"Mouse x:{_clean_value(step.get('x'), '0')} "
            f"y:{_clean_value(step.get('y'), '0')}"
        )
    if kind == "keyboard":
        key = _clean_value(step.get("key"), "q").lower()
        key_label = _KEY_LABELS.get(key, key.upper())
        action = step.get("action") or "release"
        return f"Keyboard {key_label} {_ACTION_LABELS.get(action, 'Release')}"
    if kind == "wait_time":
        return f"Wait {_clean_value(step.get('wait_ms'), '500')} ms"
    return "Step"


def _step_direction(step):
    """Adim bir yon bildiriyorsa 'up' / 'down' dondurur (ok isareti icin)."""
    kind = step.get("type")
    if kind == "mouse":
        mouse_kind = step.get("kind") or "coordinate"
        if mouse_kind == "raw":
            direction = step.get("y_dir") or "down"
            return direction if direction in ("up", "down") else None
        if mouse_kind == "click":
            action = step.get("click_mode") or "release"
            return {"up": "up", "hold": "down"}.get(action)
    if kind == "keyboard":
        action = step.get("action") or "release"
        return {"up": "up", "hold": "down"}.get(action)
    return None


# ------------------------------------------------------------ Kart Grid (Reusable)

def build_custom_macro_cards(page, state, ctx, macros_list, on_card_click, on_card_delete):
    """
    Custom macro kart grid'ini olusturur.
    Args:
        page: flet Page
        state: AppState
        ctx: context namespace (refresh_hud, snack, safe_update, set_tab_hooks, begin_capture, cancel_capture)
        macros_list: list of macro dicts (state.custom_macros)
        on_card_click: callback(macro) -> opens editor
        on_card_delete: callback(macro) -> shows delete confirmation
    Returns: ft.Column with 3 sub-columns (the grid)
    """
    def snack(msg):
        bar = ft.SnackBar(ft.Text(msg))
        try:
            if hasattr(page, "show_snack_bar"):
                page.show_snack_bar(bar)
            elif hasattr(page, "open"):
                page.open(bar)
            else:
                page.overlay.append(bar)
                bar.open = True
                page.update()
        except Exception as exc:
            print(f"[custom] snack gosterilemedi: {exc}")

    def open_dialog(dlg):
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            dlg.open = True
            page.update()

    def close_dialog(dlg):
        if hasattr(page, "close"):
            page.close(dlg)
        else:
            dlg.open = False
            page.update()

    def on_toggle(macro, e):
        macro["enabled"] = not bool(macro.get("enabled"))
        box = e.control
        box.bgcolor = theme.ACCENT if macro["enabled"] else "#333333"
        box.alignment = (ft.alignment.center_right if macro["enabled"]
                         else ft.alignment.center_left)
        theme.safe_update(box)
        ctx.refresh_hud()

    def open_delete(macro):
        def do_delete(e):
            close_dialog(dlg)
            if state.remove_custom_macro(macro["id"]):
                rebuild()
                ctx.refresh_hud()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#1E1E1E",
            title=ft.Text("Delete macro", color=theme.TEXT,
                          weight=ft.FontWeight.W_600),
            content=ft.Text(
                f"Delete macro '{macro.get('name') or 'New Macro'}' "
                "permanently?\nThis cannot be undone.",
                color="#B0B0B0",
            ),
            actions=[
                ft.TextButton("Cancel",
                              on_click=lambda e: close_dialog(dlg),
                              style=ft.ButtonStyle(color=theme.MUTED)),
                ft.ElevatedButton(
                    "Delete",
                    data="custom_macro_delete_confirm",
                    bgcolor=theme.ACCENT,
                    color="#0D0D0A",
                    on_click=do_delete,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        open_dialog(dlg)

    columns = [
        ft.Column(
            data=f"custom_macro_column:{i}",
            width=_CARD_WIDTH,
            spacing=8,
        )
        for i in range(_COLUMNS)
    ]

    def rebuild():
        groups = [[] for _ in range(_COLUMNS)]
        for i, macro in enumerate(macros_list):
            groups[min(i // _ROWS, _COLUMNS - 1)].append(
                _make_card(macro, on_card_click, on_card_delete, on_toggle)
            )
        for i, column in enumerate(columns):
            column.controls = groups[i]
            theme.safe_update(column)

    rebuild()
    return ft.Row(
        controls=columns,
        spacing=10,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )


# ------------------------------------------------------------ Editor (Reusable)

def build_custom_macro_editor(page, state, ctx, macro, on_save, on_discard, on_exit):
    """
    Custom macro tam sayfa editorunu olusturur.
    Args:
        page: flet Page
        state: AppState
        ctx: context namespace (refresh_hud, snack, safe_update, set_tab_hooks, begin_capture, cancel_capture)
        macro: the macro dict to edit (from state.custom_macros)
        on_save: callback() -> saves macro, returns True if valid
        on_discard: callback() -> discards changes
        on_exit: callback() -> handles exit (checks dirty, shows dialog if needed)
    Returns: ft.Container (the editor view)
    """
    def snack(msg):
        bar = ft.SnackBar(ft.Text(msg))
        try:
            if hasattr(page, "show_snack_bar"):
                page.show_snack_bar(bar)
            elif hasattr(page, "open"):
                page.open(bar)
            else:
                page.overlay.append(bar)
                bar.open = True
                page.update()
        except Exception as exc:
            print(f"[custom] snack gosterilemedi: {exc}")

    def open_dialog(dlg):
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            dlg.open = True
            page.update()

    def close_dialog(dlg):
        if hasattr(page, "close"):
            page.close(dlg)
        else:
            dlg.open = False
            page.update()

    original = {
        "name": macro.get("name") or "New Macro",
        "hotkey": macro.get("hotkey") or "",
        "mode": macro.get("mode") or "once",
        "steps": [dict(step) for step in (macro.get("steps") or [])],
    }
    work = {
        "name": original["name"],
        "hotkey": original["hotkey"],
        "mode": original["mode"],
        "steps": [dict(step) for step in original["steps"]],
    }
    warn = {"dialog": None}

    def save():
        name = ((name_field.value if name_field is not None
                 else work.get("name")) or "").strip()
        if not name:
            snack("Please enter a macro name")
            return False
        if state.custom_name_taken(name, exclude_id=macro["id"]):
            snack(f"Another macro is already named '{name}'")
            return False
        macro["name"] = name
        macro["hotkey"] = str(work.get("hotkey") or "")
        mode = work.get("mode")
        if mode in CUSTOM_MACRO_MODES:
            macro["mode"] = mode
        macro["steps"] = [dict(step) for step in (work.get("steps") or [])]
        ctx.refresh_hud()
        return True

    def on_save_handler(e):
        if save():
            on_save()

    def on_discard_handler(e):
        close_dialog(warn["dialog"])
        on_discard()

    def on_save_exit_handler(e):
        if not save():
            close_dialog(warn["dialog"])
            return
        close_dialog(warn["dialog"])
        on_exit()

    def on_exit_handler(e):
        dirty = (
            work.get("name") != original["name"]
            or work.get("hotkey") != original["hotkey"]
            or work.get("mode") != original["mode"]
            or work.get("steps") != original["steps"]
        )
        if not dirty:
            on_exit()
            return
        warn["dialog"] = ft.AlertDialog(
            modal=True,
            bgcolor="#1E1E1E",
            title=ft.Text("Unsaved changes", color=theme.TEXT,
                          weight=ft.FontWeight.W_600),
            content=ft.Text(
                "This macro has unsaved changes.\n"
                "Exit without saving, or save and exit?",
                color="#B0B0B0",
            ),
            actions=[
                ft.TextButton(
                    "Exit",
                    data="custom_macro_discard",
                    on_click=on_discard_handler,
                    style=ft.ButtonStyle(color=theme.MUTED),
                ),
                ft.ElevatedButton(
                    "Save & Exit",
                    data="custom_macro_save_exit",
                    bgcolor=theme.ACCENT,
                    color="#0D0D0A",
                    on_click=on_save_exit_handler,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        open_dialog(warn["dialog"])

    def on_capture_done(owner, combo):
        if combo:
            work["hotkey"] = combo
        hotkey_text.value = (work.get("hotkey") or "").upper()
        theme.safe_update(hotkey_text)

    def start_capture(e):
        owner = state.custom_macro_owner(macro["id"])
        if ctx.begin_capture(owner, on_capture_done, target=work):
            hotkey_text.value = "Press a key..."
            theme.safe_update(hotkey_text)

    def on_mode_change(e):
        work["mode"] = radios.value

    name_field = ft.TextField(
        value=work["name"],
        data="custom_macro_name",
        label="Macro Name",
        width=200,
        height=42,
        text_size=13,
        text_style=ft.TextStyle(color="#CFCFCF"),
        border_color=theme.FIELD_BORDER,
        bgcolor=theme.FIELD_BG,
        content_padding=ft.padding.symmetric(horizontal=10, vertical=8),
        on_change=lambda e: work.__setitem__("name", name_field.value),
    )
    hotkey_box, hotkey_text = theme.hotkey_box(
        work["hotkey"], start_capture, width=170, height=42
    )
    hotkey_box.data = "custom_macro_hotkey"

    radios = ft.RadioGroup(
        data="custom_macro_mode",
        value=work["mode"],
        on_change=on_mode_change,
        content=ft.Row(
            spacing=14,
            tight=True,
            controls=[
                ft.Radio(value="hold", label="Hold",
                         active_color=theme.ACCENT),
                ft.Radio(value="once", label="Once",
                         active_color=theme.ACCENT),
            ],
        ),
    )

    step_state = {"selected": None}
    steps_list = ft.ReorderableListView(
        data="custom_macro_steps",
        item_extent=44,
        padding=0,
        expand=True,
        show_default_drag_handles=False,
        on_reorder=lambda e: reorder_step(e),
    )
    step_settings = ft.Container(
        data="custom_macro_step_settings",
        expand=True,
        padding=ft.padding.all(16),
        border=ft.border.all(1, "#242424"),
        border_radius=10,
    )

    def field(label, data, value, step, key, width=170):
        control = ft.TextField(
            value=str(value),
            data=data,
            label=label,
            width=width,
            height=42,
            text_size=13,
            text_style=ft.TextStyle(color="#CFCFCF"),
            border_color=theme.FIELD_BORDER,
            bgcolor=theme.FIELD_BG,
            content_padding=ft.padding.symmetric(
                horizontal=10, vertical=8
            ),
        )

        def on_change(e):
            step[key] = control.value
            render_steps()

        control.on_change = on_change
        return control

    def radio_group(data, value, options, step, key):
        group = ft.RadioGroup(
            data=data,
            value=value,
            content=ft.Row(
                spacing=14,
                tight=True,
                controls=[
                    ft.Radio(value=val, label=label,
                             active_color=theme.ACCENT)
                    for val, label in options
                ],
            ),
        )

        def on_change(e):
            step[key] = group.value
            render_steps()

        group.on_change = on_change
        return group

    def build_coordinate(step):
        return ft.Column(
            spacing=10,
            controls=[
                field("X", "custom_macro_mouse_x",
                      step.get("x", "0"), step, "x"),
                field("Y", "custom_macro_mouse_y",
                      step.get("y", "0"), step, "y"),
            ],
        )

    def build_raw(step):
        y_value = field("Value", "custom_macro_raw_y_value",
                        step.get("raw_y", "0"), step, "raw_y")
        y_dir = radio_group(
            "custom_macro_raw_y_dir",
            step.get("y_dir", "down"),
            [("up", "Up"), ("down", "Down")],
            step, "y_dir",
        )
        x_value = field("Value", "custom_macro_raw_x_value",
                        step.get("raw_x", "0"), step, "raw_x")
        x_dir = radio_group(
            "custom_macro_raw_x_dir",
            step.get("x_dir", "right"),
            [("left", "Left"), ("right", "Right")],
            step, "x_dir",
        )
        step_value = field("Step", "custom_macro_raw_step",
                           step.get("step", "1"), step, "step", width=120)
        wait_value = field("Step Wait", "custom_macro_raw_step_wait",
                           step.get("step_wait", "0"), step,
                           "step_wait", width=120)
        wait_box = ft.Container(
            data="custom_macro_raw_step_wait_box",
            visible=_step_int(step.get("step", "1")) > 1,
            content=wait_value,
        )

        def on_step_change(e):
            raw = str(step_value.value or "").strip()
            if not raw.isdigit() or raw == "0":
                raw = "1"
                step_value.value = "1"
                theme.safe_update(step_value)
            step["step"] = raw
            wait_box.visible = _step_int(raw) > 1
            theme.safe_update(wait_box)
            render_steps()

        step_value.on_change = on_step_change
        return ft.Column(
            spacing=10,
            controls=[y_value, y_dir, x_value, x_dir,
                      step_value, wait_box],
        )

    def build_click(step):
        button = radio_group(
            "custom_macro_click_button",
            step.get("button", "left"),
            [("left", "Left"), ("right", "Right")],
            step, "button",
        )
        action = radio_group(
            "custom_macro_click_mode",
            step.get("click_mode", "release"),
            [("hold", "Hold"), ("up", "Up"), ("release", "Release")],
            step, "click_mode",
        )
        return ft.Column(spacing=10, controls=[button, action])

    def build_keyboard(step):
        dropdown = ft.Dropdown(
            data="custom_macro_keyboard_key",
            label="Key",
            value=step.get("key") or "q",
            width=170,
            text_size=13,
            text_style=ft.TextStyle(color="#CFCFCF"),
            border_color=theme.FIELD_BORDER,
            bgcolor=theme.FIELD_BG,
            content_padding=ft.padding.symmetric(
                horizontal=10, vertical=8
            ),
            options=[
                ft.dropdown.Option(key=key,
                                   text=_KEY_LABELS.get(key, key.upper()))
                for key in _KEY_ORDER
            ],
        )

        def on_key_change(e):
            step["key"] = dropdown.value
            render_steps()

        dropdown.on_change = on_key_change
        action = radio_group(
            "custom_macro_keyboard_action",
            step.get("action", "release"),
            [("hold", "Hold"), ("up", "Up"), ("release", "Release")],
            step, "action",
        )
        return ft.Column(spacing=10, controls=[dropdown, action])

    def build_wait(step):
        return ft.Column(
            spacing=10,
            controls=[
                field("Wait (ms)", "custom_macro_wait_value",
                      step.get("wait_ms", "500"), step, "wait_ms"),
            ],
        )

    def build_mouse_body(step):
        kind = step.get("kind") or "coordinate"
        if kind == "raw":
            return build_raw(step)
        if kind == "click":
            return build_click(step)
        return build_coordinate(step)

    def build_mouse(step):
        body = ft.Container()

        def refresh_body():
            body.content = build_mouse_body(step)
            theme.safe_update(body)

        kind_group = ft.RadioGroup(
            data="custom_macro_mouse_kind",
            value=step.get("kind") or "coordinate",
            content=ft.Row(
                spacing=16,
                tight=True,
                controls=[
                    ft.Radio(value="coordinate", label="Coordinate",
                             active_color=theme.ACCENT),
                    ft.Radio(value="raw", label="Raw",
                             active_color=theme.ACCENT),
                    ft.Radio(value="click", label="Click",
                             active_color=theme.ACCENT),
                ],
            ),
        )

        def on_kind_change(e):
            step["kind"] = kind_group.value or "coordinate"
            refresh_body()
            render_steps()

        kind_group.on_change = on_kind_change
        body.content = build_mouse_body(step)
        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=14,
            controls=[kind_group, body],
        )

    def select_step(index):
        if not (0 <= index < len(work["steps"])):
            return
        step_state["selected"] = index
        step = work["steps"][index]
        kind = step.get("type")
        if kind == "mouse":
            step_settings.content = build_mouse(step)
        elif kind == "keyboard":
            step_settings.content = build_keyboard(step)
        elif kind == "wait_time":
            step_settings.content = build_wait(step)
        else:
            step_settings.content = None
        theme.safe_update(step_settings)
        render_steps()

    def delete_step(index):
        if not (0 <= index < len(work["steps"])):
            return
        selected = step_state["selected"]
        work["steps"].pop(index)
        if selected is None or index == selected:
            step_state["selected"] = None
            step_settings.content = None
            theme.safe_update(step_settings)
        elif index < selected:
            select_step(selected - 1)
            return
        render_steps()

    def reorder_step(e):
        old = getattr(e, "old_index", None)
        new = getattr(e, "new_index", None)
        steps = work["steps"]
        if old is None or new is None or not (0 <= old < len(steps)):
            return
        moved = steps.pop(old)
        new = max(0, min(int(new), len(steps)))
        steps.insert(new, moved)
        step_state["selected"] = new
        select_step(new)

    def step_row(index, step):
        selected = step_state["selected"] == index
        direction = _step_direction(step)
        direction_icon = ft.Container(
            width=20,
            height=26,
            alignment=ft.alignment.center,
            content=(
                ft.Icon(
                    (ft.Icons.ARROW_UPWARD if direction == "up"
                     else ft.Icons.ARROW_DOWNWARD),
                    size=15,
                    color=theme.ACCENT,
                    data=f"custom_macro_step_dir:{index}",
                    tooltip="Up" if direction == "up" else "Down",
                )
                if direction else None
            ),
        )
        drag_handle = ft.ReorderableDraggable(
            index=index,
            content=_icon_button(
                ft.Icons.DRAG_INDICATOR,
                "Drag to reorder",
                f"custom_macro_step_drag:{index}",
                None,
            ),
        )
        return ft.Container(
            data=f"custom_macro_step:{index}",
            height=38,
            padding=ft.padding.symmetric(horizontal=12),
            border_radius=8,
            bgcolor="#1B2A26" if selected else "#161616",
            border=ft.border.all(
                1, theme.ACCENT if selected else "#262626"
            ),
            alignment=ft.alignment.center_left,
            ink=True,
            on_click=lambda e, i=index: select_step(i),
            content=ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(str(index + 1), size=13, color=theme.ACCENT,
                            weight=ft.FontWeight.BOLD, width=20),
                    ft.Text(
                        _step_label(step),
                        size=12,
                        color=theme.TEXT,
                        expand=True,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    direction_icon,
                    _icon_button(
                        ft.Icons.DELETE_OUTLINE,
                        "Delete step",
                        f"custom_macro_step_delete:{index}",
                        lambda e, i=index: delete_step(i),
                    ),
                    drag_handle,
                ],
            ),
        )

    def render_steps():
        steps_list.controls = [
            step_row(i, step) for i, step in enumerate(work["steps"])
        ]
        theme.safe_update(steps_list)

    def add_step(kind):
        if kind == "mouse":
            step = {"type": "mouse"}
            step.update(_MOUSE_STEP_DEFAULTS)
        elif kind == "keyboard":
            step = {"type": "keyboard"}
            step.update(_KEYBOARD_STEP_DEFAULTS)
        elif kind == "wait_time":
            step = {"type": "wait_time"}
            step.update(_WAIT_STEP_DEFAULTS)
        else:
            step = {"type": kind}
        work["steps"].append(step)
        select_step(len(work["steps"]) - 1)

    step_buttons = [
        ft.ElevatedButton(
            _STEP_LABELS[kind],
            data=f"custom_macro_step_add:{kind}",
            height=34,
            bgcolor="#1C1C1C",
            color=theme.TEXT,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=8),
                padding=ft.padding.symmetric(horizontal=16, vertical=6),
            ),
            on_click=lambda e, k=kind: add_step(k),
        )
        for kind in ("mouse", "keyboard", "wait_time")
    ]
    render_steps()

    editor_view = ft.Container(
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=14,
            controls=[
                ft.Row(
                    spacing=18,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        name_field,
                        hotkey_box,
                        radios,
                    ],
                ),
                ft.Row(spacing=8, controls=step_buttons),
                ft.Row(
                    expand=True,
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Container(
                            data="custom_macro_steps_box",
                            expand=True,
                            padding=ft.padding.only(right=8),
                            content=steps_list,
                        ),
                        step_settings,
                    ],
                ),
                ft.Container(
                    alignment=ft.alignment.bottom_right,
                    padding=ft.padding.only(right=4, bottom=2),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        spacing=10,
                        controls=[
                            ft.ElevatedButton(
                                "Exit",
                                data="custom_macro_exit",
                                bgcolor="#242424",
                                color=theme.MUTED,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(
                                        radius=8
                                    ),
                                ),
                                on_click=on_exit_handler,
                            ),
                            ft.ElevatedButton(
                                "Save",
                                data="custom_macro_save",
                                bgcolor=theme.ACCENT,
                                color="#0D0D0A",
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(
                                        radius=8
                                    ),
                                ),
                                on_click=on_save_handler,
                            ),
                        ],
                    ),
                ),
            ],
        ),
    )
    return editor_view


# ------------------------------------------------------------ Original build() wrapper

def build(page, state, ctx):
    def snack(msg):
        bar = ft.SnackBar(ft.Text(msg))
        try:
            if hasattr(page, "show_snack_bar"):
                page.show_snack_bar(bar)
            elif hasattr(page, "open"):
                page.open(bar)
            else:
                page.overlay.append(bar)
                bar.open = True
                page.update()
        except Exception as exc:
            print(f"[custom] snack gosterilemedi: {exc}")

    def open_dialog(dlg):
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            dlg.open = True
            page.update()

    def close_dialog(dlg):
        if hasattr(page, "close"):
            page.close(dlg)
        else:
            dlg.open = False
            page.update()

    editor_state = {"open": False, "owner": None}

    def open_editor(macro):
        if editor_state["open"]:
            return
        editor_state["open"] = True
        editor_state["owner"] = state.custom_macro_owner(macro["id"])

        def close_editor():
            if not editor_state["open"]:
                return
            editor_state["open"] = False
            editor_state["owner"] = None
            cancel = getattr(ctx, "cancel_capture", None)
            if cancel is not None:
                cancel(state.custom_macro_owner(macro["id"]))
            root.content = list_view
            theme.safe_update(root)

        # Use the reusable editor - it handles save/discard/exit internally
        editor_container = build_custom_macro_editor(
            page, state, ctx, macro,
            on_save=lambda: (close_editor(), state.notify()),
            on_discard=lambda: close_editor(),
            on_exit=lambda: close_editor(),
        )
        root.content = editor_container
        theme.safe_update(root)

    def on_toggle(macro, e):
        macro["enabled"] = not bool(macro.get("enabled"))
        box = e.control
        box.bgcolor = theme.ACCENT if macro["enabled"] else "#333333"
        box.alignment = (ft.alignment.center_right if macro["enabled"]
                         else ft.alignment.center_left)
        theme.safe_update(box)
        ctx.refresh_hud()

    # Use reusable card grid
    cards_grid = build_custom_macro_cards(
        page, state, ctx, state.custom_macros,
        on_card_click=lambda m: open_editor(m),
        on_card_delete=lambda m: open_delete(m),
    )

    def open_delete(macro):
        def do_delete(e):
            close_dialog(dlg)
            if state.remove_custom_macro(macro["id"]):
                rebuild_cards()
                ctx.refresh_hud()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#1E1E1E",
            title=ft.Text("Delete macro", color=theme.TEXT,
                          weight=ft.FontWeight.W_600),
            content=ft.Text(
                f"Delete macro '{macro.get('name') or 'New Macro'}' "
                "permanently?\nThis cannot be undone.",
                color="#B0B0B0",
            ),
            actions=[
                ft.TextButton("Cancel",
                              on_click=lambda e: close_dialog(dlg),
                              style=ft.ButtonStyle(color=theme.MUTED)),
                ft.ElevatedButton(
                    "Delete",
                    data="custom_macro_delete_confirm",
                    bgcolor=theme.ACCENT,
                    color="#0D0D0A",
                    on_click=do_delete,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        open_dialog(dlg)

    def rebuild_cards():
        nonlocal cards_grid
        # The cards_grid is a Column with 3 sub-columns
        # We need to rebuild the cards in those columns
        groups = [[] for _ in range(_COLUMNS)]
        for i, macro in enumerate(state.custom_macros):
            groups[min(i // _ROWS, _COLUMNS - 1)].append(
                build_card(macro, open_editor, open_delete)
            )
        for i, column in enumerate(cards_grid.controls):
            column.controls = groups[i]
            theme.safe_update(column)

    def build_card(macro, on_click, on_delete):
        return _make_card(macro, on_click, on_delete, on_toggle)

    def _hover_card(e):
        hovered = str(getattr(e, "data", "")).lower() == "true"
        e.control.border = ft.border.all(1, theme.ACCENT if hovered else "#262626")
        theme.safe_update(e.control)

    def open_calculator(e):
        path = os.path.join(BASE, "calculator.py")
        if not os.path.exists(path):
            snack("Calculator file not found")
            return
        try:
            subprocess.Popen([_pythonw_executable(), path], cwd=BASE)
        except Exception as exc:
            snack(f"Could not open calculator: {exc}")

    calculator_btn = ft.ElevatedButton(
        "Calculator",
        data="custom_macro_calculator",
        width=110,
        height=36,
        bgcolor="#1E1E1E",
        color=theme.TEXT,
        tooltip="Open sensitivity calculator",
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=8),
            padding=ft.padding.symmetric(horizontal=10, vertical=6),
        ),
        on_click=open_calculator,
    )

    add_btn = ft.ElevatedButton(
        "+ Add Macro",
        data="custom_macro_add",
        width=110,
        height=36,
        bgcolor=theme.ACCENT,
        color="#0D0D0A",
        tooltip="Add Macro",
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=8),
            padding=ft.padding.symmetric(horizontal=10, vertical=6),
        ),
        on_click=lambda e: (
            state.add_custom_macro() is not None and (rebuild_cards(), ctx.refresh_hud())
        ),
    )

    list_view = ft.Column(
        controls=[
            ft.Row(
                spacing=8,
                controls=[
                    theme.page_title(CUSTOM_MACRO_NAME),
                    ft.Container(expand=True),
                    calculator_btn,
                    add_btn,
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            cards_grid,
        ],
        spacing=14,
    )

    root = ft.Container(
        content=list_view,
        expand=True,
        alignment=ft.alignment.top_center,
    )

    def on_hide():
        if editor_state["open"]:
            cancel = getattr(ctx, "cancel_capture", None)
            owner = editor_state.get("owner")
            if cancel is not None and owner is not None:
                cancel(owner)

    register = getattr(ctx, "set_tab_hooks", None)
    if register is not None:
        register("custom_macro", on_hide=on_hide)

    def sync():
        rebuild_cards()

    rebuild_cards()
    state.subscribe(sync)
    return root