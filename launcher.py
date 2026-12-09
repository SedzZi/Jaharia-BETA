#!/usr/bin/env python3
"""
Jaharia Launcher - Simple welcome GUI.
"Launch Jaharia" butonu macro_gui.py'yi dogrudan acar (start.bat degil).
"""
import os
import subprocess
import sys
import tkinter as tk
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))

YOUTUBE_URL = "https://www.youtube.com/@YTsedz"
DISCORD_URL = "https://discord.com/users/806619890835914833"

TEXTS = {
    "en": {
        "launch": "Launch Jaharia",
        "admin_check": "Start as Administrator",
        "admin_note": "Starting with administrator privileges can make it more stable.",
        "lang_button": "Türkçe Yap",
        "disclaimer": (
            "This macro was developed using only free AI, so there may be bugs.\n\n"
            "It has only been tested on my own PC, so you can report any bugs you run into on Discord, "
            "or if you fix them yourself, let me know how to fix them. "
            "If you make a nice custom macro, you can send me the file and I'll add it to the macro too.\n\n"
            "It is a completely open-source project and you can see all the files, "
            "so if you're worried about viruses, you can analyze the files yourself or with AI :P\n\n"
            "(please send a message request instead of a friend request on Discord)"
        ),
    },
    "tr": {
        "launch": "Jaharia'yı Başlat",
        "admin_check": "Yönetici İle Başlat",
        "admin_note": "Yönetici yetkisiyle başlatmak daha kararlı çalışmasını sağlayabilir.",
        "lang_button": "İngilizce Yap",
        "disclaimer": (
            "Bu makro yalnızca ücretsiz yapay zeka kullanılarak geliştirildi, "
            "bu yüzden hatalar olabilir.\n\n"
            "Sadece kendi bilgisayarımda test edildi. Karşılaştığın hataları Discord'dan "
            "bildirebilirsin; kendin düzeltirsen nasıl düzelttiğini bana anlatabilirsin. "
            "Güzel bir özel makro yaparsan dosyayı bana gönderebilirsin, ben de makroya eklerim.\n\n"
            "Tamamen açık kaynak bir proje ve tüm dosyaları görebilirsin; virüs konusunda "
            "endişeleniyorsan dosyaları kendin veya yapay zeka ile analiz edebilirsin :P\n\n"
            "(Discord'da arkadaşlık isteği yerine lütfen mesaj isteği gönder)"
        ),
    },
}


def _python_executable():
    """Prefer the project venv so the app runs with the checked interpreter."""
    for candidate in (
        os.path.join(BASE, ".venv", "Scripts", "pythonw.exe"),
        os.path.join(BASE, ".venv", "Scripts", "python.exe"),
    ):
        if os.path.exists(candidate):
            return candidate
    return sys.executable


def _find_app_dir():
    """macro_gui.py'nin oldugu klasoru bul (launcher'in yaninda ya da alt klasorde)."""
    if os.path.exists(os.path.join(BASE, "macro_gui.py")):
        return BASE
    for name in sorted(os.listdir(BASE)):
        path = os.path.join(BASE, name)
        if os.path.isdir(path) and os.path.exists(os.path.join(path, "macro_gui.py")):
            return path
    return None


