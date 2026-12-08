"""Config sekmesi: Split-pane layout - Sol: Full Configs, Sağ: Custom Macro Configs."""
import flet as ft

import config_manager
from state import AppState
from ui import theme
from ui.tab_custom_macro import build_custom_macro_cards, build_custom_macro_editor


def build(page, state, ctx):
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
            print(f"[config] snack gosterilemedi: {exc}")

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

    # ============================================================ Constants - IDENTICAL FOR BOTH PANES
    LIST_WIDTH = 290
    LIST_ITEM_HEIGHT = 34
    FIELD_HEIGHT = 44
    BTN_H = 32
    BTN_R = 6
    BTN_PAD_H = 8
    # List box: width - 2*6 padding - 2*1 border -> item fills it exactly.
    LIST_INNER_WIDTH = LIST_WIDTH - 14

    # ============================================================ SHARED: Config List Component
    def make_config_list(on_pick, list_names_getter):
        """Returns (list_column, refresh_fn, selected_dict, pick_fn)"""
        selected = {"name": None}
        config_list = ft.Column(controls=[], spacing=4, scroll=ft.ScrollMode.ALWAYS, expand=True)

        def make_item(n):
            is_active = n == selected["name"]
            item = ft.Container(
                data=is_active,
                content=ft.Row(
                    controls=[
                        ft.Icon("check" if is_active else "description", size=14,
                                color=theme.ACCENT if is_active else theme.DIM),
                        ft.Text(n, size=13, color="#CFCFCF" if is_active else theme.MUTED,
                                max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    ], spacing=8,
                ),
                width=LIST_INNER_WIDTH, height=LIST_ITEM_HEIGHT,
                padding=ft.padding.symmetric(horizontal=10), border_radius=4,
                bgcolor="#232323" if is_active else None,
                ink=True, animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
                on_click=lambda e, s=n: pick(s),
            )
            def on_hover(e, c=item):
                c.bgcolor = "#2E2E2E" if e.data == "true" else ("#232323" if c.data else None)
                theme.safe_update(c)
            item.on_hover = on_hover
            return item

        def refresh():
            names = list_names_getter()
            if selected["name"] not in names:
                selected["name"] = None
            config_list.controls = [make_item(n) for n in names]
            theme.safe_update(config_list)

        def pick(name):
            selected["name"] = name
            refresh()
            on_pick(name)

        refresh()
        return config_list, refresh, selected, pick

    # ============================================================ SHARED: Buttons
    def make_action_buttons(on_apply, on_replace, on_delete):
        return ft.Row(
            width=LIST_WIDTH,
            controls=[
                ft.ElevatedButton("Apply", icon="check", height=BTN_H, expand=True,
                                  style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BTN_R), padding=ft.padding.symmetric(horizontal=BTN_PAD_H)),
                                  on_click=on_apply),
                ft.ElevatedButton("Replace", icon="save", height=BTN_H, expand=True,
                                  style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BTN_R), padding=ft.padding.symmetric(horizontal=BTN_PAD_H)),
                                  on_click=on_replace),
                ft.ElevatedButton("Delete", icon="delete", height=BTN_H, expand=True,
                                  style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BTN_R), padding=ft.padding.symmetric(horizontal=BTN_PAD_H)),
                                  on_click=on_delete),
            ], spacing=6,
        )

    def make_top_buttons(on_save_new, on_refresh):
        return ft.Row(
            width=LIST_WIDTH,
            controls=[
                ft.ElevatedButton("Save New Config", icon="save", bgcolor=theme.ACCENT, color="#0D0D0A", height=BTN_H, expand=2,
                                  style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BTN_R), padding=ft.padding.symmetric(horizontal=BTN_PAD_H)),
                                  on_click=on_save_new),
                ft.ElevatedButton("Refresh", icon="refresh", height=BTN_H, expand=1,
                                  style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=BTN_R), padding=ft.padding.symmetric(horizontal=BTN_PAD_H),
                                                       bgcolor="#1E1E1E", color=theme.TEXT),
                                  on_click=on_refresh),
            ], spacing=6,
        )

    # ============================================================ LEFT PANE: Full Configs
    def left_on_pick(name): pass

    left_list, left_refresh, left_sel, left_pick = make_config_list(
        on_pick=left_on_pick, list_names_getter=config_manager.list_configs
    )

    def left_save_new(e):
        raw = (left_name.value or "").strip()
        if not raw:
            snack("Please enter a config name"); return
        name = config_manager.sanitize_name(raw)
        if config_manager.config_exists(name):
            warn_dialog("Config already exists", f"A config named '{name}' already exists.\nPlease choose a different name."); return
        config_manager.save_config(name, ctx.gather_config())
        left_sel["name"] = name
        left_name.value = ""; left_name.update()
        left_refresh()
        snack(f"Config '{name}' saved")

    def left_apply(e):
        sel = left_sel["name"]
        if not sel: warn_dialog("No config selected", "Please select a config from the list first."); return
        confirm_dialog("Apply config", f"Apply config '{sel}'?\nThis will overwrite your current settings.", "Apply",
                       lambda: ctx.apply_config(config_manager.load_config(sel)))

    def left_replace(e):
        sel = left_sel["name"]
        if not sel: warn_dialog("No config selected", "Please select a config from the list first."); return
        confirm_dialog("Replace config", f"Overwrite config '{sel}' with the current settings?", "Replace", lambda: do_left_replace(sel))

    def do_left_replace(sel):
        config_manager.save_config(sel, ctx.gather_config())
        left_refresh(); snack(f"Config '{sel}' updated")

    def left_delete(e):
        sel = left_sel["name"]
        if not sel: warn_dialog("No config selected", "Please select a config from the list first."); return
        confirm_dialog("Delete config", f"Delete config '{sel}' permanently?\nThis cannot be undone.", "Delete", lambda: do_left_delete(sel))

    def do_left_delete(sel):
        config_manager.delete_config(sel)
        left_refresh(); snack(f"Config '{sel}' deleted")

    left_name = ft.TextField(
        label="Config Name", hint_text="e.g. lethal_roblox", height=FIELD_HEIGHT, text_size=13,
        text_style=ft.TextStyle(color="#CFCFCF"), border_color=theme.FIELD_BORDER, bgcolor=theme.FIELD_BG,
        content_padding=ft.padding.symmetric(horizontal=12, vertical=10), expand=True,
    )
    left_name.on_focus = lambda e: (setattr(left_name, "hint_text", ""), left_name.update()) if left_name.hint_text else None

    left_list_box = ft.Container(
        content=left_list, width=LIST_WIDTH, expand=True,
        padding=ft.padding.all(6), bgcolor=theme.FIELD_BG, border=ft.border.all(1, theme.FIELD_BORDER), border_radius=6,
    )

    left_top_btns = make_top_buttons(left_save_new, left_refresh)
    left_bottom_btns = make_action_buttons(left_apply, left_replace, left_delete)

    left_pane = ft.Container(
        content=ft.Column(
            controls=[
                theme.page_title("Configs"),
                ft.Divider(height=8, color="#2A2A2A"),
                ft.Row([left_name], spacing=6, width=LIST_WIDTH),
                left_top_btns,
                left_list_box,
                left_bottom_btns,
            ], spacing=12, expand=True, horizontal_alignment=ft.CrossAxisAlignment.START,
        ), expand=1, padding=ft.padding.only(right=20),
    )

    # ============================================================ RIGHT PANE: Custom Macro Configs (list only, no cards/editor)
    def right_on_pick(name): pass  # Just selects, no expansion

    right_list, right_refresh, right_sel, right_pick = make_config_list(
        on_pick=right_on_pick, list_names_getter=config_manager.list_custom_configs
    )

    def right_save_new(e):
        raw = (right_name.value or "").strip()
        if not raw: snack("Please enter a config name"); return
        name = config_manager.sanitize_name(raw)
        if config_manager.custom_config_exists(name):
            warn_dialog("Config already exists", f"A config named '{name}' already exists.\nPlease choose a different name."); return
        custom_data = {"custom_macros": state.custom_macros, "macros": [], "overlay_enabled": False, "overlay_locked": True,
                       "roblox_check": False, "roblox_sensitivity": "0.4", "hud_pos": None, "macros_on": True, "macro_toggle_hotkey": "f4"}
        config_manager.save_custom_config(name, custom_data)
        right_sel["name"] = name
        right_name.value = ""; right_name.update()
        right_refresh()
        snack(f"Custom macro config '{name}' saved")

    def right_apply(e):
        sel = right_sel["name"]
        if not sel: warn_dialog("No config selected", "Please select a config from the list first."); return
        confirm_dialog("Apply Custom Macro Config", f"Apply custom macro config '{sel}'?\nThis will replace your current custom macros only.", "Apply",
                       lambda: do_right_apply(sel))

    def do_right_apply(sel):
        loaded = config_manager.load_custom_config(sel)
        # BUG 4 FIX: Validate via AppState.from_dict to enforce limits, ID uniqueness, step validity
        tmp_state = AppState()
        tmp_state.from_dict({"custom_macros": loaded.get("custom_macros", [])})
        state.custom_macros = tmp_state.custom_macros
        state.notify(); ctx.refresh_hud()
        snack(f"Custom macros from '{sel}' applied")

    def right_replace(e):
        sel = right_sel["name"]
        if not sel: warn_dialog("No config selected", "Please select a config from the list first."); return
        confirm_dialog("Replace Custom Macro Config", f"Overwrite custom macro config '{sel}' with current custom macros?", "Replace",
                       lambda: do_right_replace(sel))

    def do_right_replace(sel):
        custom_data = {"custom_macros": state.custom_macros, "macros": [], "overlay_enabled": False, "overlay_locked": True,
                       "roblox_check": False, "roblox_sensitivity": "0.4", "hud_pos": None, "macros_on": True, "macro_toggle_hotkey": "f4"}
        config_manager.save_custom_config(sel, custom_data)
        right_refresh(); snack(f"Custom macro config '{sel}' updated")

    def right_delete(e):
        sel = right_sel["name"]
        if not sel: warn_dialog("No config selected", "Please select a config from the list first."); return
        confirm_dialog("Delete Custom Macro Config", f"Delete custom macro config '{sel}' permanently?\nThis cannot be undone.", "Delete",
                       lambda: do_right_delete(sel))

    def do_right_delete(sel):
        config_manager.delete_custom_config(sel)
        right_refresh()
        snack(f"Custom macro config '{sel}' deleted")

    right_name = ft.TextField(
        label="Config Name", hint_text="e.g. my_custom_macros", height=FIELD_HEIGHT, text_size=13,
        text_style=ft.TextStyle(color="#CFCFCF"), border_color=theme.FIELD_BORDER, bgcolor=theme.FIELD_BG,
        content_padding=ft.padding.symmetric(horizontal=12, vertical=10), expand=True,
    )
    right_name.on_focus = lambda e: (setattr(right_name, "hint_text", ""), right_name.update()) if right_name.hint_text else None

    right_list_box = ft.Container(
        content=right_list, width=LIST_WIDTH, expand=True,
        padding=ft.padding.all(6), bgcolor=theme.FIELD_BG, border=ft.border.all(1, theme.FIELD_BORDER), border_radius=6,
    )

    right_top_btns = make_top_buttons(right_save_new, right_refresh)
    right_bottom_btns = make_action_buttons(right_apply, right_replace, right_delete)

    right_pane = ft.Container(
        content=ft.Column(
            controls=[
                theme.page_title("Custom Macro Configs"),
                ft.Divider(height=8, color="#2A2A2A"),
                ft.Row([right_name], spacing=6, width=LIST_WIDTH),
                right_top_btns,
                right_list_box,
                right_bottom_btns,
            ], spacing=12, expand=True, horizontal_alignment=ft.CrossAxisAlignment.START,
        ), expand=1, padding=ft.padding.only(left=20),
    )

    # ============================================================ SPLIT PANE
    def refresh_both(e=None):
        left_refresh(); right_refresh()

    register = getattr(ctx, "set_tab_hooks", None)
    if register is not None:
        register("config", on_show=refresh_both)

    return ft.Row(
        controls=[left_pane, ft.VerticalDivider(width=1, color="#2A2A2A"), right_pane],
        expand=True, spacing=0,
    )