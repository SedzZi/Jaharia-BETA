"""Super Jump sekmesi: tek hotkey + Left/Right Dash stili."""
import flet as ft

from state import SUPER_JUMP_NAME, SUPER_JUMP_STYLES
from ui import theme

_PREVIEW_STEPS = {
    "Left Dash": [
        ("key", "A"),
        ("wait", "5 ms"),
        ("key", "Space"),
        ("key", "Q"),
        ("wait", "10 ms"),
    ],
    "Right Dash": [
        ("key", "D"),
        ("wait", "5 ms"),
        ("key", "Space"),
        ("key", "Q"),
        ("wait", "10 ms"),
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

    def on_style_changed(style):
        state.super_jump["style"] = style
        dropdown_label.value = style
        theme.safe_update(dropdown_label)
        preview_area.content = build_preview()
        theme.safe_update(preview_area)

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

    def build_preview():
        style = state.super_jump.get("style", "Left Dash")
        return theme.preview_column("Preview", _PREVIEW_STEPS.get(style))

    hotkey_box, hotkey_text = theme.hotkey_box(
        state.super_jump.get("hotkey", "c"), start_capture
    )
    dropdown, dropdown_label = theme.style_dropdown(
        SUPER_JUMP_STYLES,
        state.super_jump.get("style", "Left Dash"),
        on_style_changed,
    )

    preview_area = ft.Container(
        content=build_preview(),
        margin=ft.margin.only(left=40),
    )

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
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[hotkey_box, dropdown],
                                    spacing=10,
                                ),
                                ft.Text(
                                    "Fixed 5 ms / 10 ms timings. "
                                    "Use the style selector for left or right.",
                                    size=13,
                                    color=theme.DIM,
                                ),
                            ],
                            spacing=16,
                            horizontal_alignment=ft.CrossAxisAlignment.START,
                        ),
                        preview_area,
                    ],
                    alignment=ft.MainAxisAlignment.START,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=10,
                ),
            ],
            spacing=16,
        ),
        expand=True,
        alignment=ft.alignment.top_center,
    )

    def sync():
        st = state.super_jump
        enable_cb.value = st.get("enabled", False)
        dropdown_label.value = st.get("style", "Left Dash")
        hotkey_text.value = (st.get("hotkey") or "").upper()
        preview_area.content = build_preview()
        for c in (enable_cb, dropdown_label, hotkey_text, preview_area):
            theme.safe_update(c)

    state.subscribe(sync)
    return ui
