"""Renkler ve sekmeler arasi ortak widget'lar."""
import flet as ft

ACCENT = "#26A69A"
BG = "#0D0D0D"
PANEL = "#151515"
TEXT = "#EAEAEA"
MUTED = "#9A9A9A"
DIM = "#6A6A6A"
FIELD_BG = "#1A1A1A"
FIELD_BORDER = "#4A4A4A"
FIELD_BORDER_HOVER = "#7A7A7A"
BUTTON_BG = "#1E1E1E"
BUTTON_HOVER = "#2E2E2E"

# Tum sekmelerde preview ayni x'te baslasin: Backdash'teki
# [Hotkey][Auto][Style] satirinda Style'in sol kenari.
HOTKEY_WIDTH = 180
SELECTOR_WIDTH = 190
CONTROL_GAP = 10
PREVIEW_OFFSET = HOTKEY_WIDTH + CONTROL_GAP + SELECTOR_WIDTH + CONTROL_GAP


def safe_update(control):
    try:
        if control is not None and control.page is not None:
            control.update()
    except Exception as exc:
        print(f"[ui] update atlandi: {exc}")


def round_btn(label, cb):
    btn = ft.Container(
        content=ft.Text(
            label,
            size=16,
            weight=ft.FontWeight.BOLD,
            color="#CFCFCF",
        ),
        width=30,
        height=30,
        border_radius=15,
        bgcolor=BUTTON_BG,
        alignment=ft.alignment.center,
        ink=True,
        on_click=cb,
        animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
    )
    btn.on_hover = lambda e: (
        setattr(e.control, "bgcolor", BUTTON_HOVER if e.data == "true" else BUTTON_BG),
        e.control.update(),
    )
    return btn


def hotkey_box(initial_text, on_click, width=180, height=44):
    """(container, text_control) dondurur; text Apply/capture sonrasi guncellenir."""
    text = ft.Text(
        (initial_text or "").upper(),
        size=14,
        color="#CFCFCF",
    )
    box = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("Hotkey:", size=14, color=MUTED),
                text,
            ],
            spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        width=width,
        height=height,
        border=ft.border.all(1, FIELD_BORDER),
        border_radius=6,
        bgcolor=FIELD_BG,
        on_click=on_click,
        ink=True,
        animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
    )
    box.on_hover = lambda e: (
        setattr(e.control, "border", ft.border.all(1, FIELD_BORDER_HOVER)),
        e.control.update(),
    )
    return box, text


def wait_time_control(label, get_value, set_value):
    """Wait Time alani: yazarken kaydeder, blur'da normalize eder."""
    def current_val():
        try:
            return max(0, int(field.value))
        except (TypeError, ValueError):
            return None

    def save():
        val = current_val()
        if val is not None:
            set_value(val)

    def on_change(e):
        save()

    def on_blur(e):
        val = current_val()
        if val is None:
            val = get_value()
        set_value(val)
        field.value = str(val)
        field.update()

    def inc(e):
        cur = current_val()
        if cur is None:
            cur = get_value()
        field.value = str(cur + 1)
        save()
        field.update()

    def dec(e):
        cur = current_val()
        if cur is None:
            cur = get_value()
        field.value = str(max(0, cur - 1))
        save()
        field.update()

    field = ft.TextField(
        value=str(get_value()),
        width=110,
        height=44,
        text_align=ft.TextAlign.CENTER,
        input_filter=ft.NumbersOnlyInputFilter(),
        text_style=ft.TextStyle(color="#CFCFCF"),
        border_color=FIELD_BORDER,
        bgcolor=FIELD_BG,
        content_padding=ft.padding.only(top=14),
        on_change=on_change,
        on_blur=on_blur,
    )

    column = ft.Column(
        controls=[
            ft.Text(label, size=14, color=MUTED),
            ft.Row(
                controls=[field, round_btn("-", dec), round_btn("+", inc)],
                spacing=8,
            ),
        ],
        spacing=6,
    )
    return column, field


def style_dropdown(styles, current, on_select, label_text="Dash Style:"):
    """(PopupMenuButton, label_text) dondurur."""
    label = ft.Text(current, size=14, color="#CFCFCF")

    def item(style):
        return ft.PopupMenuItem(
            content=ft.Text(style, size=14, color="#CFCFCF"),
            on_click=lambda e, s=style: on_select(s),
        )

    dropdown = ft.PopupMenuButton(
        content=ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text(label_text, size=14, color=MUTED),
                    label,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            width=190,
            height=44,
            border=ft.border.all(1, FIELD_BORDER),
            border_radius=6,
            bgcolor=FIELD_BG,
            padding=ft.padding.only(left=10, right=10),
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        ),
        items=[item(s) for s in styles],
        bgcolor="#1E1E1E",
        menu_position=ft.PopupMenuPosition.UNDER,
        tooltip="",
    )
    return dropdown, label


def settings_preview_row(settings_control, preview_control):
    """Solda ayarlar, sagda preview; preview her sekmede ayni x'te."""
    return ft.Row(
        controls=[
            ft.Container(content=settings_control, width=PREVIEW_OFFSET),
            preview_control,
        ],
        spacing=0,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )


def preview_column(title, steps):
    rows = []
    if steps:
        for i, (kind, label) in enumerate(steps, start=1):
            is_wait = kind == "wait"
            rows.append(ft.Row(
                controls=[
                    ft.Text(f"{i} - ", size=14, color=MUTED),
                    ft.Text(
                        label,
                        size=14,
                        color=ACCENT if is_wait else "#CFCFCF",
                        weight=ft.FontWeight.W_600 if is_wait else ft.FontWeight.NORMAL,
                    ),
                ],
                spacing=0,
            ))
    else:
        rows.append(ft.Text(
            "No preview available for this style yet.",
            size=13,
            color=DIM,
        ))
    return ft.Column(
        controls=[
            ft.Text(title, size=15, weight=ft.FontWeight.BOLD, color="#BFBFBF"),
            *rows,
        ],
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.START,
    )


def page_title(text):
    return ft.Text(
        text,
        size=26,
        weight=ft.FontWeight.BOLD,
        color=TEXT,
    )
