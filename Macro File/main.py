"""Jaharia uygulama girisi: pencere, sol menu, sekme gecisi."""
import atexit
import os
import threading
from types import SimpleNamespace

import flet as ft

import hud_bridge
from engine.input import release_all, winmm
from hotkeys import HotkeyManager
from state import AppState
from ui import theme
from ui import (
    tab_backdash,
    tab_config,
    tab_custom_macro,
    tab_general,
    tab_hit_x_jump,
    tab_lethal,
    tab_side_front_dash,
    tab_super_jump,
    tab_twist,
)

BASE = os.path.dirname(os.path.abspath(__file__))

_TABS = {
    "general": tab_general.build,
    "config": tab_config.build,
    "lethal": tab_lethal.build,
    "twist": tab_twist.build,
    "super_jump": tab_super_jump.build,
    "side_front_dash": tab_side_front_dash.build,
    "hit_x_jump": tab_hit_x_jump.build,
    "backdash": tab_backdash.build,
    "custom_macro": tab_custom_macro.build,
}


def gather_config(state):
    """State'i config dict'ine cevir; overlay'in guncel konumunu ekle."""
    cfg = state.to_dict()
    pos = hud_bridge.read_pos()
    if pos:
        cfg["hud_pos"] = pos
    return cfg


def apply_config(state, cfg):
    """Config'i state'e uygula, HUD'u guncelle ve acik UI'lara bildir."""
    state.from_dict(cfg)
    state.set_sensitivity(state.roblox_sensitivity)
    if state.hud_pos:
        hud_bridge.write_pos(state.hud_pos)
    hud_bridge.refresh(state)
    state.notify()
    return state


