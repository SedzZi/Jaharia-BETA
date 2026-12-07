"""hud_state.json yazimi ve harici HUD (macro_hud.py) surec yonetimi."""
import json
import os
import subprocess
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(BASE, "hud_state.json")

_process = {"proc": None}


def _atomic_write(data):
    """Atomik yaz: once tmp dosyaya yaz, sonra os.replace ile degistir."""
    fd, tmp = tempfile.mkstemp(prefix=".hud_", suffix=".tmp", dir=BASE)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, STATE_PATH)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError as exc:
            print(f"[hud] gecici dosya silinemedi: {exc}")
        raise


def read_state():
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        print(f"[hud] state okunamadi: {exc}")
        return {}


def read_pos():
    return read_state().get("pos")


def write_pos(pos):
    if not pos:
        return
    try:
        cur = read_state()
        cur["pos"] = {"x": int(pos.get("x", 0)), "y": int(pos.get("y", 0))}
        _atomic_write(cur)
    except Exception as exc:
        print(f"[hud] pos yazilamadi: {exc}")


def write_state(state):
    """AppState'i overlay process'inin okudugu JSON'a cevir."""
    try:
        pos = read_pos()  # overlay'in kendi suruklemesi korunur
        data = {
            "visible": bool(state.overlay_enabled),
            "locked": bool(state.overlay_locked),
            "roblox_check": bool(state.roblox_check),
            "macros": state.to_hud_macros(),
            "macros_on": bool(state.macros_on),
            "macro_toggle_hotkey": str(state.macro_toggle_hotkey),
            "macro_toggle_ts": float(state.macro_toggle_ts or 0.0),
            "pos": pos,
        }
        _atomic_write(data)
    except Exception as exc:
        print(f"[hud] state yazilamadi: {exc}")


def start_process():
    try:
        p = _process["proc"]
        if p is None or p.poll() is not None:
            _process["proc"] = subprocess.Popen(
                [sys.executable, os.path.join(BASE, "macro_hud.py")],
                cwd=BASE,
            )
    except Exception as exc:
        print(f"[hud] process baslatilamadi: {exc}")


def stop_process():
    try:
        p = _process["proc"]
        if p is not None and p.poll() is None:
            p.terminate()
    except Exception as exc:
        print(f"[hud] process durdurulamadi: {exc}")
    _process["proc"] = None


def refresh(state):
    """Durumu yaz ve overlay process'ini state'e gore ac/kapat."""
    write_state(state)
    if state.overlay_enabled:
        start_process()
    else:
        stop_process()
