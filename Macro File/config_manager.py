"""
Configuration manager.
Loads/saves complete macro profiles as JSON in ./configs/
"""
import json
import os
import re
import tempfile

CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")

_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_NAMES = {"con", "prn", "aux", "nul",
                   "com1", "com2", "com3", "com4", "com5", "com6", "com7", "com8", "com9",
                   "lpt1", "lpt2", "lpt3", "lpt4", "lpt5", "lpt6", "lpt7", "lpt8", "lpt9"}


def sanitize_name(name):
    """Dosya adi olarak guvenli bir config adi uret. Windows ayrilmis isimleri engeller."""
    name = str(name or "").strip()
    name = _INVALID_CHARS.sub("_", name)
    name = name.strip(" .")
    # BUG 7 FIX: Block Windows reserved names (case-insensitive)
    lower = name.lower()
    if lower in _RESERVED_NAMES:
        name += "_"
    return name or "config"


def ensure_dir():
    os.makedirs(CFG_DIR, exist_ok=True)


def list_configs():
    ensure_dir()
    return [f[:-5] for f in sorted(os.listdir(CFG_DIR)) if f.endswith(".json")]


def config_path(name):
    return os.path.join(CFG_DIR, sanitize_name(name) + ".json")


def config_exists(name):
    return os.path.exists(config_path(name))


def save_config(name, data):
    """Atomik yaz: once tmp dosyaya yaz, sonra os.replace ile degistir."""
    ensure_dir()
    path = config_path(name)
    fd, tmp = tempfile.mkstemp(prefix=".cfg_", suffix=".tmp", dir=CFG_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError as exc:
            print(f"[config] gecici dosya silinemedi: {exc}")
        raise
    return path


def load_config(name):
    with open(config_path(name), encoding="utf-8") as f:
        return json.load(f)


def delete_config(name):
    path = config_path(name)
    if os.path.exists(path):
        os.remove(path)


# ------------------------------------------------------------ custom configs
CUSTOM_CFG_DIR = os.path.join(CFG_DIR, "custom")


def ensure_custom_dir():
    os.makedirs(CUSTOM_CFG_DIR, exist_ok=True)


def list_custom_configs():
    ensure_custom_dir()
    return [f[:-5] for f in sorted(os.listdir(CUSTOM_CFG_DIR)) if f.endswith(".json")]


def custom_config_path(name):
    return os.path.join(CUSTOM_CFG_DIR, sanitize_name(name) + ".json")


def custom_config_exists(name):
    return os.path.exists(custom_config_path(name))


def save_custom_config(name, data):
    """Atomik yaz: once tmp dosyaya yaz, sonra os.replace ile degistir."""
    ensure_custom_dir()
    path = custom_config_path(name)
    fd, tmp = tempfile.mkstemp(prefix=".cfg_", suffix=".tmp", dir=CUSTOM_CFG_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError as exc:
            print(f"[config] gecici dosya silinemedi: {exc}")
        raise
    return path


def load_custom_config(name):
    with open(custom_config_path(name), encoding="utf-8") as f:
        return json.load(f)


def delete_custom_config(name):
    path = custom_config_path(name)
    if os.path.exists(path):
        os.remove(path)
