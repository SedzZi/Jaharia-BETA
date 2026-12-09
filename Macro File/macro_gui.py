"""Jaharia launcher.

Gercek uygulama kodu modullere ayrildi. Eski giris noktasiyla uyumluluk icin
bu dosya `python macro_gui.py` komutunu main.main'e yonlendirir.
"""
import os
import sys

import flet as ft

from main import main

BASE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    from admin import ensure_admin

    # Makro global klavye/fare kancalari kullanir; yonetici yetkisi iste ve
    # uygulamayi yonetici olarak yeniden baslat. Launcher'da "Yonetici Ile
    # Baslat" kapatilirsa --no-admin gecilir ve UAC istenmez.
    if "--no-admin" not in sys.argv:
        ensure_admin(os.path.abspath(__file__))
    ft.app(
        target=main,
        view=ft.AppView.FLET_APP,
        # TEST: background.png bu klasorden servis edilir.
        assets_dir=os.path.join(BASE, "assest"),
    )
