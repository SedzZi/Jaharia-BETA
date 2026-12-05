"""Test betiklerini uygulama klasorune yonlendirir.

Testler `tests/` altinda durur; uygulama kodu `Macro File/` icindedir.
Bu modul uygulama klasorunu sys.path'e ekler ve calisma dizinini oraya
cevirir; boylece `python tests/xxx.py` komutu dogrudan calisir.
"""
import os
import sys

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TEST_DIR)
APP_DIR = os.path.join(ROOT, "Macro File")

if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
os.chdir(APP_DIR)
