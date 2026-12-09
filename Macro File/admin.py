"""Windows administrator (UAC) helpers."""
import ctypes
import os
import subprocess
import sys


def is_admin():
    """Return True if the current process already has admin rights."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _message(text, title="Jaharia"):
    try:
        ctypes.windll.user32.MessageBoxW(None, str(text), str(title), 0x10)
    except Exception:
        pass


def _interpreter():
    """Prefer pythonw.exe so the elevated copy has no console window."""
    exe = sys.executable
    if os.path.basename(exe).lower() == "python.exe":
        windowless = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(windowless):
            return windowless
    return exe


def ensure_admin(script_path=None):
    """Relaunch the current script with admin rights.

    Returns True when already elevated. Otherwise starts an elevated copy via
    the UAC prompt and exits the current (non-elevated) process.
    """
    if is_admin():
        return True

    script = os.path.abspath(script_path or sys.argv[0])
    params = subprocess.list2cmdline(sys.argv[1:])
    workdir = os.path.dirname(script)
    try:
        shell_execute = ctypes.windll.shell32.ShellExecuteW
        shell_execute.restype = ctypes.c_void_p
        result = shell_execute(
            None,
            "runas",
            _interpreter(),
            f'"{script}" {params}'.strip(),
            workdir,
            1,
        )
    except Exception as exc:
        _message(f"Administrator permission is required to run Jaharia.\n\n{exc}")
        sys.exit(1)

    if not result or int(result) <= 32:
        _message("Administrator permission is required to run Jaharia.")
        sys.exit(1)

    sys.exit(0)
