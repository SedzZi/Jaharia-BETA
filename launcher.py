#!/usr/bin/env python3
"""
Jaharia Launcher - Simple welcome GUI
"Launch Jaharia" butonu macro_gui.py'yi dogrudan acar (start.bat degil).
"""
import os
import subprocess
import sys
import tkinter as tk
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))

root = None
yt_label = None
dc_label = None


def copy_and_notify(text, label, root):
    """Copy text to clipboard and show temporary notification."""
    root.clipboard_clear()
    root.clipboard_append(text)
    root.update()
    original_text = label.cget("text")
    label.config(text="Copied!")
    root.after(2000, lambda: label.config(text=original_text))


def open_youtube():
    url = "https://www.youtube.com/@YTsedz"
    webbrowser.open(url)
    copy_and_notify(url, yt_label, root)


def open_discord():
    url = "https://discord.com/users/806619890835914833"
    webbrowser.open(url)
    copy_and_notify(url, dc_label, root)


def _find_app_dir():
    """macro_gui.py'nin oldugu klasoru bul (launcher'in yaninda ya da alt klasorde)."""
    if os.path.exists(os.path.join(BASE, "macro_gui.py")):
        return BASE
    for name in sorted(os.listdir(BASE)):
        path = os.path.join(BASE, name)
        if os.path.isdir(path) and os.path.exists(os.path.join(path, "macro_gui.py")):
            return path
    return None


def launch_main():
    """Macronun kendisini (macro_gui.py) dogrudan acar. start.bat KULLANILMAZ,
    cunku start.bat launcher'i actigi icin sonsuz dongu olusur."""
    app_dir = _find_app_dir()
    if not app_dir:
        from tkinter import messagebox
        messagebox.showerror(
            "Jaharia", "macro_gui.py bulunamadi.\n"
            "Launcher'i macro klasoruyle ayni yere (ya da bir ustune) koy.")
        return

    try:
        subprocess.Popen([sys.executable, "macro_gui.py"], cwd=app_dir)
    except Exception as exc:
        from tkinter import messagebox
        messagebox.showerror("Jaharia", f"Baslatilamadi:\n{exc}")
        return

    root.destroy()


def main():
    global root, yt_label, dc_label

    root = tk.Tk()
    root.title("Jaharia Launcher")
    root.resizable(False, False)
    root.configure(bg="#1E1E1E")

    w, h = 520, 420
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (w // 2)
    y = (root.winfo_screenheight() // 2) - (h // 2)
    root.geometry(f"{w}x{h}+{x}+{y}")

    tk.Label(
        root, text="Jaharia Launcher", font=("Segoe UI", 24, "bold"),
        fg="#26A69A", bg="#1E1E1E",
    ).pack(pady=(25, 10))

    # Alttaki butonlar ONCE pack edilir ki pencere kucuk olsa bile kesilmesinler.
    # Tek grid: ustte YouTube + Discord (ayni boyut), altta Launch tam ortada.
    bottom = tk.Frame(root, bg="#1E1E1E")
    bottom.pack(side="bottom", pady=(10, 20))
    bottom.grid_columnconfigure(0, weight=1, uniform="col")
    bottom.grid_columnconfigure(1, weight=1, uniform="col")

    BTN_FONT = ("Segoe UI", 10, "bold")
    BTN_W = 20  # karakter genisligi, iki buton da ayni

    yt_label = tk.Button(
        bottom, text="YouTube  @YTsedz", font=BTN_FONT, width=BTN_W,
        fg="#FFFFFF", bg="#FF0000", activebackground="#CC0000",
        activeforeground="#FFFFFF", bd=0, pady=10,
        cursor="hand2", command=open_youtube,
    )
    yt_label.grid(row=0, column=0, padx=8, pady=(0, 14), sticky="ew")

    dc_label = tk.Button(
        bottom, text="Discord  sedz", font=BTN_FONT, width=BTN_W,
        fg="#FFFFFF", bg="#5865F2", activebackground="#404EED",
        activeforeground="#FFFFFF", bd=0, pady=10,
        cursor="hand2", command=open_discord,
    )
    dc_label.grid(row=0, column=1, padx=8, pady=(0, 14), sticky="ew")

    continue_btn = tk.Button(
        bottom, text="Launch Jaharia", font=("Segoe UI", 12, "bold"),
        fg="#0D0D0D", bg="#26A69A", activebackground="#1F8A7D",
        activeforeground="#0D0D0D", bd=0, padx=40, pady=10,
        cursor="hand2", command=launch_main,
    )
    continue_btn.grid(row=1, column=0, columnspan=2)  # iki butonun tam ortasi

    msg_frame = tk.Frame(root, bg="#1E1E1E")
    msg_frame.pack(padx=30, pady=5, fill="both", expand=True)

    message_text = (
        "This macro was developed using only free AI, so there may be bugs.\n\n"
        "It has only been tested on my own PC, so you can report any bugs you run into on Discord, "
        "or if you fix them yourself, let me know how to fix them. "
        "If you make a nice custom macro, you can send me the file and I'll add it to the macro too.\n\n"
        "It is a completely open-source project and you can see all the files, "
        "so if you're worried about viruses, you can analyze the files yourself or with AI :P\n\n"
        "(please send a message request instead of a friend request on Discord)"
    )
    tk.Label(
        msg_frame, text=message_text, font=("Segoe UI", 9),
        fg="#CCCCCC", bg="#1E1E1E", wraplength=460,
        justify="left", anchor="nw",
    ).pack(fill="both", expand=True)

    root.mainloop()


if __name__ == "__main__":
    main()
