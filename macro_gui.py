"""Jaharia launcher.

Gercek uygulama kodu modullere ayrildi. Eski giris noktasiyla uyumluluk icin
bu dosya `python macro_gui.py` komutunu main.main'e yonlendirir.
"""
import flet as ft

from main import main

if __name__ == "__main__":
    ft.app(target=main, view=ft.AppView.FLET_APP)
