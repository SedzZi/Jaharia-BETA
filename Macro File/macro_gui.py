"""Jaharia launcher.

Gercek uygulama kodu modullere ayrildi. Eski giris noktasiyla uyumluluk icin
bu dosya `python macro_gui.py` komutunu main.main'e yonlendirir.
"""
import os

import flet as ft

from main import main

BASE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    ft.app(
        target=main,
        view=ft.AppView.FLET_APP,
        # TEST: background.png bu klasorden servis edilir.
        assets_dir=os.path.join(BASE, "assest"),
    )
