"""Backdash style + Super Jump state/config testi."""
import sys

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
      s.super_jump == {"enabled": False, "hotkey": "c", "style": "Left Dash"},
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
      and s.super_jump["style"] == "Left Dash", str(s.super_jump))

cfg = {
    "macros": [
        {"name": "Backdash + 1", "enabled": True, "hotkey": "z",
         "style": "Low Ping", "_wait_times": {"wait12": 99}},
        {"name": "Super Jump", "enabled": True, "hotkey": "g",
         "style": "Right Dash"},
    ],
    "overlay_enabled": False,
    "overlay_locked": True,
    "roblox_check": False,
    "roblox_sensitivity": "0.4",
}
s.from_dict(cfg)
check("Low Ping stili yuklendi", s.backdash["Backdash + 1"]["style"] == "Low Ping")
check("Super Jump config yuklendi",
      s.super_jump == {"enabled": True, "hotkey": "g", "style": "Right Dash"},
      str(s.super_jump))

out = s.to_dict()
by_name = {m["name"]: m for m in out["macros"]}
check("to_dict backdash style", by_name["Backdash + 1"]["style"] == "Low Ping")
check("to_dict super jump style", by_name["Super Jump"]["style"] == "Right Dash")
check("Super Jump _wait_times icermiyor", "_wait_times" not in by_name["Super Jump"],
      str(by_name["Super Jump"]))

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
