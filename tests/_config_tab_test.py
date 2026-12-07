"""Config tab split-pane tests: custom config helpers."""
import os
import shutil
import sys
import tempfile

import _bootstrap

ROOT = _bootstrap.APP_DIR

sys.path.insert(0, os.path.join(ROOT, "Macro File"))

import config_manager as cm


def test_custom_config_helpers():
    """Custom config helpers work independently from main configs."""
    # Use a temp directory for isolation
    with tempfile.TemporaryDirectory() as tmpdir:
        # Monkey-patch the directories
        original_cfg_dir = cm.CFG_DIR
        original_custom_cfg_dir = getattr(cm, "CUSTOM_CFG_DIR", None)

        try:
            cm.CFG_DIR = os.path.join(tmpdir, "configs")
            cm.CUSTOM_CFG_DIR = os.path.join(tmpdir, "configs", "custom")

            # Clean up any existing
            if os.path.exists(cm.CFG_DIR):
                shutil.rmtree(cm.CFG_DIR)

            # Test ensure_custom_dir creates the directory
            cm.ensure_custom_dir()
            assert os.path.exists(cm.CUSTOM_CFG_DIR), "ensure_custom_dir should create configs/custom/"

            # Test list_custom_configs on empty dir
            custom_configs = cm.list_custom_configs()
            assert custom_configs == [], f"Empty custom dir should return [], got {custom_configs}"

            # Test save_custom_config writes to configs/custom/
            test_data = {"custom_macros": [{"id": "cm_1", "name": "Test", "hotkey": "e", "mode": "hold", "enabled": True, "steps": []}]}
            saved_path = cm.save_custom_config("my_custom_macros", test_data)
            assert saved_path == os.path.join(cm.CUSTOM_CFG_DIR, "my_custom_macros.json")
            assert os.path.exists(saved_path), "save_custom_config should create the file"

            # Test list_custom_configs returns the saved config
            custom_configs = cm.list_custom_configs()
            assert custom_configs == ["my_custom_macros"], f"Expected ['my_custom_macros'], got {custom_configs}"

            # Test load_custom_config reads the data back
            loaded = cm.load_custom_config("my_custom_macros")
            assert loaded == test_data, f"Loaded data mismatch: {loaded}"

            # Test custom_config_exists
            assert cm.custom_config_exists("my_custom_macros") is True
            assert cm.custom_config_exists("nonexistent") is False

            # Test save_custom_config does NOT affect main configs/ directory
            main_configs = cm.list_configs()
            assert main_configs == [], f"Main configs should be unaffected, got {main_configs}"

            # Test delete_custom_config removes the file
            cm.delete_custom_config("my_custom_macros")
            assert not os.path.exists(saved_path), "delete_custom_config should remove the file"
            assert cm.list_custom_configs() == [], "List should be empty after delete"

            print("ALL TESTS PASSED")

        finally:
            # Restore
            cm.CFG_DIR = original_cfg_dir
            if original_custom_cfg_dir is not None:
                cm.CUSTOM_CFG_DIR = original_custom_cfg_dir


if __name__ == "__main__":
    test_custom_config_helpers()