def main():
    lang = {"code": "en"}

    root = tk.Tk()
    root.title("Jaharia Launcher")
    root.resizable(False, False)
    root.configure(bg="#1E1E1E")

    w, h = 520, 470
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (w // 2)
    y = (root.winfo_screenheight() // 2) - (h // 2)
    root.geometry(f"{w}x{h}+{x}+{y}")

    def copy_and_notify(text, label):
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        original = label.cget("text")
        label.config(text="Copied!")
        root.after(2000, lambda: label.config(text=original))

    def open_youtube():
        webbrowser.open(YOUTUBE_URL)
        copy_and_notify(YOUTUBE_URL, yt_btn)

    def open_discord():
        webbrowser.open(DISCORD_URL)
        copy_and_notify(DISCORD_URL, dc_btn)

    def launch_main():
        app_dir = _find_app_dir()
        if not app_dir:
            from tkinter import messagebox
            messagebox.showerror(
                "Jaharia", "macro_gui.py not found.\n"
                "Place the launcher next to (or one level above) the macro folder.")
            return

        command = [_python_executable(), "macro_gui.py"]
        if not admin_var.get():
            command.append("--no-admin")
        try:
            subprocess.Popen(command, cwd=app_dir)
        except Exception as exc:
            from tkinter import messagebox
            messagebox.showerror("Jaharia", f"Could not start Jaharia:\n{exc}")
            return
        root.destroy()

    def apply_language():
        text = TEXTS[lang["code"]]
        launch_btn.config(text=text["launch"])
        admin_cb.config(text=text["admin_check"])
        admin_note.config(text=text["admin_note"])
        msg_label.config(text=text["disclaimer"])
        lang_btn.config(text=text["lang_button"])

    def toggle_language():
        lang["code"] = "tr" if lang["code"] == "en" else "en"
        apply_language()

    tk.Label(
        root, text="Jaharia Launcher", font=("Segoe UI", 24, "bold"),
        fg="#26A69A", bg="#1E1E1E",
    ).pack(pady=(25, 10))

    # Alttaki butonlar ONCE pack edilir ki pencere kucuk olsa bile kesilmesinler.
    bottom = tk.Frame(root, bg="#1E1E1E")
    bottom.pack(side="bottom", pady=(8, 18))
    bottom.grid_columnconfigure(0, weight=1, uniform="col")
    bottom.grid_columnconfigure(1, weight=1, uniform="col")

    BTN_FONT = ("Segoe UI", 10, "bold")
    BTN_W = 20  # karakter genisligi, iki buton da ayni

    yt_btn = tk.Button(
        bottom, text="YouTube  @YTsedz", font=BTN_FONT, width=BTN_W,
        fg="#FFFFFF", bg="#FF0000", activebackground="#CC0000",
        activeforeground="#FFFFFF", bd=0, pady=10,
        cursor="hand2", command=open_youtube,
    )
    yt_btn.grid(row=0, column=0, padx=8, pady=(0, 10), sticky="ew")

    dc_btn = tk.Button(
        bottom, text="Discord  sedz", font=BTN_FONT, width=BTN_W,
        fg="#FFFFFF", bg="#5865F2", activebackground="#404EED",
        activeforeground="#FFFFFF", bd=0, pady=10,
        cursor="hand2", command=open_discord,
    )
    dc_btn.grid(row=0, column=1, padx=8, pady=(0, 10), sticky="ew")

    admin_var = tk.BooleanVar(value=True)
    admin_cb = tk.Checkbutton(
        bottom, text="Start as Administrator", font=("Segoe UI", 9),
        fg="#CCCCCC", bg="#1E1E1E", selectcolor="#1E1E1E",
        activebackground="#1E1E1E", activeforeground="#FFFFFF",
        variable=admin_var, cursor="hand2",
    )
    admin_cb.grid(row=1, column=0, columnspan=2)

    admin_note = tk.Label(
        bottom, text="", font=("Segoe UI", 8), fg="#8A8A8A", bg="#1E1E1E",
    )
    admin_note.grid(row=2, column=0, columnspan=2, pady=(0, 8))

    launch_btn = tk.Button(
        bottom, text="Launch Jaharia", font=("Segoe UI", 12, "bold"),
        fg="#0D0D0D", bg="#26A69A", activebackground="#1F8A7D",
        activeforeground="#0D0D0D", bd=0, padx=40, pady=10,
        cursor="hand2", command=launch_main,
    )
    launch_btn.grid(row=3, column=0, columnspan=2, pady=(8, 0))

    msg_frame = tk.Frame(root, bg="#1E1E1E")
    msg_frame.pack(padx=30, pady=5, fill="both", expand=True)
    msg_label = tk.Label(
        msg_frame, text="", font=("Segoe UI", 9),
        fg="#CCCCCC", bg="#1E1E1E", wraplength=460,
        justify="left", anchor="nw",
    )
    msg_label.pack(fill="both", expand=True)

    # Dil degistirme butonu: sag ust kose.
    lang_btn = tk.Button(
        root, text="Türkçe Yap", font=("Segoe UI", 9, "bold"),
        fg="#0D0D0D", bg="#26A69A", activebackground="#1F8A7D",
        activeforeground="#0D0D0D", bd=0, padx=10, pady=5,
        cursor="hand2", command=toggle_language,
    )
    lang_btn.place(relx=1.0, x=-14, y=14, anchor="ne")

    apply_language()
    root.mainloop()


if __name__ == "__main__":
    main()