def main(page: ft.Page):
    page.title = "Jaharia"
    page.bgcolor = "#0D0D0D"
    page.window.title_bar_hidden = True
    page.window.title_bar_height = 0
    page.window.width = 900
    page.window.height = 600
    page.window.resizable = False
    page.window.icon = os.path.join(BASE, "assest", "logo.ico")
    page.padding = 0
    page.margin = 0

    try:
        winmm.timeBeginPeriod(1)
        atexit.register(winmm.timeEndPeriod, 1)
        atexit.register(release_all)
    except Exception as exc:
        print(f"[main] winmm baslatilamadi: {exc}")

    state = AppState()
    state.set_sensitivity(state.roblox_sensitivity)
    page.app_state = state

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
            print(f"[main] snack gosterilemedi: {exc}")

    def refresh_hud(e=None):
        hud_bridge.refresh(state)

    hotkeys = HotkeyManager(state, refresh_hud)
    hotkeys.start()
    page.hotkey_manager = hotkeys
    atexit.register(hud_bridge.stop_process)

    def do_apply(cfg):
        apply_config(state, cfg)
        snack("Config applied")

    tab_hooks = {}

    def set_tab_hooks(name, on_show=None, on_hide=None):
        tab_hooks[name] = {"show": on_show, "hide": on_hide}

    ctx = SimpleNamespace(
        refresh_hud=refresh_hud,
        apply_config=do_apply,
        gather_config=lambda: gather_config(state),
        begin_capture=hotkeys.begin_capture,
        cancel_capture=hotkeys.cancel_capture,
        safe_update=theme.safe_update,
        snack=snack,
        set_tab_hooks=set_tab_hooks,
    )

    built = {}

    def get_tab(name):
        if name not in built:
            built[name] = _TABS[name](page, state, ctx)
        return built[name]

    content_switcher = ft.AnimatedSwitcher(
        content=get_tab("general"),
        transition=ft.AnimatedSwitcherTransition.FADE,
        duration=250,
        reverse_duration=250,
        switch_in_curve=ft.AnimationCurve.EASE_OUT,
        switch_out_curve=ft.AnimationCurve.EASE_IN,
    )

    content_area = ft.Container(
        content=content_switcher,
        expand=True,
        padding=ft.padding.only(left=30, right=30, top=15, bottom=30),
        # TEST: arka plan gorseli gorunsun diye yari seffaf panel.
        bgcolor=ft.Colors.with_opacity(0.78, "#151515"),
        opacity=0,
        animate_opacity=ft.Animation(400, ft.AnimationCurve.EASE_OUT),
        border_radius=6,
        margin=ft.margin.only(left=10, top=10, right=10, bottom=10),
    )

    _active_tab = {"name": "general"}

    def switch_tab(e):
        tab_name = e.control.data
        old_hook = tab_hooks.get(_active_tab["name"], {}).get("hide")
        if old_hook is not None:
            old_hook()
        _active_tab["name"] = tab_name
        for btn in tab_buttons:
            is_active = btn.data == tab_name
            btn.bgcolor = "#1E1E1E" if is_active else None
            btn.content.controls[0].opacity = 1 if is_active else 0
            btn.content.controls[2].color = "#FFFFFF" if is_active else "#8A8A9A"
            btn.content.controls[2].weight = (
                ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL
            )
        tab_buttons_container.update()

        content_switcher.content = get_tab(tab_name)
                # Config sekmesi kenarlara daha yakın dursun (sol-sağ liste boşlukları eşit)
        if tab_name == "config":
            content_area.padding = ft.padding.only(left=5, right=5, top=15, bottom=30)
        else:
            content_area.padding = ft.padding.only(left=30, right=30, top=15, bottom=30)
        new_hook = tab_hooks.get(tab_name, {}).get("show")
        if new_hook is not None:
            new_hook()
        content_area.update()

    def make_tab_button(name, label):
        active = name == "general"
        btn = ft.Container(
            data=name,
            bgcolor="#1E1E1E" if active else None,
            padding=ft.padding.only(left=12, top=10, bottom=10),
            border_radius=6,
            animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            ink=False,
            on_click=switch_tab,
            content=ft.Row(
                controls=[
                    ft.Container(
                        width=3,
                        height=16,
                        border_radius=2,
                        bgcolor=theme.ACCENT,
                        opacity=1 if active else 0,
                        animate_opacity=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                    ),
                    ft.Container(width=8),
                    ft.Text(
                        label,
                        size=14,
                        color="#FFFFFF" if active else "#8A8A9A",
                        weight=ft.FontWeight.W_600 if active else ft.FontWeight.NORMAL,
                    ),
                ],
                spacing=0,
            ),
        )

        def tab_hover(e):
            hovering = e.data == "true"
            is_active = btn.data == _active_tab["name"]
            try:
                btn.scale = ft.Scale(
                    1.0 if (hovering and is_active) or not hovering else 1.03
                )
                if not is_active:
                    btn.bgcolor = "#1A1A1A" if hovering else None
                btn.update()
            except Exception as exc:
                print(f"[main] tab hover atlandi: {exc}")

        btn.on_hover = tab_hover
        return btn

    tab_buttons = [
        make_tab_button("general", "General"),
        make_tab_button("config", "Config"),
        make_tab_button("lethal", "Lethal"),
        make_tab_button("twist", "Twist"),
        make_tab_button("super_jump", "Super Jump"),
        make_tab_button("side_front_dash", "Side Front Dash"),
        make_tab_button("hit_x_jump", "Hit x Jump"),
        make_tab_button("backdash", "Backdash Cancel"),
        make_tab_button("custom_macro", "Custom Macro"),
    ]

    tab_buttons_container = ft.Column(controls=tab_buttons, spacing=4)

    sidebar = ft.Container(
        content=ft.Column(
            controls=[
                ft.Container(height=10),
                tab_buttons_container,
            ],
            spacing=0,
        ),
        width=170,
        expand=False,
        bgcolor=ft.Colors.with_opacity(0.55, "#0D0D0D"),
        padding=ft.padding.only(left=8, right=8),
        offset=ft.Offset(-1.3, 0),
        animate_offset=ft.Animation(450, ft.AnimationCurve.EASE_OUT),
    )

    def close_window(e):
        page.window.destroy()
        page.update()

    def minimize_window(e):
        page.window.minimized = True
        page.update()

    close_btn = ft.Container(
        content=ft.Text("✕", size=13, color="#CFCFCF"),
        width=34,
        height=28,
        alignment=ft.alignment.center,
        border_radius=5,
        on_click=close_window,
        ink=True,
    )
    close_btn.on_hover = lambda e: (
        setattr(e.control, "bgcolor", "#E81123" if e.data == "true" else None),
        setattr(e.control.content, "color", "#FFFFFF" if e.data == "true" else "#CFCFCF"),
        e.control.update(),
    )

    minimize_btn = ft.Container(
        content=ft.Text("—", size=12, color="#CFCFCF"),
        width=34,
        height=28,
        alignment=ft.alignment.center,
        border_radius=5,
        on_click=minimize_window,
        ink=True,
    )
    minimize_btn.on_hover = lambda e: (
        setattr(e.control, "bgcolor", "#3A3A3A" if e.data == "true" else None),
        e.control.update(),
    )

    title_bar = ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.Container(width=12),
                        ft.Text(
                            "Jaharia",
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=theme.TEXT,
                        ),
                    ],
                    spacing=0,
                ),
                ft.Row(
                    controls=[
                        minimize_btn,
                        close_btn,
                        ft.Container(width=8),
                    ],
                    spacing=0,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        height=42,
        bgcolor=ft.Colors.with_opacity(0.35, "#0D0D0D"),
        padding=0,
        offset=ft.Offset(0, -1.2),
        animate_offset=ft.Animation(450, ft.AnimationCurve.EASE_OUT),
    )

    separator = ft.Container(
        height=1,
        bgcolor="#3A3A3A",
        margin=ft.margin.only(left=10, right=10),
    )

    def drag_start(e):
        page.window.start_dragging()

    draggable_area = ft.GestureDetector(
        drag_interval=10,
        on_pan_start=drag_start,
        content=title_bar,
    )

    root = ft.Container(
        content=ft.Stack(
            controls=[
                # TEST: en arka plan gorseli.
                ft.Image(
                    src="background.png",
                    fit=ft.ImageFit.COVER,
                    left=0, top=0, right=0, bottom=0,
                ),
                ft.Column(
                    controls=[
                        draggable_area,
                        separator,
                        ft.Row(
                            controls=[sidebar, content_area],
                            spacing=0,
                            expand=True,
                        ),
                    ],
                    spacing=0,
                    expand=True,
                ),
            ],
            expand=True,
        ),
        expand=True,
        opacity=0,
        animate_opacity=ft.Animation(350, ft.AnimationCurve.EASE_OUT),
    )

    page.add(root)
    page.update()

    def intro(step):
        try:
            if step == 0:
                root.opacity = 1
            elif step == 1:
                title_bar.offset = ft.Offset(0, 0)
            elif step == 2:
                sidebar.offset = ft.Offset(0, 0)
            elif step == 3:
                content_area.opacity = 1
            page.update()
        except Exception as exc:
            print(f"[main] intro adimi atlandi: {exc}")

    for delay, step in ((0.05, 0), (0.18, 1), (0.30, 2), (0.42, 3)):
        threading.Timer(delay, intro, args=(step,)).start()
