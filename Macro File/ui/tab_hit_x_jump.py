"""Hit x Jump sekmesi: tek hotkey ve tek wait ayari."""
import flet as ft

from state import HIT_X_JUMP_NAME, HIT_X_JUMP_WAIT_KEYS
from ui import theme

_PREVIEW = [
    ("key", "Click"),
    ("wait", "Wait 1"),
    ("key", "Space"),
]


def build(page, state, ctx):
    def _warn_conflict():
        snack = getattr(ctx, "snack", None)
        if snack is None:
            return
        hk = (state.hit_x_jump.get("hotkey") or "").lower()
        owners = state.hotkey_conflicts().get(hk, [])
        others = [o for o in owners if o != HIT_X_JUMP_NAME]
        if others and state.hit_x_jump.get("enabled"):
            snack(
                f"Hotkey {hk.upper()} is also used by {', '.join(others)}. "
                "Change one of them to avoid conflicts."
            )

    def on_enable_changed(e):
        state.hit_x_jump["enabled"] = bool(e.control.value)
        ctx.refresh_hud()
        _warn_conflict()

    def on_capture_done(owner, combo):
        st = state.hit_x_jump
        label = combo.upper() if combo else (st.get("hotkey") or "").upper()
        hotkey_text.value = label
        theme.safe_update(hotkey_text)
        _warn_conflict()

    def start_capture(e):
        if ctx.begin_capture(HIT_X_JUMP_NAME, on_capture_done):
            hotkey_text.value = "Press a key..."
            theme.safe_update(hotkey_text)

    def _build_settings():
        wait_key = HIT_X_JUMP_WAIT_KEYS[0]
        waits = state.hit_x_jump.setdefault("wait_times", {})

        def get_value():
            try:
                return max(0, int(waits.get(wait_key, 50)))
            except (TypeError, ValueError):
                return 50

        def set_value(value):
            waits[wait_key] = value

        return ft.Column(
            controls=[
                ft.Text(
                    "Macro Settings",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color="#BFBFBF",
                ),
                theme.wait_time_control("Wait Time 1", get_value, set_value)[0],
            ],
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        )

    hotkey_box, hotkey_text = theme.hotkey_box(
        state.hit_x_jump.get("hotkey", "h"), start_capture
    )

    settings_area = ft.Container(content=_build_settings())
    preview_area = ft.Container(content=theme.preview_column("Preview", _PREVIEW))

    enable_cb = ft.Checkbox(
        label="ON MACRO",
        value=state.hit_x_jump.get("enabled", False),
        active_color=theme.ACCENT,
        label_style=ft.TextStyle(color=theme.TEXT),
        on_change=on_enable_changed,
    )

    ui = ft.Container(
        content=ft.Column(
            controls=[
                theme.page_title("Hit x Jump"),
                enable_cb,
                ft.Row(controls=[hotkey_box], spacing=10),
                theme.settings_preview_row(settings_area, preview_area),
            ],
            spacing=16,
        ),
        expand=True,
        alignment=ft.alignment.top_center,
    )

    def sync():
        st = state.hit_x_jump
        enable_cb.value = st.get("enabled", False)
        hotkey_text.value = (st.get("hotkey") or "").upper()
        settings_area.content = _build_settings()
        for c in (enable_cb, hotkey_text, settings_area):
            theme.safe_update(c)

    state.subscribe(sync)
    return ui
