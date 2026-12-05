"""General sekmesi."""
import flet as ft

from state import MACRO_TOGGLE_NAME
from ui import theme


def build(page, state, ctx):
    def on_toggle_capture_done(owner, combo):
        label = combo.upper() if combo else (state.macro_toggle_hotkey or "").upper()
        toggle_hotkey_text.value = label
        theme.safe_update(toggle_hotkey_text)

    def start_toggle_capture(e):
        if ctx.begin_capture(MACRO_TOGGLE_NAME, on_toggle_capture_done):
            toggle_hotkey_text.value = "Press a key..."
            theme.safe_update(toggle_hotkey_text)

    def on_sens_changed(e):
        # Edit kutusuna HER yazista hesaplayici calisir.
        state.set_sensitivity(sens_field.value)

    def on_roblox_check_changed(e):
        state.roblox_check = bool(e.control.value)
        ctx.refresh_hud()

    def on_overlay_changed(e):
        state.overlay_enabled = bool(e.control.value)
        overlay_btn.visible = state.overlay_enabled
        theme.safe_update(overlay_btn)
        ctx.refresh_hud()

    def toggle_overlay_lock(e):
        state.overlay_locked = not state.overlay_locked
        overlay_btn_text.value = "LOCKED" if state.overlay_locked else "FREE"
        theme.safe_update(overlay_btn_text)
        ctx.refresh_hud()

    overlay_btn_text = ft.Text(
        "LOCKED" if state.overlay_locked else "FREE",
        size=12,
        weight=ft.FontWeight.BOLD,
        color=theme.ACCENT,
    )

    overlay_btn = ft.Container(
        content=overlay_btn_text,
        visible=state.overlay_enabled,
        padding=ft.padding.only(left=10, right=10, top=6, bottom=6),
        border_radius=6,
        border=ft.border.all(1, theme.ACCENT),
        ink=True,
        on_click=toggle_overlay_lock,
        animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
    )

    sens_field = ft.TextField(
        value=str(state.roblox_sensitivity),
        width=110,
        height=44,
        text_align=ft.TextAlign.CENTER,
        input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9.]*$"),
        text_style=ft.TextStyle(color="#CFCFCF"),
        border_color=theme.FIELD_BORDER,
        bgcolor=theme.FIELD_BG,
        content_padding=ft.padding.only(top=14),
        on_change=on_sens_changed,
    )

    toggle_hotkey_box, toggle_hotkey_text = theme.hotkey_box(
        state.macro_toggle_hotkey, start_toggle_capture, width=150
    )

    roblox_cb = ft.Checkbox(
        label="Roblox Check",
        value=state.roblox_check,
        active_color=theme.ACCENT,
        label_style=ft.TextStyle(color=theme.TEXT),
        on_change=on_roblox_check_changed,
    )

    overlay_cb = ft.Checkbox(
        label="Overlay",
        value=state.overlay_enabled,
        active_color=theme.ACCENT,
        label_style=ft.TextStyle(color=theme.TEXT),
        on_change=on_overlay_changed,
    )

    ui = ft.Container(
        content=ft.Column(
            controls=[
                theme.page_title("General"),
                ft.Row(
                    controls=[
                        ft.Text("Roblox Sensitivity :", size=14, color=theme.MUTED),
                        sens_field,
                    ],
                    spacing=10,
                ),
                ft.Row(
                    controls=[
                        ft.Text("Macro Toggle Buton :", size=14, color=theme.MUTED),
                        toggle_hotkey_box,
                    ],
                    spacing=10,
                ),
                roblox_cb,
                ft.Row(
                    controls=[
                        overlay_cb,
                        overlay_btn,
                    ],
                    spacing=10,
                ),
            ],
            spacing=16,
        ),
        expand=True,
        alignment=ft.alignment.top_center,
    )

    def sync():
        sens_field.value = str(state.roblox_sensitivity)
        toggle_hotkey_text.value = (state.macro_toggle_hotkey or "").upper()
        roblox_cb.value = state.roblox_check
        overlay_cb.value = state.overlay_enabled
        overlay_btn.visible = state.overlay_enabled
        overlay_btn_text.value = "LOCKED" if state.overlay_locked else "FREE"
        for c in (
            sens_field, toggle_hotkey_text, roblox_cb,
            overlay_cb, overlay_btn, overlay_btn_text,
        ):
            theme.safe_update(c)

    state.subscribe(sync)
    return ui
