"""Backdash style + Super Jump state/config testi."""
import sys

import _bootstrap  # noqa: F401
from state import AppState

FAILED = []


def check(label, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + f" | {label}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILED.append(label)


s = AppState()
check("Tum backdash varsayilan Style 1",
      all(v["style"] == "Style 1" for v in s.backdash.values()),
      str({k: v["style"] for k, v in s.backdash.items()}))
check("Super Jump varsayilanlari",
      s.super_jump == {
          "enabled": False,
          "hotkey": "c",
          "direction": "Left Dash",
          "style": "Style 1",
          "wait_times": {"wait28": 1000, "wait29": 1000},
      },
      str(s.super_jump))
check("owner_names Super Jump iceriyor", "Super Jump" in s.owner_names(),
      str(s.owner_names()))
check("macro_settings Super Jump donduruyor",
      s.macro_settings("Super Jump") is s.super_jump)

legacy = {
    "macros": [{
        "name": "Backdash + 1", "enabled": True, "hotkey": "z",
        "_wait_times": {"wait12": 99},
    }],
}
s.from_dict(legacy)
check("Eski config backdash Style 1", s.backdash["Backdash + 1"]["style"] == "Style 1")
check("Eski config wait korunuyor", s.backdash["Backdash + 1"]["wait_times"]["wait12"] == 99,
      str(s.backdash["Backdash + 1"]["wait_times"]))
check("Eski config Super Jump varsayilan",
      s.super_jump["hotkey"] == "c" and s.super_jump["enabled"] is False
      and s.super_jump["style"] == "Style 1"
      and s.super_jump["direction"] == "Left Dash", str(s.super_jump))

cfg = {
    "macros": [
        {"name": "Backdash + 1", "enabled": True, "hotkey": "z",
         "style": "Low Ping", "_wait_times": {"wait12": 99}},
        {"name": "Super Jump", "enabled": True, "hotkey": "g",
         "direction": "Right Dash", "style": "Tab Mode",
         "_wait_times": {"wait29": 77}},
    ],
    "overlay_enabled": False,
    "overlay_locked": True,
    "roblox_check": False,
    "roblox_sensitivity": "0.4",
}
s.from_dict(cfg)
check("Low Ping stili yuklendi", s.backdash["Backdash + 1"]["style"] == "Low Ping")
check("Super Jump config yuklendi",
      s.super_jump == {
          "enabled": True,
          "hotkey": "g",
          "direction": "Right Dash",
          "style": "Tab Mode",
          "wait_times": {"wait28": 1000, "wait29": 77},
      },
      str(s.super_jump))

out = s.to_dict()
by_name = {m["name"]: m for m in out["macros"]}
check("to_dict backdash style", by_name["Backdash + 1"]["style"] == "Low Ping")
check("to_dict super jump style", by_name["Super Jump"]["style"] == "Tab Mode")
check("to_dict super jump direction", by_name["Super Jump"]["direction"] == "Right Dash")
check("to_dict super jump waits",
      by_name["Super Jump"]["_wait_times"] == {"wait28": 1000, "wait29": 77},
      str(by_name["Super Jump"]))

# Eski config "style" alaninda yon tutuyordu; Style 1'e tasinmali.
s.from_dict({"macros": [{"name": "Super Jump", "style": "Right Dash"}]})
check("Eski yon stili Style 1'e tasindi",
      s.super_jump["direction"] == "Right Dash"
      and s.super_jump["style"] == "Style 1", str(s.super_jump))

s.from_dict({"macros": [{"name": "Backdash + 2", "style": "Bogus"}]})
check("Gecersiz stil Style 1'e duser",
      s.backdash["Backdash + 2"]["style"] == "Style 1")

s = AppState()
s.super_jump.update(enabled=True, hotkey="c")
s.backdash["Backdash + 3"].update(enabled=True, hotkey="c")
conf = s.hotkey_conflicts()
check("Ayni hotkey'li aktif makrolar tespit edildi",
      conf.get("c") == ["Super Jump", "Backdash + 3"], str(conf))
s.backdash["Backdash + 3"]["enabled"] = False
check("Kapali makro cakisma sayilmaz", s.hotkey_conflicts() == {},
      str(s.hotkey_conflicts()))

print("\n" + "=" * 46)
if FAILED:
    print(f"SONUC: {len(FAILED)} KONTROL BASARISIZ -> {FAILED}")
    sys.exit(1)
print("SONUC: TUM KONTROLLER GECTI")
