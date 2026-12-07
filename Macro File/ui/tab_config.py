"""Config sekmesi: Split-pane layout - Sol: Full Configs, Sağ: Custom Macro Configs."""
import flet as ft

import config_manager
from ui import theme
from ui.tab_custom_macro import build_custom_macro_cards, build_custom_macro_editor


def build(page, state, ctx):
    # ============================================================ Toast Notification (proper Flet way)
    toast_container = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon("check_circle", size=18, color=theme.ACCENT),
                ft.Text("", size=13, color=theme.ACCENT, weight=ft.FontWeight.W_500),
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
        alignment=ft.alignment.bottom_center,
    )

    # Add to page overlay ONCE
    page.overlay.append(toast_container)

    def show_toast(msg: str):
        """Show toast at bottom center, auto-hide after 2.5s."""
        toast_container.content.controls[1].value = msg
        toast_container.visible = True
        toast_container.opacity = 1
        toast_container.update()

        # Use page.run_thread for proper async handling in Flet
        def hide_after():
            import time
            time.sleep(2.5)
            # Must use page.run_thread or schedule on main thread
            def do_hide():
                toast_container.opacity = 0
                toast_container.update()
                time.sleep(0.25)
                toast_container.visible = False
                toast_container.update()
            page.run_thread(do_hide)

        page.run_thread(hide_after)

    def snack(msg: str):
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

    # ============================================================ Shared Pane Builder
    # Both panes use IDENTICAL structure for perfect symmetry
    LIST_WIDTH = 240
    LIST_ITEM_HEIGHT = 34
    BUTTON_HEIGHT = 40
    FIELD_HEIGHT = 44
    BUTTON_BORDER_RADIUS = 8

    def make_pane(
        title: str,
        name_field_hint: str,
        list_names_getter,
        config_exists_checker,
        config_saver,
        config_loader,
        config_deleter,
        list_picker,
        on_apply_click,
        on_replace_click,
        on_delete_click,
        on_save_new_click,
        extra_bottom_content=None,
    ):
        """Build a symmetric pane (left or right)."""

        # Name field - width will be set dynamically to match buttons row
        name_field = ft.TextField(
            label="Config Name",
            hint_text=name_field_hint,
            height=FIELD_HEIGHT,
            text_size=13,
            text_style=ft.TextStyle(color="#CFCFCF"),
            border_color=theme.FIELD_BORDER,
            bgcolor=theme.FIELD_BG,
            content_padding=ft.padding.symmetric(horizontal=12, vertical=10),
        )

        def clear_hint(e):
            if name_field.hint_text:
                name_field.hint_text = ""
                name_field.update()

        name_field.on_focus = clear_hint

        selected = {"name": None}

        # Config list
        config_list = ft.Column(
            controls=[],
            spacing=4,
            scroll=ft.ScrollMode.ALWAYS,
            expand=True,
        )

        def make_list_item(n):
            is_active = n == selected["name"]
            item = ft.Container(
                data=is_active,
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            "check" if is_active else "description",
                            size=14,
                            color=theme.ACCENT if is_active else theme.DIM,
                        ),
                        ft.Text(
                            n,
                            size=13,
                            color="#CFCFCF" if is_active else theme.MUTED,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                    spacing=8,
                ),
                width=LIST_WIDTH - 24,  # account for padding
                height=LIST_ITEM_HEIGHT,
                padding=ft.padding.only(left=10),
                border_radius=4,
                bgcolor="#232323" if is_active else None,
                ink=True,
                animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
                on_click=lambda e, s=n: pick_config(s),
            )

            def on_hover(e, c=item):
                c.bgcolor = "#2E2E2E" if e.data == "true" else ("#232323" if c.data else None)
                theme.safe_update(c)

            item.on_hover = on_hover
            return item

        def refresh_list():
            names = list_names_getter()
            if selected["name"] not in names:
                selected["name"] = None
            config_list.controls = [make_list_item(n) for n in names]
            theme.safe_update(config_list)

        def pick_config(name):
            selected["name"] = name
            refresh_list()
            list_picker(name)

        # Buttons
        save_btn = ft.ElevatedButton(
            text="Save New Config",
            icon="save",
            bgcolor=theme.ACCENT,
            color="#0D0D0A",
            height=BUTTON_HEIGHT,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BUTTON_BORDER_RADIUS)),
            on_click=on_save_new_click,
        )

        refresh_btn = ft.ElevatedButton(
            text="Refresh",
            icon="refresh",
            height=BUTTON_HEIGHT,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=BUTTON_BORDER_RADIUS),
                bgcolor="#1E1E1E",
                color=theme.TEXT,
            ),
            on_click=lambda e: refresh_list(),
        )

        apply_btn = ft.ElevatedButton(
            text="Apply",
            icon="check",
            height=BUTTON_HEIGHT,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BUTTON_BORDER_RADIUS)),
            on_click=on_apply_click,
        )

        replace_btn = ft.ElevatedButton(
            text="Replace",
            icon="save",
            height=BUTTON_HEIGHT,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BUTTON_BORDER_RADIUS)),
            on_click=on_replace_click,
        )

        delete_btn = ft.ElevatedButton(
            text="Delete",
            icon="delete",
            height=BUTTON_HEIGHT,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BUTTON_BORDER_RADIUS)),
            on_click=on_delete_click,
        )

        # Calculate name field width to match Save + Refresh buttons combined
        # We'll set it after buttons are created by measuring or using fixed width
        # Save btn ~160px + 8 spacing + Refresh btn ~100px = ~268px
        NAME_FIELD_WIDTH = 268

        name_field.width = NAME_FIELD_WIDTH

        # Top row: Name field + [Save New Config] [Refresh] side by side
        top_row = ft.Row(
            controls=[
                ft.Container(content=name_field, expand=True),
                save_btn,
                refresh_btn,
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

        # List box
        list_box = ft.Container(
            content=config_list,
            width=LIST_WIDTH,
            expand=True,
            padding=ft.padding.all(6),
            bgcolor=theme.FIELD_BG,
            border=ft.border.all(1, theme.FIELD_BORDER),
            border_radius=6,
        )

        # Bottom action buttons row
        bottom_buttons = ft.Row(
            controls=[apply_btn, replace_btn, delete_btn],
            spacing=8,
        )

        # Build column content
        content_controls = [
            ft.Text(title, size=20, weight=ft.FontWeight.BOLD),
            ft.Divider(height=10, color="#2A2A2A"),
            top_row,
            list_box,
            bottom_buttons,
        ]

        if extra_bottom_content:
            content_controls.append(extra_bottom_content)

        pane = ft.Container(
            content=ft.Column(
                controls=content_controls,
                spacing=10,
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            ),
            expand=1,
            padding=15,
        )

        # Return pane and callbacks for external use
        return {
            "pane": pane,
            "refresh_list": refresh_list,
            "selected": selected,
            "name_field": name_field,
            "config_list": config_list,
        }

    # ============================================================ LEFT PANE: Full Configs
    def left_list_picker(name):
        pass  # No extra action needed

    def left_on_save_new(e):
        raw = (left["name_field"].value or "").strip()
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
        left["selected"]["name"] = name
        left["name_field"].value = ""
        left["name_field"].update()
        left["refresh_list"]()
        snack(f"Config '{name}' saved")

    def left_on_apply(e):
        sel = left["selected"]["name"]
        if not sel:
            warn_dialog("No config selected", "Please select a config from the list first.")
            return
        confirm_dialog(
            "Apply config",
            f"Apply config '{sel}'?\nThis will overwrite your current settings.",
            "Apply",
            lambda: ctx.apply_config(config_manager.load_config(sel)),
        )

    def left_on_replace(e):
        sel = left["selected"]["name"]
        if not sel:
            warn_dialog("No config selected", "Please select a config from the list first.")
            return
        confirm_dialog(
            "Replace config",
            f"Overwrite config '{sel}' with the current settings?",
            "Replace",
            lambda: do_left_replace(sel),
        )

    def do_left_replace(sel):
        config_manager.save_config(sel, ctx.gather_config())
        left["refresh_list"]()
        snack(f"Config '{sel}' updated")

    def left_on_delete(e):
        sel = left["selected"]["name"]
        if not sel:
            warn_dialog("No config selected", "Please select a config from the list first.")
            return
        confirm_dialog(
            "Delete config",
            f"Delete config '{sel}' permanently?\nThis cannot be undone.",
            "Delete",
            lambda: do_left_delete(sel),
        )

    def do_left_delete(sel):
        config_manager.delete_config(sel)
        left["refresh_list"]()
        snack(f"Config '{sel}' deleted")

    left = make_pane(
        title="Full Configs",
        name_field_hint="e.g. lethal_roblox",
        list_names_getter=config_manager.list_configs,
        config_exists_checker=config_manager.config_exists,
        config_saver=config_manager.save_config,
        config_loader=config_manager.load_config,
        config_deleter=config_manager.delete_config,
        list_picker=left_list_picker,
        on_apply_click=left_on_apply,
        on_replace_click=left_on_replace,
        on_delete_click=left_on_delete,
        on_save_new_click=left_on_save_new,
    )

    # Initial refresh
    left["refresh_list"]()

    # ============================================================ RIGHT PANE: Custom Macro Configs
    # Mutable holder for custom_macros list (shared between card grid and editor)
    custom_macros_holder = {"list": []}
    right_cards_container = ft.Container(content=ft.Column([]), expand=True, visible=False)
    right_editor_container = ft.Container(content=ft.Column([]), expand=True, visible=False)

    def right_list_picker(name):
        show_cards_for_selected_custom_config()

    def right_on_save_new(e):
        raw = (right["name_field"].value or "").strip()
        if not raw:
            snack("Please enter a config name")
            return
        name = config_manager.sanitize_name(raw)
        if config_manager.custom_config_exists(name):
            warn_dialog("Config already exists",
                        f"A config named '{name}' already exists.\n"
                        "Please choose a different name.")
            return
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
        right["selected"]["name"] = name
        right["name_field"].value = ""
        right["name_field"].update()
        right["refresh_list"]()
        snack(f"Custom macro config '{name}' saved")

    def right_on_apply(e):
        sel = right["selected"]["name"]
        if not sel:
            warn_dialog("No config selected", "Please select a config from the list first.")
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

    def right_on_replace(e):
        sel = right["selected"]["name"]
        if not sel:
            warn_dialog("No config selected", "Please select a config from the list first.")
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
        right["refresh_list"]()
        snack(f"Custom macro config '{sel}' updated")

    def right_on_delete(e):
        sel = right["selected"]["name"]
        if not sel:
            warn_dialog("No config selected", "Please select a config from the list first.")
            return
        confirm_dialog(
            "Delete Custom Macro Config",
            f"Delete custom macro config '{sel}' permanently?\nThis cannot be undone.",
            "Delete",
            lambda: do_right_delete(sel),
        )

    def do_right_delete(sel):
        config_manager.delete_custom_config(sel)
        right["refresh_list"]()
        show_cards_for_selected_custom_config()
        snack(f"Custom macro config '{sel}' deleted")

    right = make_pane(
        title="Custom Macro Configs",
        name_field_hint="e.g. my_custom_macros",
        list_names_getter=config_manager.list_custom_configs,
        config_exists_checker=config_manager.custom_config_exists,
        config_saver=config_manager.save_custom_config,
        config_loader=config_manager.load_custom_config,
        config_deleter=config_manager.delete_custom_config,
        list_picker=right_list_picker,
        on_apply_click=right_on_apply,
        on_replace_click=right_on_replace,
        on_delete_click=right_on_delete,
        on_save_new_click=right_on_save_new,
        extra_bottom_content=ft.Column(
            controls=[right_cards_container, right_editor_container],
            spacing=10,
            expand=True,
        ),
    )

    right["refresh_list"]()

    # ============================================================ Right Pane: Card Grid & Editor
    def show_cards_for_selected_custom_config():
        sel = right["selected"]["name"]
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
            sel = right["selected"]["name"]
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

    # ============================================================ SPLIT PANE
    def refresh_both(e=None):
        left["refresh_list"]()
        right["refresh_list"]()

    register = getattr(ctx, "set_tab_hooks", None)
    if register is not None:
        register("config", on_show=refresh_both)

    return ft.Row(
        controls=[
            left["pane"],
            ft.VerticalDivider(width=1, color="#2A2A2A"),
            right["pane"],
        ],
        expand=True,
        spacing=0,
    )