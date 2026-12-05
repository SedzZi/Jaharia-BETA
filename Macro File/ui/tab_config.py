"""Config sekmesi: Save / Apply / Replace / Delete."""
import flet as ft

import config_manager
from ui import theme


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

    def open_dialog(d):
        if hasattr(page, "open"):
            page.open(d)
        else:
            d.open = True
            page.update()

    def close_dialog(d):
        if hasattr(page, "close"):
            page.close(d)
        else:
            d.open = False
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

    name_field = ft.TextField(label="Config Name", hint_text="e.g. lethal_roblox", width=260)

    def clear_hint(e):
        if name_field.hint_text:
            name_field.hint_text = ""
            name_field.update()

    name_field.on_focus = clear_hint

    selected = {"name": None}
    configs = {"names": []}
    selector_label = ft.Text("No configs", size=14, color="#7A7A7A")

    selector_box = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("Config:", size=14, color=theme.MUTED),
                selector_label,
            ],
            spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        width=240,
        height=44,
        border=ft.border.all(1, theme.FIELD_BORDER),
        border_radius=6,
        bgcolor=theme.FIELD_BG,
        padding=ft.padding.only(left=10, right=10),
        animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
    )
    selector_box.on_hover = lambda e: (
        setattr(e.control, "border", ft.border.all(
            1, theme.FIELD_BORDER_HOVER if e.data == "true" else theme.FIELD_BORDER)),
        theme.safe_update(e.control),
    )

    config_list = ft.Column(
        controls=[],
        spacing=4,
        scroll=ft.ScrollMode.ALWAYS,
        expand=True,
    )

    config_list_box = ft.Container(
        content=config_list,
        width=240,
        height=200,
        margin=ft.margin.only(top=6),
        padding=ft.padding.all(6),
        bgcolor=theme.FIELD_BG,
        border=ft.border.all(1, theme.FIELD_BORDER),
        border_radius=6,
    )

    def pick_config(name):
        selected["name"] = name
        refresh_dropdown()

    def config_item(n):
        is_active = n == selected["name"]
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
            on_click=lambda e, s=n: pick_config(s),
        )

        def on_hover(e, c=item):
            c.bgcolor = "#2E2E2E" if e.data == "true" else ("#232323" if c.data else None)
            theme.safe_update(c)

        item.on_hover = on_hover
        return item

    def refresh_dropdown():
        configs["names"] = config_manager.list_configs()
        if selected["name"] not in configs["names"]:
            selected["name"] = None
        if selected["name"]:
            selector_label.value = selected["name"]
            selector_label.color = "#CFCFCF"
        elif configs["names"]:
            selector_label.value = "Select a config..."
            selector_label.color = "#7A7A7A"
        else:
            selector_label.value = "No configs"
            selector_label.color = "#7A7A7A"
        config_list.controls = [config_item(n) for n in configs["names"]]
        theme.safe_update(selector_label)
        theme.safe_update(config_list)

    refresh_dropdown()

    def open_save_dialog(e):
        raw = (name_field.value or "").strip()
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
        selected["name"] = name
        name_field.value = ""
        name_field.update()
        refresh_dropdown()
        snack(f"Config '{name}' saved")

    def open_apply_dialog(e):
        sel = selected["name"]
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

    def do_replace(sel):
        config_manager.save_config(sel, ctx.gather_config())
        refresh_dropdown()
        print(f"[config] replaced '{sel}'")
        snack(f"Config '{sel}' updated")

    def open_replace_dialog(e):
        sel = selected["name"]
        if not sel:
            warn_dialog("No config selected",
                        "Please select a config from the list first.")
            return
        confirm_dialog(
            "Replace config",
            f"Overwrite config '{sel}' with the current settings?",
            "Replace",
            lambda: do_replace(sel),
        )

    def do_delete(sel):
        config_manager.delete_config(sel)
        refresh_dropdown()
        print(f"[config] deleted '{sel}'")
        snack(f"Config '{sel}' deleted")

    def open_delete_dialog(e):
        sel = selected["name"]
        if not sel:
            warn_dialog("No config selected",
                        "Please select a config from the list first.")
            return
        confirm_dialog(
            "Delete config",
            f"Delete config '{sel}' permanently?\nThis cannot be undone.",
            "Delete",
            lambda: do_delete(sel),
        )

    refresh_btn = ft.IconButton(icon="refresh", tooltip="Refresh config list",
                                on_click=lambda e: refresh_dropdown())

    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("Config", size=26, weight=ft.FontWeight.BOLD),
                ft.Divider(height=10, color="#2A2A2A"),
                ft.Column(controls=[
                    name_field,
                    ft.ElevatedButton(text="Save New Config", icon="save",
                                      bgcolor=theme.ACCENT, color="#0D0D0A",
                                      on_click=open_save_dialog),
                ], spacing=8),
                ft.Divider(height=16, color="#2A2A2A"),
                ft.Row(controls=[
                    selector_box,
                    ft.ElevatedButton(text="Apply", icon="check", on_click=open_apply_dialog),
                    ft.ElevatedButton(text="Replace", icon="save", on_click=open_replace_dialog),
                    ft.ElevatedButton(text="Delete", icon="delete", on_click=open_delete_dialog),
                    ft.Container(expand=True),
                    refresh_btn,
                ], spacing=12),
                config_list_box,
            ],
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        ),
        expand=True,
        alignment=ft.alignment.top_center,
    )
