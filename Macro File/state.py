"""Uygulamanin tek dogru durum kaynagi.

Sekmeler bu sinifi okur/yazar; config'e `to_dict()` ile cevrilir, eski veya
kismi config'ler `from_dict()` icinde varsayilanlarla tamamlanir.
"""
import copy
import uuid

from engine.macros import WAIT_TIMES as _MACRO_WAIT_TIMES
from engine.macros import roblox_sensitivity_calculator

# Calisma aninda WAIT_TIMES degisebilir; config varsayilanlari icin import
# anindaki kopyayi kullan ki eksik anahtarlar son tetikten etkilenmesin.
_WAIT_DEFAULTS = dict(_MACRO_WAIT_TIMES)

STYLES = ("Dash Style 1", "Dash Style 2", "Dash Style 3")

LETHAL_WAIT_KEYS = {
    "Dash Style 1": ("wait4", "wait5", "wait11"),
    "Dash Style 2": ("wait4", "wait5", "wait11"),
    "Dash Style 3": ("wait4", "wait5", "wait11"),
}

TWIST_WAIT_KEYS = {
    "Dash Style 1": ("wait1", "wait2", "wait3"),
    "Dash Style 2": ("wait7", "wait8", "wait9"),
    "Dash Style 3": ("wait10",),
}

BACKDASH_SUBS = ("Backdash + 1", "Backdash + 2", "Backdash + 3", "Backdash + 4")

BACKDASH_WAIT_KEYS = {
    "Backdash + 1": (("wait12", "wait13"), ("wait20", "wait21")),
    "Backdash + 2": (("wait14", "wait15"), ("wait22", "wait23")),
    "Backdash + 3": (("wait16", "wait17"), ("wait24", "wait25")),
    "Backdash + 4": (("wait18", "wait19"), ("wait26", "wait27")),
}

BACKDASH_DEFAULT_HOTKEYS = {
    "Backdash + 1": "z", "Backdash + 2": "x",
    "Backdash + 3": "c", "Backdash + 4": "v",
}

BACKDASH_STYLE_OPTIONS = ("Style 1", "Low Ping")
BACKDASH_DEFAULT_STYLE = "Style 1"

LETHAL_NAME = "Lethal"
TWIST_NAME = "Twist"
SUPER_JUMP_NAME = "Super Jump"
SUPER_JUMP_DIRECTIONS = ("Left Dash", "Right Dash")
SUPER_JUMP_STYLES = ("Style 1", "Tab Mode")
SUPER_JUMP_DEFAULT_DIRECTION = "Left Dash"
SUPER_JUMP_DEFAULT_STYLE = "Style 1"
SUPER_JUMP_WAIT_KEYS = {
    "Left Dash": "wait28",
    "Right Dash": "wait29",
}
SUPER_JUMP_DEFAULT_HOTKEY = "c"

SIDE_FRONT_DASH_NAME = "Side Front Dash"
SIDE_FRONT_DASH_DIRECTIONS = ("Left Dash", "Right Dash")
SIDE_FRONT_DASH_DEFAULT_DIRECTION = "Left Dash"
SIDE_FRONT_DASH_DEFAULT_HOTKEY = "g"

HIT_X_JUMP_NAME = "Hit x Jump"
HIT_X_JUMP_WAIT_KEYS = ("wait30",)
HIT_X_JUMP_DEFAULT_HOTKEY = "h"

CUSTOM_MACRO_NAME = "Custom Macro"
CUSTOM_MACRO_LIMIT = 15
CUSTOM_MACRO_MODES = ("hold", "once")
CUSTOM_MACRO_DEFAULT_MODE = "once"
CUSTOM_MACRO_STEP_TYPES = ("mouse", "keyboard", "wait_time")

MACRO_TOGGLE_NAME = "Macro Toggle"
MACRO_TOGGLE_DEFAULT_HOTKEY = "f4"


def _default_wait(key, fallback=10):
    try:
        return max(0, int(_WAIT_DEFAULTS.get(key, fallback)))
    except (TypeError, ValueError):
        return fallback


