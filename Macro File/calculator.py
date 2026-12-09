#!/usr/bin/env python3
"""Jaharia Calculator - sensitivity / angle helper (independent window)."""
import tkinter as tk

BG = "#1E1E1E"
TEXT = "#EAEAEA"
MUTED = "#9A9A9A"
FIELD_BG = "#151515"
ACCENT = "#26A69A"
RESULT_BG = "#0F1F1B"


def calculate(sensitivity, angle):
    """Return (angle/360) * (720/sensitivity), or None for invalid input."""
    try:
        sens = float(str(sensitivity).replace(",", ".").strip())
        deg = float(str(angle).replace(",", ".").strip())
    except (TypeError, ValueError):
        return None
    if sens == 0:
        return None
    ref = 720.0 / sens
    return (deg / 360.0) * ref


def format_result(value):
    if value is None:
        return "-"
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return text or "0"


def main():
    root = tk.Tk()
    root.title("Jaharia Calculator")
    root.resizable(False, False)
    root.configure(bg=BG)

    w, h = 380, 330
    root.update_idletasks()
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    # Ana pencerenin uzerine binmesin diye merkezden kaydirarak ac.
    x = (screen_w // 2) - (w // 2) + 220
    y = (screen_h // 2) - (h // 2) - 120
    x = max(0, min(x, screen_w - w))
    y = max(0, min(y, screen_h - h))
    root.geometry(f"{w}x{h}+{x}+{y}")

    frame = tk.Frame(root, bg=BG)
    frame.pack(padx=24, pady=18, fill="both", expand=True)

    tk.Label(
        frame, text="Jaharia Calculator", font=("Segoe UI", 16, "bold"),
        fg=ACCENT, bg=BG,
    ).pack(anchor="w", pady=(0, 14))

    sens_var = tk.StringVar()
    angle_var = tk.StringVar()
    result_var = tk.StringVar(value="-")

    def field(label, variable):
        tk.Label(
            frame, text=label, font=("Segoe UI", 10), fg=MUTED, bg=BG,
        ).pack(anchor="w")
        entry = tk.Entry(
            frame, textvariable=variable, font=("Segoe UI", 11),
            fg=TEXT, bg=FIELD_BG, insertbackground=TEXT,
            relief="flat", highlightthickness=1,
            highlightbackground="#4A4A4A", highlightcolor=ACCENT,
        )
        entry.pack(fill="x", ipady=6, pady=(4, 10))
        return entry

    sens_entry = field("Sensitivity", sens_var)
    field("Angle (degrees)", angle_var)

    tk.Label(
        frame, text="Result", font=("Segoe UI", 10, "bold"), fg=MUTED, bg=BG,
    ).pack(anchor="w", pady=(4, 4))

    result_box = tk.Frame(
        frame, bg=RESULT_BG, highlightbackground=ACCENT,
        highlightcolor=ACCENT, highlightthickness=2,
    )
    result_box.pack(fill="x")
    tk.Label(
        result_box, textvariable=result_var, font=("Segoe UI", 34, "bold"),
        fg=ACCENT, bg=RESULT_BG, anchor="center", pady=10,
    ).pack(fill="x")

    def update(*_args):
        result_var.set(format_result(calculate(sens_var.get(), angle_var.get())))

    sens_var.trace_add("write", update)
    angle_var.trace_add("write", update)
    update()
    sens_entry.focus_set()

    # Baska bir process'ten acildigi icin one getir; kisa sure topmost kal,
    # sonra normal pencereye don.
    root.lift()
    root.focus_force()
    root.attributes("-topmost", True)
    root.after(600, lambda: root.attributes("-topmost", False))

    root.mainloop()


if __name__ == "__main__":
    main()
