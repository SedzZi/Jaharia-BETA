"""Twist sekmesi."""
import flet as ft

from state import STYLES, TWIST_NAME, TWIST_WAIT_KEYS
from ui import theme

_PREVIEW_STEPS = {
    "Dash Style 1": [
        ("key", "Q"),
        ("wait", "Wait 1"),
        ("key", "Flick"),
        ("wait", "Wait 2"),
        ("key", "Flick"),
        ("wait", "Wait 3"),
        ("key", "Flick"),
    ],
    "Dash Style 2": [
        ("key", "Q"),
        ("wait", "Wait 1"),
        ("key", "Flick"),
        ("wait", "Wait 2"),
        ("key", "Flick"),
        ("wait", "Wait 3"),
        ("key", "Flick"),
    ],
    "Dash Style 3": [
        ("key", "Q"),
        ("key", "Flick"),
        ("wait", "Wait 1"),
        ("key", "Flick"),
    ],
}


def build(page, state, ctx):
    def on_enable_changed(e):
        state.twist["enabled"] = bool(e.control.value)
        ctx.refresh_hud()

    def on_style_changed(style):
        state.twist["style"] = style
        dropdown_label.value = style
        theme.safe_update(dropdown_label)
        settings_area.content = build_settings()
        theme.safe_update(settings_area)
        preview_area.content = build_preview()
        theme.safe_update(preview_area)

    def on_capture_done(owner, combo):
        label = combo.upper() if combo else (state.twist.get("hotkey") or "").upper()
        hotkey_text.value = label
        theme.safe_update(hotkey_text)

    def start_capture(e):
        if ctx.begin_capture(TWIST_NAME, on_capture_done):
            hotkey_text.value = "Press a key..."
            theme.safe_update(hotkey_text)

    def build_settings():
        style = state.twist.get("style", "Dash Style 1")
        keys = TWIST_WAIT_KEYS.get(style, ())
        waits = state.twist.setdefault("wait_times", {}).setdefault(style, {})

        controls = [
            ft.Text(
                f"Macro Settings ({style})",
                size=15,
                weight=ft.FontWeight.BOLD,
                color="#BFBFBF",
            )
        ]
        for i, key in enumerate(keys, start=1):
            def get_value(k=key):
                try:
                    return max(0, int(waits.get(k, 0)))
                except (TypeError, ValueError):
                    return 0

            def set_value(value, k=key):
                waits[k] = value

            controls.append(
                theme.wait_time_control(f"Wait Time {i}", get_value, set_value)[0]
            )
        return ft.Column(controls=controls, spacing=16)

    def build_preview():
        style = state.twist.get("style", "Dash Style 1")
        return theme.preview_column("Preview", _PREVIEW_STEPS.get(style))

    hotkey_box, hotkey_text = theme.hotkey_box(
        state.twist.get("hotkey", "e"), start_capture
    )
    dropdown, dropdown_label = theme.style_dropdown(
        STYLES, state.twist.get("style", "Dash Style 1"), on_style_changed
    )

    settings_area = ft.Container(content=build_settings())
    preview_area = ft.Container(
        content=build_preview(),
        margin=ft.margin.only(left=40),
    )

    enable_cb = ft.Checkbox(
        label="ON MACRO",
        value=state.twist.get("enabled", False),
        active_color=theme.ACCENT,
        label_style=ft.TextStyle(color=theme.TEXT),
        on_change=on_enable_changed,
    )

    ui = ft.Container(
        content=ft.Column(
            controls=[
                theme.page_title("Twist"),
                enable_cb,
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[hotkey_box, dropdown],
                                    spacing=10,
                                ),
                                ft.Container(height=4),
                                settings_area,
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
        st = state.twist
        enable_cb.value = st.get("enabled", False)
        dropdown_label.value = st.get("style", "Dash Style 1")
        hotkey_text.value = (st.get("hotkey") or "").upper()
        settings_area.content = build_settings()
        preview_area.content = build_preview()
        for c in (enable_cb, dropdown_label, hotkey_text, settings_area, preview_area):
            theme.safe_update(c)

    state.subscribe(sync)
    return ui
