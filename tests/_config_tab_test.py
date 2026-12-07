"""Config tab split-pane tests: custom config helpers + split-pane behavior."""
import os
import shutil
import sys
import tempfile

import _bootstrap

ROOT = _bootstrap.APP_DIR
sys.path.insert(0, os.path.join(ROOT, "Macro File"))
sys.path.insert(0, ROOT)

import config_manager as cm
from state import AppState


def test_custom_config_helpers():
    """Custom config helpers work independently from main configs."""
    with tempfile.TemporaryDirectory() as tmpdir:
        original_cfg_dir = cm.CFG_DIR
        original_custom_cfg_dir = getattr(cm, "CUSTOM_CFG_DIR", None)

        try:
            cm.CFG_DIR = os.path.join(tmpdir, "configs")
            cm.CUSTOM_CFG_DIR = os.path.join(tmpdir, "configs", "custom")

            if os.path.exists(cm.CFG_DIR):
                shutil.rmtree(cm.CFG_DIR)

            cm.ensure_custom_dir()
            assert os.path.exists(cm.CUSTOM_CFG_DIR)

            custom_configs = cm.list_custom_configs()
            assert custom_configs == []

            test_data = {"custom_macros": [{"id": "cm_1", "name": "Test", "hotkey": "e", "mode": "hold", "enabled": True, "steps": []}]}
            saved_path = cm.save_custom_config("my_custom_macros", test_data)
            assert saved_path == os.path.join(cm.CUSTOM_CFG_DIR, "my_custom_macros.json")
            assert os.path.exists(saved_path)

            custom_configs = cm.list_custom_configs()
            assert custom_configs == ["my_custom_macros"]

            loaded = cm.load_custom_config("my_custom_macros")
            assert loaded == test_data

            assert cm.custom_config_exists("my_custom_macros") is True
            assert cm.custom_config_exists("nonexistent") is False

            main_configs = cm.list_configs()
            assert main_configs == []

            cm.delete_custom_config("my_custom_macros")
            assert not os.path.exists(saved_path)
            assert cm.list_custom_configs() == []

            print("  OK  | Custom config helpers")

        finally:
            cm.CFG_DIR = original_cfg_dir
            if original_custom_cfg_dir is not None:
                cm.CUSTOM_CFG_DIR = original_custom_cfg_dir


def test_right_apply_preserves_other_state():
    """Right pane Apply only replaces custom_macros, keeps other state."""
    state = AppState()
    state.lethal["enabled"] = True
    state.lethal["hotkey"] = "r"
    original_lethal = dict(state.lethal)

    # Simulate right pane apply
    custom_cfg = {"custom_macros": [{"id": "cm_1", "name": "Test", "hotkey": "e", "mode": "hold", "enabled": True, "steps": []}]}
    state.custom_macros = custom_cfg["custom_macros"]
    state.notify()

    assert state.lethal == original_lethal, "Lethal settings should be unchanged"
    assert len(state.custom_macros) == 1
    assert state.custom_macros[0]["name"] == "Test"
    print("  OK  | Right Apply preserves other state")


if __name__ == "__main__":
    print("Running config tab tests...")
    test_custom_config_helpers()
    test_right_apply_preserves_other_state()
    print("ALL TESTS PASSED")