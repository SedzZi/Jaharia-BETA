"""Backdash Cancel sekmesi (4 alt-sekme)."""
import flet as ft

from state import BACKDASH_STYLE_OPTIONS, BACKDASH_SUBS, BACKDASH_WAIT_KEYS
from ui import theme

_BACKDASH_NUMS = {
    "Backdash + 1": "1", "Backdash + 2": "2",
    "Backdash + 3": "3", "Backdash + 4": "4",
}


def build(page, state, ctx):
    active = {"name": BACKDASH_SUBS[0]}

    def _current(name=None):
        return state.backdash[name or active["name"]]

    def _warn_conflict(owner):
        snack = getattr(ctx, "snack", None)
        if snack is None:
            return
        st = state.macro_settings(owner)
        hk = (st.get("hotkey") or "").lower()
        others = [o for o in state.hotkey_conflicts().get(hk, [])
                  if o != owner]
        if others and st.get("enabled"):
            snack(
                f"Hotkey {hk.upper()} is also used by {', '.join(others)}. "
                "Change one of them to avoid conflicts."
            )

    def on_enable_changed(e):
        _current()["enabled"] = bool(e.control.value)
        ctx.refresh_hud()
        _warn_conflict(active["name"])

    def on_capture_done(owner, combo):
        st = state.backdash.get(owner)
        if st is None:
            return
        label = combo.upper() if combo else (st.get("hotkey") or "").upper()
        if owner == active["name"]:
            hotkey_text.value = label
            theme.safe_update(hotkey_text)
        _warn_conflict(owner)

    def start_capture(e):
        name = active["name"]
        if ctx.begin_capture(name, on_capture_done):
            hotkey_text.value = "Press a key..."
            theme.safe_update(hotkey_text)

    def _wait_dict():
        st = _current()
        waits = st.setdefault("wait_times", {})
        auto_keys, off_keys = BACKDASH_WAIT_KEYS[active["name"]]
        for k in auto_keys + off_keys:
            try:
                waits[k] = max(0, int(waits.get(k, 10)))
            except (TypeError, ValueError):
                waits[k] = 10
        return waits

    def _build_settings():
        st = _current()
        controls = [
            ft.Text(
                "Macro Settings",
                size=15,
                weight=ft.FontWeight.BOLD,
                color="#BFBFBF",
            )
        ]
        if st.get("style") == "Low Ping":
            controls.append(ft.Text(
                "Low Ping uses fixed hold timings.\n"
                "Wait Time controls are not used for this style.",
                size=13,
                color=theme.DIM,
            ))
            return ft.Column(
                controls=controls,
                spacing=16,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            )

        auto_keys, off_keys = BACKDASH_WAIT_KEYS[active["name"]]
        waits = _wait_dict()
        keys = auto_keys if st.get("auto_activate", True) else off_keys

        for i, key in enumerate(keys, start=1):
            def get_value(k=key):
                try:
                    return max(0, int(waits.get(k, 10)))
                except (TypeError, ValueError):
                    return 10

            def set_value(value, k=key):
                waits[k] = value

            controls.append(
                theme.wait_time_control(f"Wait Time {i}", get_value, set_value)[0]
            )
        return ft.Column(
            controls=controls,
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        )

    def _build_preview():
        st = _current()
        num = _BACKDASH_NUMS[active["name"]]
        if st.get("style") == "Low Ping":
            if st.get("auto_activate", True):
                steps = [
                    ("key", num),
                    ("key", "S"),
                    ("key", "Q"),
                ]
            else:
                steps = [
                    ("key", num),
                    ("key", "Click"),
                    ("key", "S"),
                    ("key", "Q"),
                    ("key", num),
                ]
            return theme.preview_column("Preview", steps)
        if st.get("auto_activate", True):
            steps = [
                ("key", "S"),
                ("wait", "Wait 1"),
                ("key", num),
                ("wait", "Wait 2"),
                ("key", "Q"),
            ]
        else:
            steps = [
                ("key", num),
                ("key", "S"),
                ("wait", "Wait 1"),
                ("key", "Click"),
                ("wait", "Wait 2"),
                ("key", "Q"),
                ("key", num),
            ]
        return theme.preview_column("Preview", steps)

    def _set_auto(val):
        _current()["auto_activate"] = bool(val)
        auto_label.value = "On" if val else "Off"
        theme.safe_update(auto_label)
        settings_area.content = _build_settings()
        theme.safe_update(settings_area)
        preview_area.content = _build_preview()
        theme.safe_update(preview_area)

    def _set_style(val):
        _current()["style"] = val
        style_label.value = val
        theme.safe_update(style_label)
        settings_area.content = _build_settings()
        theme.safe_update(settings_area)
        preview_area.content = _build_preview()
        theme.safe_update(preview_area)

    hotkey_box, hotkey_text = theme.hotkey_box(
        _current().get("hotkey", "s"), start_capture
    )

    auto_label = ft.Text(
        "On" if _current().get("auto_activate", True) else "Off",
        size=14,
        color="#CFCFCF",
    )

    auto_popup = ft.PopupMenuButton(
        content=ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text("Auto Activate:", size=14, color=theme.MUTED),
                    auto_label,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            width=190,
            height=44,
            border=ft.border.all(1, theme.FIELD_BORDER),
            border_radius=6,
            bgcolor=theme.FIELD_BG,
            padding=ft.padding.only(left=10, right=10),
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        ),
        items=[
            ft.PopupMenuItem(
                content=ft.Text("On", size=14, color="#CFCFCF"),
                on_click=lambda e: _set_auto(True),
            ),
            ft.PopupMenuItem(
                content=ft.Text("Off", size=14, color="#CFCFCF"),
                on_click=lambda e: _set_auto(False),
            ),
        ],
        bgcolor="#1E1E1E",
        menu_position=ft.PopupMenuPosition.UNDER,
        tooltip="",
    )

    style_popup, style_label = theme.style_dropdown(
        BACKDASH_STYLE_OPTIONS,
        _current().get("style", "Style 1"),
        _set_style,
        label_text="Style:",
    )

    settings_area = ft.Container(content=_build_settings())
    preview_area = ft.Container(
        content=_build_preview(),
        margin=ft.margin.only(left=40),
    )

    def _refresh_active_ui():
        st = _current()
        enable_cb.value = st.get("enabled", False)
        hotkey_text.value = (st.get("hotkey") or "s").upper()
        auto_label.value = "On" if st.get("auto_activate", True) else "Off"
        style_label.value = st.get("style", "Style 1")
        settings_area.content = _build_settings()
        preview_area.content = _build_preview()
        for c in (enable_cb, hotkey_text, auto_label, style_label,
                  settings_area, preview_area):
            theme.safe_update(c)

    def _select_sub(name):
        for other in BACKDASH_SUBS:
            if other != name:
                ctx.cancel_capture(other)
        active["name"] = name
        _refresh_active_ui()
        for b in sub_buttons:
            is_active = b.data == name
            b.bgcolor = "#1E1E1E" if is_active else None
            b.content.color = "#FFFFFF" if is_active else "#8A8A9A"
            b.content.weight = (
                ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL
            )
            theme.safe_update(b)

    def _make_sub_btn(name):
        is_active = name == active["name"]
        btn = ft.Container(
            data=name,
            bgcolor="#1E1E1E" if is_active else None,
            padding=ft.padding.only(left=12, right=12, top=8, bottom=8),
            border_radius=6,
            ink=True,
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            on_click=lambda e, n=name: _select_sub(n),
            content=ft.Text(
                name,
                size=13,
                color="#FFFFFF" if is_active else "#8A8A9A",
                weight=ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL,
            ),
        )

        def on_hover(e, b=btn):
            b.bgcolor = (
                "#1E1E1E" if b.data == active["name"]
                else ("#1A1A1A" if e.data == "true" else None)
            )
            theme.safe_update(b)

        btn.on_hover = on_hover
        return btn

    sub_buttons = [_make_sub_btn(n) for n in BACKDASH_SUBS]

    enable_cb = ft.Checkbox(
        label="ON MACRO",
        value=_current().get("enabled", False),
        active_color=theme.ACCENT,
        label_style=ft.TextStyle(color=theme.TEXT),
        on_change=on_enable_changed,
    )

    ui = ft.Container(
        content=ft.Column(
            controls=[
                theme.page_title("Backdash Cancel"),
                ft.Row(controls=sub_buttons, spacing=8),
                enable_cb,
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[hotkey_box, auto_popup, style_popup],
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
        alignment=ft.alignment.top_left,
    )

    _refresh_active_ui()
    state.subscribe(_refresh_active_ui)
    return ui
