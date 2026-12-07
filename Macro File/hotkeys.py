"""Global klavye dinleyicisi, hotkey yakalama ve makro tetikleme.

Tek bir keyboard.hook dinleyicisi kurulur; hangi makronun calacagi AppState'ten
okunur. Boylece sekmeler kurulmasa da dinleyiciler acilistan itibaren aktiftir.
"""
import threading
import time

import keyboard

from engine import macros
from state import (
    BACKDASH_SUBS,
    HIT_X_JUMP_NAME,
    HIT_X_JUMP_WAIT_KEYS,
    LETHAL_NAME,
    MACRO_TOGGLE_NAME,
    SIDE_FRONT_DASH_NAME,
    SUPER_JUMP_NAME,
    SUPER_JUMP_WAIT_KEYS,
    TWIST_NAME,
)

_MODIFIERS = (
    "ctrl", "alt", "shift",
    "left ctrl", "right ctrl", "left alt", "right alt",
    "left shift", "right shift",
    "left windows", "right windows", "left cmd", "right cmd",
)

_LETHAL_MAP = {
    "Dash Style 1": ("wait4", macros.lethaldashstyle1),
    "Dash Style 2": ("wait5", macros.lethaldashstyle2),
    "Dash Style 3": ("wait11", macros.lethaldashstyle3),
}

_TWIST_MAP = {
    "Dash Style 1": macros.twistdashstyle1,
    "Dash Style 2": macros.twistdashstyle2,
    "Dash Style 3": macros.twistdashstyle3,
}

_BACKDASH_STYLE_TABLES = {
    "Style 1": (macros.BACKDASH_MACROS_ON, macros.BACKDASH_MACROS_OFF),
    "Low Ping": (macros.BACKDASH_LOW_MACROS_ON, macros.BACKDASH_LOW_MACROS_OFF),
}


