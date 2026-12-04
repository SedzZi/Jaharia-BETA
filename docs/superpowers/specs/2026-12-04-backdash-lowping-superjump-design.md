# Backdash Low Ping + Super Jump Design

**Date:** 2026-12-04
**Status:** Approved by user in conversation.

## Intent

Add a second Backdash macro style (`Low Ping`) while preserving the current
`Style 1` behavior, add a new `Super Jump` macro tab with Left/Right Dash
styles, and fix the overlay's ragged black row backgrounds.

## Goals

- Each `Backdash + 1..4` has a `style` field: `Style 1` or `Low Ping`.
- The style selector sits directly to the right of the Auto Activate selector.
- `Style 1` keeps the existing hand-authored macros, wait-time fields and previews.
- `Low Ping` uses the fixed `hold` macros supplied by the user; wait-time fields are hidden.
- New `Super Jump` tab with one ON MACRO checkbox, one hotkey (default `C`),
  and one style selector: `Left Dash` / `Right Dash`.
- Super Jump appears in the overlay like other macros.
- Overlay uses one uniform black background panel instead of per-row boxes.
- Old configs load unchanged: missing Backdash style defaults to `Style 1`;
  missing Super Jump defaults to disabled / `c` / `Left Dash`.

## Non-goals

- No new dependencies.
- No redesign of Lethal, Twist or General tabs.
- No changes to existing saved config files.
- No new wait-time controls for Low Ping or Super Jump.

## Data Model

`state.py`:

```python
BACKDASH_STYLE_OPTIONS = ("Style 1", "Low Ping")
SUPER_JUMP_NAME = "Super Jump"
SUPER_JUMP_STYLES = ("Left Dash", "Right Dash")
SUPER_JUMP_DEFAULT_HOTKEY = "c"
```

`AppState.backdash[name]` gains `"style": "Style 1"`.

New group:

```python
self.super_jump = {
    "enabled": False,
    "hotkey": "c",
    "style": "Left Dash",
}
```

`owner_names()` includes `Super Jump`; `macro_settings("Super Jump")` returns
`self.super_jump`.

Config format:

- Backdash macros add `"style"`.
- Super Jump is one entry in `macros` with `name`, `enabled`, `hotkey`, `style`.
- `from_dict` rejects unknown style values and falls back to defaults.

## Macros

`engine/macros.py` adds:

- `backdashNlow()` for N=1..4: hold N, then hold S with Q held.
- `backdashNlowstyleoff()` for N=1..4: tap N, wait 10 ms, hold mouse_left,
  hold S with Q held, wait 10 ms, tap N.
- `superjumpleft()`: hold A, wait 5 ms, hold Space, tap Q, wait 10 ms.
- `superjumpright()`: same with D.

Lookup tables:

```python
BACKDASH_LOW_MACROS_ON = {...}
BACKDASH_LOW_MACROS_OFF = {...}
SUPER_JUMP_MACROS = {"Left Dash": superjumpleft, "Right Dash": superjumpright}
```

## Hotkeys

`hotkeys.py`:

- Backdash dispatch selects the style table, then Auto On/Off table.
- New `_trigger_super_jump(name)` uses `state.super_jump` and the selected style.
- Master Macro Toggle still gates every macro.
- If two enabled macros share a hotkey, only one runs. Priority is
  Lethal > Twist > Super Jump > Backdash, so the new Super Jump default `c`
  wins over Backdash + 3's default `c`.
- `AppState.hotkey_conflicts()` reports duplicate enabled hotkeys; the
  Backdash and Super Jump tabs show a warning snack so the user can
  reassign one of them.

## UI

`ui/theme.py`: `style_dropdown(..., label_text="Dash Style:")` gains an optional
label so Backdash can show `Style:`.

`ui/tab_backdash.py`:

- Controls row: hotkey box, Auto Activate popup, style popup.
- Below: settings (left) and preview (right).
- `Style 1`: existing wait fields and previews.
- `Low Ping`: no wait fields; preview shows fixed hold sequence.
- Style/Auto changes rebuild settings and preview immediately.

`ui/tab_super_jump.py`:

- Title, ON MACRO, hotkey box, style popup.
- Preview:
  - Left Dash: A, 5 ms, Space, Q, 10 ms.
  - Right Dash: D, 5 ms, Space, Q, 10 ms.

`main.py`: register the new tab and sidebar button.

## Overlay

`macro_hud.py`:

- Draw one black rectangle `0,0,width,height` behind all rows.
- Remove the per-row black rectangles.
- Keep row text/bar colors and existing macro-on/off gray behavior.
- Keep right-edge anchoring and 10-second Macro Toggle row.

## Test Strategy

- State/config: old config defaults, new fields round-trip.
- Engine: exact key/sleep sequences for Low Ping and Super Jump.
- Hotkeys: style dispatch, auto on/off, Super Jump, master toggle.
- Backdash UI: style selector, Low Ping hides waits, previews, triggers.
- Super Jump UI: build, capture, style changes, HUD state.
- Overlay: single background rectangle and right-edge anchoring.
- Regression: `_chk_xy.py`, `_hunt_wait.py`, `_apply_no_tabs.py`,
  `_toggle_test.py`, app smoke test.
