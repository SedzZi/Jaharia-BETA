"""
Configuration manager.
Loads/saves complete macro profiles as JSON in ./configs/
"""
import json
import os

CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")


def ensure_dir():
    os.makedirs(CFG_DIR, exist_ok=True)


def list_configs():
    ensure_dir()
    return [f[:-5] for f in sorted(os.listdir(CFG_DIR)) if f.endswith(".json")]


def config_path(name):
    return os.path.join(CFG_DIR, name + ".json")


def config_exists(name):
    return os.path.exists(config_path(name))


def save_config(name, data):
    ensure_dir()
    path = config_path(name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def load_config(name):
    with open(config_path(name), encoding="utf-8") as f:
        return json.load(f)


def delete_config(name):
    path = config_path(name)
    if os.path.exists(path):
        os.remove(path)
