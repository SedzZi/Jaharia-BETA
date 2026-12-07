"""Config sekmesi: Split-pane layout - Sol: Full Configs, Sağ: Custom Macro Configs."""
import flet as ft

import config_manager
from ui import theme
from ui.tab_custom_macro import build_custom_macro_cards, build_custom_macro_editor


def build(page, state, ctx):
    # ============================================================ Custom SnackBar (toast)
    # A custom overlay toast: centered bottom, rounded, semi-transparent black, green text
    toast_holder = {"container": None, "hide_timer": None}

    def show_toast(msg):
        # Cancel any existing hide timer
        if toast_holder["hide_timer"]:
            toast_holder["hide_timer"].cancel()

        # Create toast container if not exists
        if toast_holder["container"] is None:
            toast_holder["container"] = ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Icon("check_circle", size=18, color=theme.ACCENT),
                        ft.Text(msg, size=13, color=theme.ACCENT, weight=ft.FontWeight.W_500),
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                padding=ft.padding.symmetric(horizontal=20, vertical=12),
                bgcolor=ft.Colors.with_opacity(0.92, "#0D0D0D"),
                border=ft.border.all(1, ft.Colors.with_opacity(0.3, theme.ACCENT)),
                border_radius=10,
                animate_opacity=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                opacity=0,
                visible=False,
            )
            # Add to page overlay
            page.overlay.append(toast_holder["container"])

        toast = toast_holder["container"]
        toast.content.controls[1].value = msg
        toast.visible = True
        toast.opacity = 1
        theme.safe_update(toast)

        # Auto-hide after 2.5 seconds
        import threading
        def hide_after():
            import time
            time.sleep(2.5)
            if toast_holder["container"] is not None:
                toast_holder["container"].opacity = 0
                theme.safe_update(toast_holder["container"])
                # Hide after fade out
                time.sleep(0.25)
                if toast_holder["container"] is not None:
                    toast_holder["container"].visible = False
                    theme.safe_update(toast_holder["container"])

        timer = threading.Thread(target=hide_after, daemon=True)
        timer.start()
        toast_holder["hide_timer"] = timer

    # Replace the old snack function
    def snack(msg):
        show_toast(msg)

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

    def confirm_dialog(title, message, confirm_text, on_confirm):
        def do(e):
            close_dialog(dlg)
            try:
                on_confirm()
            except Exception as exc:
                snack(f"Error: {exc}")

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#1E1E1E",
            title=ft.Text(title, color=theme.TEXT, weight=ft.FontWeight.W_600),
            content=ft.Text(message, color="#B0B0B0"),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e2: close_dialog(dlg),
                              style=ft.ButtonStyle(color=theme.MUTED)),
                ft.ElevatedButton(confirm_text, bgcolor=theme.ACCENT, color="#0D0D0A",
                                  on_click=do),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        open_dialog(dlg)

    def warn_dialog(title, message):
        def ok(e):
            close_dialog(dlg)

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#1E1E1E",
            title=ft.Text(title, color=theme.TEXT, weight=ft.FontWeight.W_600),
            content=ft.Text(message, color="#B0B0B0"),
            actions=[
                ft.ElevatedButton("OK", bgcolor=theme.ACCENT, color="#0D0D0A", on_click=ok),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        open_dialog(dlg)

    # ============================================================ LEFT PANE: Full Configs
    left_name_field = ft.TextField(
        label="Config Name", hint_text="e.g. lethal_roblox", width=260
    )

    def clear_left_hint(e):
        if left_name_field.hint_text:
            left_name_field.hint_text = ""
            left_name_field.update()

    left_name_field.on_focus = clear_left_hint

    left_selected = {"name": None}
    left_configs = {"names": []}
    left_list = ft.Column(
        controls=[],
        spacing=4,
        scroll=ft.ScrollMode.ALWAYS,
        expand=True,
    )

    def left_config_item(n):
        is_active = n == left_selected["name"]
        item = ft.Container(
            data=is_active,
            content=ft.Row(
                controls=[
                    ft.Icon("check" if is_active else "description", size=14,
                            color=theme.ACCENT if is_active else theme.DIM),
                    ft.Text(n, size=13, color="#CFCFCF" if is_active else theme.MUTED),
                ],
                spacing=8,
            ),
            width=228,
            height=34,
            padding=ft.padding.only(left=10),
            border_radius=4,
            bgcolor="#232323" if is_active else None,
            ink=True,
            animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
            on_click=lambda e, s=n: left_pick_config(s),
        )

        def on_hover(e, c=item):
            c.bgcolor = "#2E2E2E" if e.data == "true" else ("#232323" if c.data else None)
            theme.safe_update(c)

        item.on_hover = on_hover
        return item

    def left_refresh():
        left_configs["names"] = config_manager.list_configs()
        if left_selected["name"] not in left_configs["names"]:
            left_selected["name"] = None
        left_list.controls = [left_config_item(n) for n in left_configs["names"]]
        theme.safe_update(left_list)

    def left_pick_config(name):
        left_selected["name"] = name
        left_refresh()

    def left_save_new(e):
        raw = (left_name_field.value or "").strip()
        if not raw:
            snack("Please enter a config name")
            return
        name = config_manager.sanitize_name(raw)
        if config_manager.config_exists(name):
            warn_dialog("Config already exists",
                        f"A config named '{name}' already exists.\n"
                        "Please choose a different name.")
            return
        config_manager.save_config(name, ctx.gather_config())
        left_selected["name"] = name
        left_name_field.value = ""
        left_name_field.update()
        left_refresh()
        snack(f"Config '{name}' saved")

    def left_apply(e):
        sel = left_selected["name"]
        if not sel:
            warn_dialog("No config selected",
                        "Please select a config from the list first.")
            return
        confirm_dialog(
            "Apply config",
            f"Apply config '{sel}'?\nThis will overwrite your current settings.",
            "Apply",
            lambda: ctx.apply_config(config_manager.load_config(sel)),
        )

    def left_replace(e):
        sel = left_selected["name"]
        if not sel:
            warn_dialog("No config selected",
                        "Please select a config from the list first.")
            return
        confirm_dialog(
            "Replace config",
            f"Overwrite config '{sel}' with the current settings?",
            "Replace",
            lambda: do_left_replace(sel),
        )

    def do_left_replace(sel):
        config_manager.save_config(sel, ctx.gather_config())
        left_refresh()
        print(f"[config] replaced '{sel}'")
        snack(f"Config '{sel}' updated")

    def left_delete(e):
        sel = left_selected["name"]
        if not sel:
            warn_dialog("No config selected",
                        "Please select a config from the list first.")
            return
        confirm_dialog(
            "Delete config",
            f"Delete config '{sel}' permanently?\nThis cannot be undone.",
            "Delete",
            lambda: do_left_delete(sel),
        )

    def do_left_delete(sel):
        config_manager.delete_config(sel)
        left_refresh()
        print(f"[config] deleted '{sel}'")
        snack(f"Config '{sel}' deleted")

    left_refresh()

    left_list_box = ft.Container(
        content=left_list,
        width=240,
        expand=True,
        padding=ft.padding.all(6),
        bgcolor=theme.FIELD_BG,
        border=ft.border.all(1, theme.FIELD_BORDER),
        border_radius=6,
    )

    left_pane = ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("Full Configs", size=20, weight=ft.FontWeight.BOLD),
                ft.Divider(height=10, color="#2A2A2A"),
                ft.Row([
                    ft.Container(
                        content=ft.Column([
                            left_name_field,
                            ft.ElevatedButton(text="Save New Config", icon="save",
                                              bgcolor=theme.ACCENT, color="#0D0D0A",
                                              on_click=left_save_new),
                        ], spacing=8),
                        expand=True,
                    ),
                    ft.ElevatedButton(text="Refresh", icon="refresh", on_click=lambda e: left_refresh(),
                                      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
                ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.START),
                left_list_box,
                ft.Row([
                    ft.ElevatedButton(text="Apply", icon="check", on_click=left_apply,
                                      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
                    ft.ElevatedButton(text="Replace", icon="save", on_click=left_replace,
                                      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
                    ft.ElevatedButton(text="Delete", icon="delete", on_click=left_delete,
                                      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
                ], spacing=8),
            ],
            spacing=10,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        ),
        expand=1,
        padding=15,
    )

    # ============================================================ RIGHT PANE: Custom Macro Configs
    right_name_field = ft.TextField(
        label="Config Name", hint_text="e.g. my_custom_macros", width=260
    )

    def clear_right_hint(e):
        if right_name_field.hint_text:
            right_name_field.hint_text = ""
            right_name_field.update()

    right_name_field.on_focus = clear_right_hint

    right_selected = {"name": None}
    right_configs = {"names": []}
    right_list = ft.Column(
        controls=[],
        spacing=4,
        scroll=ft.ScrollMode.ALWAYS,
        expand=True,
    )

    def right_config_item(n):
        is_active = n == right_selected["name"]
        item = ft.Container(
            data=is_active,
            content=ft.Row(
                controls=[
                    ft.Icon("check" if is_active else "description", size=14,
                            color=theme.ACCENT if is_active else theme.DIM),
                    ft.Text(n, size=13, color="#CFCFCF" if is_active else theme.MUTED),
                ],
                spacing=8,
            ),
            width=228,
            height=34,
            padding=ft.padding.only(left=10),
            border_radius=4,
            bgcolor="#232323" if is_active else None,
            ink=True,
            animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
            on_click=lambda e, s=n: right_pick_config(s),
        )

        def on_hover(e, c=item):
            c.bgcolor = "#2E2E2E" if e.data == "true" else ("#232323" if c.data else None)
            theme.safe_update(c)

        item.on_hover = on_hover
        return item

    def right_refresh():
        right_configs["names"] = config_manager.list_custom_configs()
        if right_selected["name"] not in right_configs["names"]:
            right_selected["name"] = None
        right_list.controls = [right_config_item(n) for n in right_configs["names"]]
        theme.safe_update(right_list)

    def right_pick_config(name):
        right_selected["name"] = name
        right_refresh()
        show_cards_for_selected_custom_config()

    def right_save_new(e):
        raw = (right_name_field.value or "").strip()
        if not raw:
            snack("Please enter a config name")
            return
        name = config_manager.sanitize_name(raw)
        if config_manager.custom_config_exists(name):
            warn_dialog("Config already exists",
                        f"A config named '{name}' already exists.\n"
                        "Please choose a different name.")
            return
        # Save ONLY custom_macros to custom config
        custom_data = {
            "custom_macros": state.custom_macros,
            "macros": [],
            "overlay_enabled": False,
            "overlay_locked": True,
            "roblox_check": False,
            "roblox_sensitivity": "0.4",
            "hud_pos": None,
            "macros_on": True,
            "macro_toggle_hotkey": "f4",
        }
        config_manager.save_custom_config(name, custom_data)
        right_selected["name"] = name
        right_name_field.value = ""
        right_name_field.update()
        right_refresh()
        snack(f"Custom macro config '{name}' saved")

    def right_apply(e):
        sel = right_selected["name"]
        if not sel:
            warn_dialog("No config selected",
                        "Please select a config from the list first.")
            return
        confirm_dialog(
            "Apply Custom Macro Config",
            f"Apply custom macro config '{sel}'?\nThis will replace your current custom macros only.",
            "Apply",
            lambda: do_right_apply(sel),
        )

    def do_right_apply(sel):
        loaded = config_manager.load_custom_config(sel)
        state.custom_macros = loaded.get("custom_macros", [])
        state.notify()
        ctx.refresh_hud()
        show_cards_for_selected_custom_config()
        snack(f"Custom macros from '{sel}' applied")

    def right_replace(e):
        sel = right_selected["name"]
        if not sel:
            warn_dialog("No config selected",
                        "Please select a config from the list first.")
            return
        confirm_dialog(
            "Replace Custom Macro Config",
            f"Overwrite custom macro config '{sel}' with current custom macros?",
            "Replace",
            lambda: do_right_replace(sel),
        )

    def do_right_replace(sel):
        custom_data = {
            "custom_macros": state.custom_macros,
            "macros": [],
            "overlay_enabled": False,
            "overlay_locked": True,
            "roblox_check": False,
            "roblox_sensitivity": "0.4",
            "hud_pos": None,
            "macros_on": True,
            "macro_toggle_hotkey": "f4",
        }
        config_manager.save_custom_config(sel, custom_data)
        right_refresh()
        print(f"[config] replaced custom '{sel}'")
        snack(f"Custom macro config '{sel}' updated")

    def right_delete(e):
        sel = right_selected["name"]
        if not sel:
            warn_dialog("No config selected",
                        "Please select a config from the list first.")
            return
        confirm_dialog(
            "Delete Custom Macro Config",
            f"Delete custom macro config '{sel}' permanently?\nThis cannot be undone.",
            "Delete",
            lambda: do_right_delete(sel),
        )

    def do_right_delete(sel):
        config_manager.delete_custom_config(sel)
        right_refresh()
        print(f"[config] deleted custom '{sel}'")
        snack(f"Custom macro config '{sel}' deleted")

    right_refresh()

    right_list_box = ft.Container(
        content=right_list,
        width=240,
        height=150,
        padding=ft.padding.all(6),
        bgcolor=theme.FIELD_BG,
        border=ft.border.all(1, theme.FIELD_BORDER),
        border_radius=6,
    )

    # Right pane: Custom macro cards + editor
    right_cards_container = ft.Container(
        content=ft.Column([]),
        expand=True,
        visible=False,
    )

    right_editor_container = ft.Container(
        content=ft.Column([]),
        expand=True,
        visible=False,
    )

    # Mutable container for custom_macros list to share between functions
    custom_macros_holder = {"list": []}

    def show_cards_for_selected_custom_config():
        """Load custom macros from selected custom config and show cards."""
        sel = right_selected["name"]
        if not sel:
            right_cards_container.visible = False
            right_cards_container.content = ft.Column([])
            right_editor_container.visible = False
            theme.safe_update(right_cards_container)
            theme.safe_update(right_editor_container)
            return

        loaded = config_manager.load_custom_config(sel)
        custom_macros_holder["list"] = loaded.get("custom_macros", [])

        def on_card_click(macro):
            show_editor_for_macro(macro)

        def on_card_delete(macro):
            # Delete from the loaded list and save back to custom config
            custom_macros_holder["list"].remove(macro)
            custom_data = {
                "custom_macros": custom_macros_holder["list"],
                "macros": [],
                "overlay_enabled": False,
                "overlay_locked": True,
                "roblox_check": False,
                "roblox_sensitivity": "0.4",
                "hud_pos": None,
                "macros_on": True,
                "macro_toggle_hotkey": "f4",
            }
            config_manager.save_custom_config(sel, custom_data)
            show_cards_for_selected_custom_config()

        cards_grid = build_custom_macro_cards(
            page, state, ctx, custom_macros_holder["list"],
            on_card_click=on_card_click,
            on_card_delete=on_card_delete,
        )
        right_cards_container.content = cards_grid
        right_cards_container.visible = True
        right_editor_container.visible = False
        theme.safe_update(right_cards_container)
        theme.safe_update(right_editor_container)

    def show_editor_for_macro(macro):
        def on_save():
            # Save macro back to the loaded list and persist to custom config
            sel = right_selected["name"]
            if sel:
                custom_data = {
                    "custom_macros": custom_macros_holder["list"],
                    "macros": [],
                    "overlay_enabled": False,
                    "overlay_locked": True,
                    "roblox_check": False,
                    "roblox_sensitivity": "0.4",
                    "hud_pos": None,
                    "macros_on": True,
                    "macro_toggle_hotkey": "f4",
                }
                config_manager.save_custom_config(sel, custom_data)
            show_cards_for_selected_custom_config()

        def on_discard():
            show_cards_for_selected_custom_config()

        def on_exit():
            show_cards_for_selected_custom_config()

        editor = build_custom_macro_editor(
            page, state, ctx, macro,
            on_save=on_save,
            on_discard=on_discard,
            on_exit=on_exit,
        )
        right_cards_container.visible = False
        right_editor_container.content = editor
        right_editor_container.visible = True
        theme.safe_update(right_cards_container)
        theme.safe_update(right_editor_container)

    right_pane = ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("Custom Macro Configs", size=20, weight=ft.FontWeight.BOLD),
                ft.Divider(height=10, color="#2A2A2A"),
                ft.Row([
                    ft.Container(
                        content=ft.Column([
                            right_name_field,
                            ft.ElevatedButton(text="Save New Config", icon="save",
                                              bgcolor=theme.ACCENT, color="#0D0D0A",
                                              on_click=right_save_new),
                        ], spacing=8),
                        expand=True,
                    ),
                    ft.ElevatedButton(text="Refresh", icon="refresh", on_click=lambda e: right_refresh(),
                                      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
                ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.START),
                right_list_box,
                ft.Row([
                    ft.ElevatedButton(text="Apply", icon="check", on_click=right_apply,
                                      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
                    ft.ElevatedButton(text="Replace", icon="save", on_click=right_replace,
                                      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
                    ft.ElevatedButton(text="Delete", icon="delete", on_click=right_delete,
                                      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
                ], spacing=8),
                right_cards_container,
                right_editor_container,
            ],
            spacing=10,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        ),
        expand=1,
        padding=15,
    )

    # ============================================================ SPLIT PANE
    def refresh_both(e=None):
        left_refresh()
        right_refresh()

    # Register tab hook to refresh both panes when tab is shown
    register = getattr(ctx, "set_tab_hooks", None)
    if register is not None:
        register("config", on_show=refresh_both)

    # Wrap the split pane in a Stack to overlay the toast at bottom center
    split_pane = ft.Row(
        controls=[
            left_pane,
            ft.VerticalDivider(width=1, color="#2A2A2A"),
            right_pane,
        ],
        expand=True,
        spacing=0,
    )

    toast_container = ft.Container(
        content=ft.Column(
            controls=[split_pane],
            expand=True,
        ),
        expand=True,
    )

    # Add toast to overlay
    if toast_holder["container"] is not None:
        page.overlay.append(toast_holder["container"])

    return toast_container