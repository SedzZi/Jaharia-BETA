"""Side Front Dash sekmesi: tek hotkey ve Left/Right yon secimi."""
import flet as ft

from state import (
    SIDE_FRONT_DASH_DIRECTIONS,
    SIDE_FRONT_DASH_NAME,
)
from ui import theme

_PREVIEW = {
    "Left Dash": [
        ("key", "Q"),
        ("key", "A"),
        ("key", "Q"),
    ],
    "Right Dash": [
        ("key", "Q"),
        ("key", "D"),
        ("key", "Q"),
    ],
}


def build(page, state, ctx):
    def _warn_conflict():
        snack = getattr(ctx, "snack", None)
        if snack is None:
            return
        hk = (state.side_front_dash.get("hotkey") or "").lower()
        owners = state.hotkey_conflicts().get(hk, [])
        others = [o for o in owners if o != SIDE_FRONT_DASH_NAME]
        if others and state.side_front_dash.get("enabled"):
            snack(
                f"Hotkey {hk.upper()} is also used by {', '.join(others)}. "
                "Change one of them to avoid conflicts."
            )

    def on_enable_changed(e):
        state.side_front_dash["enabled"] = bool(e.control.value)
        ctx.refresh_hud()
        _warn_conflict()

    def on_direction_changed(direction):
        state.side_front_dash["direction"] = direction
        direction_label.value = direction
        theme.safe_update(direction_label)
        preview_area.content = _build_preview()
        theme.safe_update(preview_area)

    def on_capture_done(owner, combo):
        st = state.side_front_dash
        label = combo.upper() if combo else (st.get("hotkey") or "").upper()
        hotkey_text.value = label
        theme.safe_update(hotkey_text)
        _warn_conflict()

    def start_capture(e):
        if ctx.begin_capture(SIDE_FRONT_DASH_NAME, on_capture_done):
            hotkey_text.value = "Press a key..."
            theme.safe_update(hotkey_text)

    def _build_settings():
        return ft.Column(
            controls=[
                ft.Text(
                    "Macro Settings",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color="#BFBFBF",
                ),
                ft.Text(
                    "Fixed timings.",
                    size=13,
                    color=theme.DIM,
                ),
            ],
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        )

    def _build_preview():
        direction = state.side_front_dash.get("direction", "Left Dash")
        return theme.preview_column("Preview", _PREVIEW.get(direction))

    hotkey_box, hotkey_text = theme.hotkey_box(
        state.side_front_dash.get("hotkey", "g"), start_capture
    )
    direction_dropdown, direction_label = theme.style_dropdown(
        SIDE_FRONT_DASH_DIRECTIONS,
        state.side_front_dash.get("direction", "Left Dash"),
        on_direction_changed,
        label_text="Dash:",
    )

    settings_area = ft.Container(content=_build_settings())
    preview_area = ft.Container(content=_build_preview())

    enable_cb = ft.Checkbox(
        label="ON MACRO",
        value=state.side_front_dash.get("enabled", False),
        active_color=theme.ACCENT,
        label_style=ft.TextStyle(color=theme.TEXT),
        on_change=on_enable_changed,
    )

    ui = ft.Container(
        content=ft.Column(
            controls=[
                theme.page_title("Side Front Dash"),
                enable_cb,
                ft.Row(
                    controls=[hotkey_box, direction_dropdown],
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
        st = state.side_front_dash
        enable_cb.value = st.get("enabled", False)
        direction_label.value = st.get("direction", "Left Dash")
        hotkey_text.value = (st.get("hotkey") or "").upper()
        preview_area.content = _build_preview()
        for c in (enable_cb, direction_label, hotkey_text, preview_area):
            theme.safe_update(c)

    state.subscribe(sync)
    return ui
