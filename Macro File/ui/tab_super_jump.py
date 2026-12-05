"""Super Jump sekmesi: tek hotkey, Left/Right yon ve Style 1 / Tab Mode."""
import flet as ft

from state import (
    SUPER_JUMP_DIRECTIONS,
    SUPER_JUMP_NAME,
    SUPER_JUMP_STYLES,
    SUPER_JUMP_WAIT_KEYS,
)
from ui import theme

_STYLE1_PREVIEW = {
    "Left Dash": [
        ("key", "A"),
        ("key", "Q + Space"),
    ],
    "Right Dash": [
        ("key", "D"),
        ("key", "Q + Space"),
    ],
}

_TAB_PREVIEW = {
    "Left Dash": [
        ("key", "A"),
        ("key", "Q + Space"),
        ("key", "Mouse 540, 10"),
        ("wait", "Wait 1"),
        ("key", "Hold Mouse Left"),
    ],
    "Right Dash": [
        ("key", "D"),
        ("key", "Q + Space"),
        ("key", "Mouse 540, 10"),
        ("wait", "Wait 1"),
        ("key", "Hold Mouse Left"),
    ],
}


def build(page, state, ctx):
    def _warn_conflict():
        snack = getattr(ctx, "snack", None)
        if snack is None:
            return
        hk = (state.super_jump.get("hotkey") or "").lower()
        owners = state.hotkey_conflicts().get(hk, [])
        others = [o for o in owners if o != SUPER_JUMP_NAME]
        if others and state.super_jump.get("enabled"):
            snack(
                f"Hotkey {hk.upper()} is also used by {', '.join(others)}. "
                "Change one of them to avoid conflicts."
            )

    def on_enable_changed(e):
        state.super_jump["enabled"] = bool(e.control.value)
        ctx.refresh_hud()
        _warn_conflict()

    def _refresh_settings_preview():
        settings_area.content = _build_settings()
        theme.safe_update(settings_area)
        preview_area.content = _build_preview()
        theme.safe_update(preview_area)

    def on_style_changed(style):
        state.super_jump["style"] = style
        style_label.value = style
        theme.safe_update(style_label)
        _refresh_settings_preview()

    def on_direction_changed(direction):
        state.super_jump["direction"] = direction
        direction_label.value = direction
        theme.safe_update(direction_label)
        _refresh_settings_preview()

    def on_capture_done(owner, combo):
        st = state.super_jump
        label = combo.upper() if combo else (st.get("hotkey") or "").upper()
        hotkey_text.value = label
        theme.safe_update(hotkey_text)
        _warn_conflict()

    def start_capture(e):
        if ctx.begin_capture(SUPER_JUMP_NAME, on_capture_done):
            hotkey_text.value = "Press a key..."
            theme.safe_update(hotkey_text)

    def _build_settings():
        st = state.super_jump
        style = st.get("style", "Style 1")
        controls = [
            ft.Text(
                f"Macro Settings ({style})",
                size=15,
                weight=ft.FontWeight.BOLD,
                color="#BFBFBF",
            )
        ]
        if style == "Tab Mode":
            direction = st.get("direction", "Left Dash")
            wait_key = SUPER_JUMP_WAIT_KEYS.get(direction, "wait28")
            waits = st.setdefault("wait_times", {})

            def get_value(k=wait_key):
                try:
                    return max(0, int(waits.get(k, 1000)))
                except (TypeError, ValueError):
                    return 1000

            def set_value(value, k=wait_key):
                waits[k] = value

            controls.append(
                theme.wait_time_control("Wait Time 1", get_value, set_value)[0]
            )
        else:
            controls.append(ft.Text(
                "Fixed timings.",
                size=13,
                color=theme.DIM,
            ))
        return ft.Column(
            controls=controls,
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        )

    def _build_preview():
        st = state.super_jump
        direction = st.get("direction", "Left Dash")
        steps = (
            _TAB_PREVIEW if st.get("style") == "Tab Mode" else _STYLE1_PREVIEW
        ).get(direction)
        return theme.preview_column("Preview", steps)

    hotkey_box, hotkey_text = theme.hotkey_box(
        state.super_jump.get("hotkey", "c"), start_capture
    )
    direction_dropdown, direction_label = theme.style_dropdown(
        SUPER_JUMP_DIRECTIONS,
        state.super_jump.get("direction", "Left Dash"),
        on_direction_changed,
        label_text="Dash:",
    )
    style_dropdown, style_label = theme.style_dropdown(
        SUPER_JUMP_STYLES,
        state.super_jump.get("style", "Style 1"),
        on_style_changed,
        label_text="Style:",
    )

    settings_area = ft.Container(content=_build_settings())
    preview_area = ft.Container(content=_build_preview())

    enable_cb = ft.Checkbox(
        label="ON MACRO",
        value=state.super_jump.get("enabled", False),
        active_color=theme.ACCENT,
        label_style=ft.TextStyle(color=theme.TEXT),
        on_change=on_enable_changed,
    )

    ui = ft.Container(
        content=ft.Column(
            controls=[
                theme.page_title("Super Jump"),
                enable_cb,
                ft.Row(
                    controls=[hotkey_box, direction_dropdown, style_dropdown],
                    spacing=10,
                ),
                theme.settings_preview_row(settings_area, preview_area),
            ],
            spacing=16,
        ),
        expand=True,
        alignment=ft.alignment.top_center,
    )

    def sync():
        st = state.super_jump
        enable_cb.value = st.get("enabled", False)
        direction_label.value = st.get("direction", "Left Dash")
        style_label.value = st.get("style", "Style 1")
        hotkey_text.value = (st.get("hotkey") or "").upper()
        settings_area.content = _build_settings()
        preview_area.content = _build_preview()
        for c in (enable_cb, direction_label, style_label, hotkey_text,
                  settings_area, preview_area):
            theme.safe_update(c)

    state.subscribe(sync)
    return ui