def _as_wait(value, fallback):
    """Config'ten gelen wait degerini guvenli int'e cevir."""
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return fallback


def _as_bool(value):
    """Config'ten gelen degeri bool'a cevir; 'false'/'0' metinleri False olur."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    return bool(value)


def _default_lethal_waits():
    return {
        style: {k: _default_wait(k, 200) for k in keys}
        for style, keys in LETHAL_WAIT_KEYS.items()
    }


def _default_twist_waits():
    return {
        style: {k: _default_wait(k, 0) for k in keys}
        for style, keys in TWIST_WAIT_KEYS.items()
    }


def _default_backdash_waits(name):
    auto_keys, off_keys = BACKDASH_WAIT_KEYS[name]
    return {k: _default_wait(k, 10) for k in auto_keys + off_keys}


def _default_super_jump_waits():
    return {
        key: _default_wait(key, 1000)
        for key in SUPER_JUMP_WAIT_KEYS.values()
    }


class AppState:
    """Tum makro, overlay ve Roblox ayarlarini tutar."""

    def __init__(self):
        self._listeners = []
        self.reset()

    # ---------------------------------------------------------------- defaults
    def reset(self):
        self.roblox_sensitivity = "0.4"
        self.roblox_check = False
        self.overlay_enabled = False
        self.overlay_locked = True
        self.hud_pos = None
        self.macros_on = True
        self.macro_toggle_hotkey = MACRO_TOGGLE_DEFAULT_HOTKEY
        self.macro_toggle_ts = 0.0

        self.lethal = {
            "enabled": False,
            "hotkey": "r",
            "style": "Dash Style 1",
            "wait_times": _default_lethal_waits(),
        }
        self.twist = {
            "enabled": False,
            "hotkey": "e",
            "style": "Dash Style 1",
            "wait_times": _default_twist_waits(),
        }
        self.backdash = {
            name: {
                "enabled": False,
                "hotkey": BACKDASH_DEFAULT_HOTKEYS[name],
                "auto_activate": True,
                "style": BACKDASH_DEFAULT_STYLE,
                "wait_times": _default_backdash_waits(name),
            }
            for name in BACKDASH_SUBS
        }
        self.super_jump = {
            "enabled": False,
            "hotkey": SUPER_JUMP_DEFAULT_HOTKEY,
            "direction": SUPER_JUMP_DEFAULT_DIRECTION,
            "style": SUPER_JUMP_DEFAULT_STYLE,
            "wait_times": _default_super_jump_waits(),
        }
        self.side_front_dash = {
            "enabled": False,
            "hotkey": SIDE_FRONT_DASH_DEFAULT_HOTKEY,
            "direction": SIDE_FRONT_DASH_DEFAULT_DIRECTION,
        }
        self.hit_x_jump = {
            "enabled": False,
            "hotkey": HIT_X_JUMP_DEFAULT_HOTKEY,
            "wait_times": {
                key: _default_wait(key, 50) for key in HIT_X_JUMP_WAIT_KEYS
            },
        }
        self.custom_macros = []

    # ------------------------------------------------------------- gozlemciler
    def subscribe(self, fn):
        """state.notify() cagrildiginda fn() calistirilir."""
        self._listeners.append(fn)
        return fn

    def unsubscribe(self, fn):
        try:
            self._listeners.remove(fn)
        except ValueError:
            pass

    def notify(self):
        for fn in list(self._listeners):
            try:
                fn()
            except Exception as exc:
                print(f"[state] on_change hatasi: {exc}")

    # ------------------------------------------------------------- yardimcilar
    def set_sensitivity(self, value):
        self.roblox_sensitivity = str(value)
        roblox_sensitivity_calculator(self.roblox_sensitivity)

    # --------------------------------------------------------- custom macros
    @staticmethod
    def custom_macro_owner(macro_id):
        return f"custom:{macro_id}"

    def find_custom_macro(self, owner):
        key = str(owner or "")
        if key.startswith("custom:"):
            key = key[len("custom:"):]
        for macro in self.custom_macros:
            if macro.get("id") == key:
                return macro
        return None

    def custom_name_taken(self, name, exclude_id=None):
        wanted = str(name or "").strip().lower()
        if not wanted:
            return False
        return any(
            macro.get("id") != exclude_id
            and str(macro.get("name") or "").strip().lower() == wanted
            for macro in self.custom_macros
        )

    def _unique_custom_name(self, base):
        base = str(base or "New Macro")
        if not self.custom_name_taken(base):
            return base
        n = 2
        while self.custom_name_taken(f"{base} {n}"):
            n += 1
        return f"{base} {n}"

    def add_custom_macro(self):
        if len(self.custom_macros) >= CUSTOM_MACRO_LIMIT:
            return None
        macro = {
            "id": "cm_" + uuid.uuid4().hex[:8],
            "name": self._unique_custom_name("New Macro"),
            "hotkey": "",
            "mode": CUSTOM_MACRO_DEFAULT_MODE,
            "enabled": False,
            "steps": [],
        }
        self.custom_macros.append(macro)
        return macro

    def remove_custom_macro(self, macro_id):
        for macro in self.custom_macros:
            if macro.get("id") == macro_id:
                self.custom_macros.remove(macro)
                return True
        return False

    def macro_settings(self, owner):
        """Sahip adina gore ('Lethal', 'Twist', 'Backdash + 1') ayar dict'i."""
        if owner == LETHAL_NAME:
            return self.lethal
        if owner == TWIST_NAME:
            return self.twist
        if owner == SUPER_JUMP_NAME:
            return self.super_jump
        if owner == SIDE_FRONT_DASH_NAME:
            return self.side_front_dash
        if owner == HIT_X_JUMP_NAME:
            return self.hit_x_jump
        if str(owner).startswith("custom:"):
            return self.find_custom_macro(owner)
        return self.backdash[owner]

    def to_hud_macros(self):
        out = []
        for name in sorted(self.owner_names()):
            settings = self.macro_settings(name)
            out.append({
                "name": name,
                "hotkey": settings.get("hotkey") or "",
                "enabled": bool(settings.get("enabled")),
            })
        for macro in sorted(self.custom_macros,
                            key=lambda m: str(m.get("name") or "").lower()):
            out.append({
                "name": macro.get("name") or "",
                "hotkey": macro.get("hotkey") or "",
                "enabled": bool(macro.get("enabled")),
            })
        return out

    @staticmethod
    def owner_names():
        return (
            LETHAL_NAME, TWIST_NAME, SUPER_JUMP_NAME,
            SIDE_FRONT_DASH_NAME, HIT_X_JUMP_NAME,
        ) + BACKDASH_SUBS

    def hotkey_conflicts(self):
        """Ayni hotkey'i kullanan, AKTIF makro gruplarini dondurur."""
        seen = {}
        for owner in self.owner_names():
            st = self.macro_settings(owner)
            if not st.get("enabled"):
                continue
            hk = (st.get("hotkey") or "").strip().lower()
            if not hk:
                continue
            seen.setdefault(hk, []).append(owner)
        for macro in self.custom_macros:
            if not macro.get("enabled"):
                continue
            hk = (macro.get("hotkey") or "").strip().lower()
            if not hk:
                continue
            seen.setdefault(hk, []).append(macro.get("name") or macro.get("id"))
        return {hk: owners for hk, owners in seen.items() if len(owners) > 1}

    # ---------------------------------------------------------------- config
    def to_dict(self):
        macros = []
        for name in sorted(self.owner_names()):
            settings = self.macro_settings(name)
            item = {
                "enabled": bool(settings.get("enabled")),
                "hotkey": settings.get("hotkey") or "",
            }
            if name in BACKDASH_SUBS:
                item["auto_activate"] = bool(settings.get("auto_activate", True))
                item["style"] = settings.get("style", BACKDASH_DEFAULT_STYLE)
            elif name == SUPER_JUMP_NAME:
                item["direction"] = settings.get(
                    "direction", SUPER_JUMP_DEFAULT_DIRECTION
                )
                item["style"] = settings.get("style", SUPER_JUMP_DEFAULT_STYLE)
            elif name == SIDE_FRONT_DASH_NAME:
                item["direction"] = settings.get(
                    "direction", SIDE_FRONT_DASH_DEFAULT_DIRECTION
                )
            elif name == HIT_X_JUMP_NAME:
                pass
            else:
                item["style"] = settings.get("style", "Dash Style 1")
            item["_wait_times"] = copy.deepcopy(settings.get("wait_times", {}))
            item["name"] = name
            macros.append(item)

        return {
            "macros": macros,
            "overlay_enabled": bool(self.overlay_enabled),
            "overlay_locked": bool(self.overlay_locked),
            "roblox_check": bool(self.roblox_check),
            "roblox_sensitivity": str(self.roblox_sensitivity),
            "hud_pos": copy.deepcopy(self.hud_pos),
            "macros_on": bool(self.macros_on),
            "macro_toggle_hotkey": str(self.macro_toggle_hotkey),
            "custom_macros": copy.deepcopy(self.custom_macros),
        }

    def from_dict(self, cfg):
        """Eski/kismi config'i yukle; eksik anahtarlari varsayilanla doldur."""
        cfg = cfg or {}
        # BUG 1 FIX: Save current custom_macros before reset; restore if config lacks them
        old_custom_macros = self.custom_macros
        self.reset()

        self.overlay_enabled = bool(cfg.get("overlay_enabled", False))
        self.overlay_locked = bool(cfg.get("overlay_locked", True))
        self.roblox_check = bool(cfg.get("roblox_check", False))
        sens = cfg.get("roblox_sensitivity", "0.4")
        self.roblox_sensitivity = str(sens)
        self.hud_pos = copy.deepcopy(cfg.get("hud_pos"))
        self.macros_on = bool(cfg.get("macros_on", True))
        self.macro_toggle_hotkey = str(
            cfg.get("macro_toggle_hotkey") or MACRO_TOGGLE_DEFAULT_HOTKEY
        )
        # Gosterim suresi yalnizca canli oturumda anlamli; config'ten tasinmaz.
        self.macro_toggle_ts = 0.0

        # BUG 1 FIX: If config doesn't have custom_macros, keep old ones
        if "custom_macros" not in cfg:
            self.custom_macros = old_custom_macros

        by_name = {}
        for m in cfg.get("macros", []) or []:
            if isinstance(m, dict) and m.get("name"):
                by_name[m["name"]] = m

        for name in (LETHAL_NAME, TWIST_NAME):
            entry = by_name.get(name)
            if not entry:
                continue
            target = self.macro_settings(name)
            target["enabled"] = bool(entry.get("enabled", False))
            target["hotkey"] = str(entry.get("hotkey") or target["hotkey"])
            style = entry.get("style")
            if style in STYLES:
                target["style"] = style
            waits = entry.get("_wait_times")
            if isinstance(waits, dict):
                merged = copy.deepcopy(target["wait_times"])
                for style_name, style_vals in waits.items():
                    if not isinstance(style_vals, dict):
                        continue
                    cur = merged.setdefault(style_name, {})
                    for k, v in style_vals.items():
                        cur[k] = _as_wait(v, cur.get(k, _default_wait(k, 0)))
                for style_name, keys in (LETHAL_WAIT_KEYS.items() if name == LETHAL_NAME
                                         else TWIST_WAIT_KEYS.items()):
                    cur = merged.setdefault(style_name, {})
                    for k in keys:
                        cur[k] = _as_wait(cur.get(k), _default_wait(k, 200 if name == LETHAL_NAME else 0))
                target["wait_times"] = merged

        for name, (auto_keys, off_keys) in BACKDASH_WAIT_KEYS.items():
            entry = by_name.get(name)
            if not entry:
                continue
            target = self.backdash[name]
            target["enabled"] = bool(entry.get("enabled", False))
            target["hotkey"] = str(entry.get("hotkey") or target["hotkey"])
            target["auto_activate"] = bool(entry.get("auto_activate", True))
            style = entry.get("style")
            if style in BACKDASH_STYLE_OPTIONS:
                target["style"] = style
            waits = entry.get("_wait_times")
            merged = copy.deepcopy(target["wait_times"])
            if isinstance(waits, dict):
                for k, v in waits.items():
                    merged[k] = _as_wait(v, merged.get(k, _default_wait(k, 10)))
            for k in auto_keys + off_keys:
                merged[k] = _as_wait(merged.get(k), _default_wait(k, 10))
            target["wait_times"] = merged

        entry = by_name.get(SUPER_JUMP_NAME)
        if entry:
            target = self.super_jump
            target["enabled"] = bool(entry.get("enabled", False))
            target["hotkey"] = str(
                entry.get("hotkey") or SUPER_JUMP_DEFAULT_HOTKEY
            )
            style = entry.get("style")
            direction = entry.get("direction")
            # Eski configlerde "style" alani aslinda Left/Right yonuydu.
            if style in SUPER_JUMP_DIRECTIONS:
                direction = style
                style = SUPER_JUMP_DEFAULT_STYLE
            if direction in SUPER_JUMP_DIRECTIONS:
                target["direction"] = direction
            if style in SUPER_JUMP_STYLES:
                target["style"] = style

            waits = entry.get("_wait_times")
            merged = copy.deepcopy(target["wait_times"])
            if isinstance(waits, dict):
                for k, v in waits.items():
                    merged[k] = _as_wait(v, merged.get(k, _default_wait(k, 1000)))
            for k in SUPER_JUMP_WAIT_KEYS.values():
                merged[k] = _as_wait(merged.get(k), _default_wait(k, 1000))
            target["wait_times"] = merged

        entry = by_name.get(SIDE_FRONT_DASH_NAME)
        if entry:
            target = self.side_front_dash
            target["enabled"] = bool(entry.get("enabled", False))
            target["hotkey"] = str(
                entry.get("hotkey") or SIDE_FRONT_DASH_DEFAULT_HOTKEY
            )
            direction = entry.get("direction")
            if direction in SIDE_FRONT_DASH_DIRECTIONS:
                target["direction"] = direction

        entry = by_name.get(HIT_X_JUMP_NAME)
        if entry:
            target = self.hit_x_jump
            target["enabled"] = bool(entry.get("enabled", False))
            target["hotkey"] = str(
                entry.get("hotkey") or HIT_X_JUMP_DEFAULT_HOTKEY
            )
            waits = entry.get("_wait_times")
            merged = copy.deepcopy(target["wait_times"])
            if isinstance(waits, dict):
                for k, v in waits.items():
                    merged[k] = _as_wait(v, merged.get(k, _default_wait(k, 50)))
            for k in HIT_X_JUMP_WAIT_KEYS:
                merged[k] = _as_wait(merged.get(k), _default_wait(k, 50))
            target["wait_times"] = merged

        seen_ids = set()
        custom = []
        for entry in cfg.get("custom_macros", []) or []:
            if not isinstance(entry, dict):
                continue
            macro_id = str(entry.get("id") or "").strip()
            if not macro_id or macro_id in seen_ids:
                macro_id = "cm_" + uuid.uuid4().hex[:8]
                while macro_id in seen_ids:
                    macro_id = "cm_" + uuid.uuid4().hex[:8]
            seen_ids.add(macro_id)
            mode = entry.get("mode")
            name = str(entry.get("name") or "").strip() or "New Macro"
            steps = []
            raw_steps = entry.get("steps")
            if isinstance(raw_steps, list):
                for step in raw_steps:
                    if (isinstance(step, dict)
                            and step.get("type") in CUSTOM_MACRO_STEP_TYPES):
                        steps.append(copy.deepcopy(step))
            custom.append({
                "id": macro_id,
                "name": name,
                "hotkey": str(entry.get("hotkey") or "").strip(),
                "mode": (mode if mode in CUSTOM_MACRO_MODES
                         else CUSTOM_MACRO_DEFAULT_MODE),
                "enabled": _as_bool(entry.get("enabled", False)),
                "steps": steps,
            })
            if len(custom) >= CUSTOM_MACRO_LIMIT:
                break
        self.custom_macros = custom

        return self