class HotkeyManager:
    def __init__(self, state, refresh_hud=None):
        self.state = state
        self.refresh_hud = refresh_hud or (lambda: None)
        self._down_keys = set()
        self._capture_owner = None
        self._capture_done = None
        self._capture_target = None
        self._hold_stops = {}
        self._started = False

    # ------------------------------------------------------------- yasam dongusu
    def start(self):
        if self._started:
            return
        # on_press + on_release birlikte kullanilamaz: keyboard kutuphanesi
        # bir handler True donunce sonrakileri atliyor ve on_release hic
        # cagrilmiyor. Tek hook hem down hem up olaylarini alir.
        keyboard.hook(self._on_event)
        self._started = True

    # ---------------------------------------------------------------- olaylar
    def _on_event(self, event):
        etype = (getattr(event, "event_type", "") or "").lower()
        name = (getattr(event, "name", "") or "").lower()
        if not name:
            return
        if etype == "up":
            self._stop_hold(name)
            self._down_keys.discard(name)
            return
        if etype != "down":
            return
        self._on_press(event)

    def _on_press(self, event):
        name = (getattr(event, "name", "") or "").lower()
        if not name:
            return
        # Auto-repeat korumasi: tus birakilana kadar ikinci tetik yok.
        if name in self._down_keys:
            return
        self._down_keys.add(name)

        try:
            if self._capture_owner is not None:
                self._handle_capture_key(name)
                return
            self._trigger(name)
        except Exception as exc:
            print(f"[hotkeys] tetikleme hatasi: {exc}")

    # ---------------------------------------------------------------- capture
    def begin_capture(self, owner, on_done, target=None):
        """owner icin hotkey yakalamayi baslat. Ayni owner tekrar cagrilirsa iptal.

        target verilirse kombinasyon state yerine o dict'e yazilir; boylece
        ayar penceresi kaydetmeden kapatildiginda state kirlenmez.
        """
        if self._capture_owner == owner:
            self.cancel_capture(owner)
            return False
        if self._capture_owner is not None:
            self.cancel_capture()  # baska sekmede yarim kalan capture'i kapat
        self._capture_owner = owner
        self._capture_done = on_done
        self._capture_target = target
        return True

    def cancel_capture(self, owner=None):
        if self._capture_owner is None:
            return
        if owner is not None and owner != self._capture_owner:
            return
        current, done = self._capture_owner, self._capture_done
        self._capture_owner = None
        self._capture_done = None
        self._capture_target = None
        if done is not None:
            try:
                done(current, None)
            except Exception as exc:
                print(f"[hotkeys] capture iptal callback hatasi: {exc}")

    def _handle_capture_key(self, name):
        if name == "esc":
            self._finish_capture(None)
            return
        if name in _MODIFIERS:
            return  # modifier tek basina; kombinasyon beklenir
        mods = [m for m in ("ctrl", "alt", "shift") if keyboard.is_pressed(m)]
        combo = "+".join(mods + [name])
        self._finish_capture(combo)

    def _finish_capture(self, combo):
        owner, done = self._capture_owner, self._capture_done
        target = self._capture_target
        self._capture_owner = None
        self._capture_done = None
        self._capture_target = None
        if owner is None:
            return
        try:
            if combo:
                if target is not None:
                    target["hotkey"] = combo
                elif owner == MACRO_TOGGLE_NAME:
                    self.state.macro_toggle_hotkey = combo
                else:
                    self.state.macro_settings(owner)["hotkey"] = combo
            if done is not None:
                done(owner, combo)
            self.refresh_hud()
        except Exception as exc:
            print(f"[hotkeys] capture tamamlama hatasi: {exc}")

    # ---------------------------------------------------------------- tetikleme
    @staticmethod
    def _matches(hotkey, name):
        parts = (hotkey or "").split("+")
        need_mods, key = parts[:-1], parts[-1]
        if name != key:
            return False
        for m in need_mods:
            if not keyboard.is_pressed(m):
                return False
        if not need_mods:
            for m in ("ctrl", "alt", "shift"):
                if keyboard.is_pressed(m):
                    return False
        return True

    def _roblox_allows(self):
        if not self.state.roblox_check:
            return True
        from engine.roblox import is_roblox_active
        return is_roblox_active()

    def _trigger(self, name):
        # Master toggle once bakilir; tetiklendiyse ayni basista makro calismaz.
        try:
            if self._trigger_macro_toggle(name):
                return
        except Exception as exc:
            print(f"[hotkeys] macro toggle hatasi: {exc}")

        # Master kapaliyken hicbir makro calismaz.
        if not self.state.macros_on:
            return

        owners = self._matching_owners(name)
        if len(owners) > 1:
            print(f"[hotkeys] '{name}' birden fazla makroda: "
                  f"{', '.join(owners)}")
            # Ayni tusu paylasan makrolardan yalnizca birini calistir.
            # Oncelik: Lethal > Twist > Super Jump > Backdash.
            winner = owners[0]
            if winner == LETHAL_NAME:
                self._trigger_lethal(name)
            elif winner == TWIST_NAME:
                self._trigger_twist(name)
            elif winner == SUPER_JUMP_NAME:
                self._trigger_super_jump(name)
            elif winner == SIDE_FRONT_DASH_NAME:
                self._trigger_side_front_dash(name)
            elif winner == HIT_X_JUMP_NAME:
                self._trigger_hit_x_jump(name)
            elif winner in BACKDASH_SUBS:
                self._trigger_backdash(name)
            # BUG 6 FIX: Still try custom macro if it also matches
            self._trigger_custom(name)
            return

        # Her grup ayri denenir; biri hata verse de digerleri etkilenmez
        # (eski yapida her dinleyici kendi try/except'ine sahipti).
        for fn in (
            self._trigger_lethal,
            self._trigger_twist,
            self._trigger_backdash,
            self._trigger_super_jump,
            self._trigger_side_front_dash,
            self._trigger_hit_x_jump,
            self._trigger_custom,
        ):
            try:
                fn(name)
            except Exception as exc:
                print(f"[hotkeys] {fn.__name__} hatasi: {exc}")

    def _matching_owners(self, name):
        owners = []
        for owner in self.state.owner_names():
            st = self.state.macro_settings(owner)
            if not st.get("enabled"):
                continue
            if self._matches(st.get("hotkey") or "", name):
                owners.append(owner)
        return owners

    def _trigger_macro_toggle(self, name):
        hotkey = self.state.macro_toggle_hotkey or "f4"
        if not self._matches(hotkey, name):
            return False
        self.state.macros_on = not self.state.macros_on
        self.state.macro_toggle_ts = time.time()
        self.state.notify()
        self.refresh_hud()
        print(f"[hotkeys] makrolar {'ACIK' if self.state.macros_on else 'KAPALI'}")
        return True

    def _trigger_lethal(self, name):
        st = self.state.lethal
        style = st.get("style")
        if not st.get("enabled") or style not in _LETHAL_MAP:
            return
        if not self._matches(st.get("hotkey") or "r", name):
            return
        wait_key, macro_fn = _LETHAL_MAP[style]
        waits = st.get("wait_times", {}).get(style, {})
        try:
            macros.WAIT_TIMES[wait_key] = int(waits[wait_key])
        except (KeyError, TypeError, ValueError):
            pass
        if not self._roblox_allows():
            return
        macros.run_macro(macro_fn)

    def _trigger_twist(self, name):
        st = self.state.twist
        style = st.get("style")
        if not st.get("enabled") or style not in _TWIST_MAP:
            return
        if not self._matches(st.get("hotkey") or "e", name):
            return
        macros.WAIT_TIMES.update(st.get("wait_times", {}).get(style, {}))
        if not self._roblox_allows():
            return
        macros.run_macro(_TWIST_MAP[style])

    def _trigger_backdash(self, name):
        for sub, st in self.state.backdash.items():
            if not st.get("enabled"):
                continue
            if not self._matches(st.get("hotkey") or "s", name):
                continue
            if not self._roblox_allows():
                continue
            style = st.get("style", "Style 1")
            on_table, off_table = _BACKDASH_STYLE_TABLES.get(
                style, _BACKDASH_STYLE_TABLES["Style 1"]
            )
            if style == "Style 1":
                waits = st.get("wait_times", {})
                macros.WAIT_TIMES.update(
                    {k: v for k, v in waits.items()
                     if isinstance(k, str) and k.startswith("wait")}
                )
            table = on_table if st.get("auto_activate", True) else off_table
            macros.run_macro(table[sub])

    def _trigger_super_jump(self, name):
        st = self.state.super_jump
        style = st.get("style", "Style 1")
        direction = st.get("direction", "Left Dash")
        if not st.get("enabled"):
            return
        if not self._matches(st.get("hotkey") or "c", name):
            return
        if style == "Tab Mode":
            table = macros.SUPER_JUMP_TAB_MACROS
            wait_key = SUPER_JUMP_WAIT_KEYS.get(direction)
            if wait_key:
                waits = st.get("wait_times", {})
                try:
                    macros.WAIT_TIMES[wait_key] = int(
                        waits[wait_key]
                    )
                except (KeyError, TypeError, ValueError):
                    pass
        else:
            table = macros.SUPER_JUMP_STYLE1_MACROS
        macro_fn = table.get(direction)
        if macro_fn is None:
            return
        if not self._roblox_allows():
            return
        macros.run_macro(macro_fn)

    def _trigger_side_front_dash(self, name):
        st = self.state.side_front_dash
        if not st.get("enabled"):
            return
        if not self._matches(st.get("hotkey") or "g", name):
            return
        direction = st.get("direction", "Left Dash")
        macro_fn = macros.SIDE_FRONT_DASH_MACROS.get(direction)
        if macro_fn is None:
            return
        if not self._roblox_allows():
            return
        macros.run_macro(macro_fn)

    def _trigger_hit_x_jump(self, name):
        st = self.state.hit_x_jump
        if not st.get("enabled"):
            return
        if not self._matches(st.get("hotkey") or "h", name):
            return
        waits = st.get("wait_times", {})
        for wait_key in HIT_X_JUMP_WAIT_KEYS:
            try:
                macros.WAIT_TIMES[wait_key] = int(waits[wait_key])
            except (KeyError, TypeError, ValueError):
                pass
        if not self._roblox_allows():
            return
        macros.run_macro(macros.hitxjump)

    def _trigger_custom(self, name):
        for macro in self.state.custom_macros:
            if not macro.get("enabled"):
                continue
            if not self._matches(macro.get("hotkey") or "", name):
                continue
            if not self._roblox_allows():
                continue
            if macro.get("mode") == "hold":
                stop = threading.Event()
                if macros.run_custom_macro_hold(macro, stop):
                    self._hold_stops[name] = stop
                    threading.Thread(
                        target=self._watch_hold,
                        args=(name, stop),
                        daemon=True,
                    ).start()
            else:
                macros.run_custom_macro(macro)

    def _watch_hold(self, name, stop):
        """Tus birakma olayi kacirilirsa hold'u ve kilidi kurtarir."""
        while not stop.wait(0.25):
            try:
                pressed = keyboard.is_pressed(name)
            except Exception:
                return
            if not pressed:
                stop.set()
                if self._hold_stops.get(name) is stop:
                    self._hold_stops.pop(name, None)
                self._down_keys.discard(name)
                return

    def _stop_hold(self, name):
        stop = self._hold_stops.pop(name, None)
        if stop is not None:
            stop.set()
