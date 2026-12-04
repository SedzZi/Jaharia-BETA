# Backdash Low Ping + Super Jump Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add Low Ping styles to every Backdash macro, add a Super Jump tab with Left/Right Dash styles, and make the overlay background uniform.

**Architecture:** Extend `AppState` and config conversion first, then add macro bodies and hotkey dispatch, then build the Backdash/Super Jump UI, then fix overlay rendering. Each layer is verified by a standalone test script before the next layer.

**Tech Stack:** Python 3.12, Flet 0.28, Tkinter overlay, ctypes input layer.

**Spec:** `docs/superpowers/specs/2026-12-04-backdash-lowping-superjump-design.md`

## Global Constraints

- Preserve existing `Style 1` Backdash behavior, hotkeys and wait values exactly.
- No new dependencies.
- Existing `configs/*.json` must keep loading; missing new keys use defaults.
- Super Jump default hotkey is `c`; style default is `Left Dash`.
- Right Dash holds `d`; Left Dash holds `a`.
- `engine/` must not import UI modules.
- Tests must patch input functions; they must never press real keys or move the real mouse.

## Review Focus

- Old config without `style`/Super Jump loads without KeyError and preserves current Backdash behavior.
- Low Ping uses fixed timings and never reads wait fields.
- Style switching while a macro is enabled dispatches the correct macro table.
- Super Jump hotkey capture updates config/HUD immediately.
- Overlay stays anchored to the right edge when the 10-second toggle row appears/disappears.

---

### Task 1: State and config model

**Files:**
- Modify: `state.py`
- Test: `_state_styles_test.py` (create)

**Interfaces:**
- Produces: `BACKDASH_STYLE_OPTIONS = ("Style 1", "Low Ping")`
- Produces: `SUPER_JUMP_NAME = "Super Jump"`, `SUPER_JUMP_STYLES`, `SUPER_JUMP_DEFAULT_HOTKEY = "c"`
- Produces: `AppState.super_jump` dict and `AppState.backdash[name]["style"]`
- Produces: `AppState.owner_names()` includes `Super Jump`
- Produces: `to_dict()` emits `style` for Backdash and Super Jump; Super Jump has no `_wait_times`

- [ ] **Step 1: Write the failing test**

`_state_styles_test.py` must assert:

```python
s = AppState()
assert all(v["style"] == "Style 1" for v in s.backdash.values())
assert s.super_jump == {"enabled": False, "hotkey": "c", "style": "Left Dash"}
assert "Super Jump" in s.owner_names()

legacy = {"macros": [{"name": "Backdash + 1", "enabled": True, "hotkey": "z",
                      "_wait_times": {"wait12": 99}}]}
s.from_dict(legacy)
assert s.backdash["Backdash + 1"]["style"] == "Style 1"
assert s.backdash["Backdash + 1"]["wait_times"]["wait12"] == 99
assert s.super_jump["hotkey"] == "c" and s.super_jump["enabled"] is False

cfg = {
    "macros": [
        {"name": "Backdash + 1", "enabled": True, "hotkey": "z",
         "style": "Low Ping", "_wait_times": {"wait12": 99}},
        {"name": "Super Jump", "enabled": True, "hotkey": "g",
         "style": "Right Dash"},
    ],
    "overlay_enabled": False, "overlay_locked": True,
    "roblox_check": False, "roblox_sensitivity": "0.4",
}
s.from_dict(cfg)
assert s.backdash["Backdash + 1"]["style"] == "Low Ping"
assert s.super_jump == {"enabled": True, "hotkey": "g", "style": "Right Dash"}
out = s.to_dict()
by_name = {m["name"]: m for m in out["macros"]}
assert by_name["Backdash + 1"]["style"] == "Low Ping"
assert by_name["Super Jump"]["style"] == "Right Dash"
assert "_wait_times" not in by_name["Super Jump"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python _state_styles_test.py`
Expected: FAIL with missing `style` / `super_jump`.

- [ ] **Step 3: Implement state changes**

In `state.py`:
- Add constants next to existing names.
- Add `"style": "Style 1"` to each Backdash default.
- Add `self.super_jump` in `reset()`.
- Include Super Jump in `owner_names()` and `macro_settings()`.
- In `from_dict`, set Backdash style only when it is one of `BACKDASH_STYLE_OPTIONS`; parse Super Jump after Lethal/Twist.
- In `to_dict`, emit `style` for every group; skip `_wait_times` for Super Jump.

- [ ] **Step 4: Run test to verify it passes**

Run: `python _state_styles_test.py`
Expected: `SONUC: TUM KONTROLLER GECTI`.

- [ ] **Step 5: Commit**

```bash
git add state.py _state_styles_test.py
git commit -m "feat: add backdash styles and super jump state"
```

---

### Task 2: Macro bodies and tables

**Files:**
- Modify: `engine/macros.py`
- Test: `_macro_sequences_test.py` (create)

**Interfaces:**
- Produces: `backdash1low()` .. `backdash4low()`
- Produces: `backdash1lowstyleoff()` .. `backdash4lowstyleoff()`
- Produces: `superjumpleft()`, `superjumpright()`
- Produces: `BACKDASH_LOW_MACROS_ON`, `BACKDASH_LOW_MACROS_OFF`, `SUPER_JUMP_MACROS`

- [ ] **Step 1: Write the failing test**

Patch `engine.macros.hold`, `press_key`, `sleep_ms` with event recorders. Assert exact sequences:

```python
# backdash1low
[("down","1"),("up","1"),("down","s"),("down","q"),("up","q"),("up","s")]

# backdash1lowstyleoff
[("tap","1"),("sleep",10),("down","mouse_left"),("up","mouse_left"),
 ("down","s"),("down","q"),("up","q"),("up","s"),("sleep",10),("tap","1")]

# superjumpleft
[("down","a"),("sleep",5),("down","space"),("tap","q"),("sleep",10),
 ("up","space"),("up","a")]

# superjumpright uses "d" instead of "a".
```

Also assert all four low tables map the right names and both super jump styles exist.

- [ ] **Step 2: Run test to verify it fails**

Run: `python _macro_sequences_test.py`
Expected: FAIL with `AttributeError: backdash1low`.

- [ ] **Step 3: Implement macro bodies**

Add the ten functions and three lookup tables exactly as written in the spec. Reuse `hold`, `press_key` and `sleep_ms`; do not add new input primitives.

- [ ] **Step 4: Run test to verify it passes**

Run: `python _macro_sequences_test.py`
Expected: `SONUC: TUM KONTROLLER GECTI`.

- [ ] **Step 5: Commit**

```bash
git add engine/macros.py _macro_sequences_test.py
git commit -m "feat: add low ping and super jump macros"
```

---

### Task 3: Hotkey dispatch

**Files:**
- Modify: `hotkeys.py`
- Test: `_hotkeys_styles_test.py` (create)

**Interfaces:**
- Consumes: macro tables from Task 2.
- Produces: `_trigger_backdash` selects `(style, auto_activate)` table.
- Produces: `_trigger_super_jump(name)` and inclusion in `_trigger`.

- [ ] **Step 1: Write the failing test**

Use a stub keyboard (`is_pressed -> False`), patch `engine.macros.run_macro` to record `fn.__name__`, and drive `HotkeyManager._trigger(name)`.

Assert:

```python
# Backdash + 1, hotkey z
style "Style 1", auto True  -> "backdash1"
style "Style 1", auto False -> "backdash1styleoff"
style "Low Ping", auto True -> "backdash1low"
style "Low Ping", auto False -> "backdash1lowstyleoff"

# Super Jump, hotkey c
style "Left Dash"  -> "superjumpleft"
style "Right Dash" -> "superjumpright"

# master off: no run_macro calls
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python _hotkeys_styles_test.py`
Expected: FAIL because Low Ping and Super Jump are not dispatched.

- [ ] **Step 3: Implement dispatch**

Add a style table map, select it in `_trigger_backdash`, add `_trigger_super_jump`, and include it in the guarded group loop. Keep `_roblox_allows()` and master toggle behavior.

- [ ] **Step 4: Run test to verify it passes**

Run: `python _hotkeys_styles_test.py`
Expected: `SONUC: TUM KONTROLLER GECTI`.

- [ ] **Step 5: Commit**

```bash
git add hotkeys.py _hotkeys_styles_test.py
git commit -m "feat: dispatch backdash styles and super jump"
```

---

### Task 4: Backdash UI

**Files:**
- Modify: `ui/theme.py`
- Modify: `ui/tab_backdash.py`
- Test: `_hunt_wait.py` (extend)

**Interfaces:**
- Produces: `theme.style_dropdown(styles, current, on_select, label_text="Dash Style:")`
- Backdash controls row becomes `[hotkey_box, auto_popup, style_popup]`.
- `Style 1` keeps wait fields; `Low Ping` shows a short fixed-timing note instead.

- [ ] **Step 1: Extend the failing UI test**

In `_hunt_wait.py`:
- Locate Auto Activate popup by text `Auto Activate:` and style popup by `Style:`.
- Assert default style is `Style 1`.
- Select `Low Ping`; assert wait fields disappear and preview includes the low-ping keys.
- With Auto On: press `z` and assert `[("down","1"),("up","1"),("down","s"),("down","q"),("up","q"),("up","s")]`.
- With Auto Off: assert `1 -> click -> S+Q -> 1`.
- Switch back to `Style 1`; assert `321/654` wait values are still intact.

- [ ] **Step 2: Run test to verify it fails**

Run: `python _hunt_wait.py`
Expected: FAIL because the style selector and Low Ping UI do not exist.

- [ ] **Step 3: Implement Backdash UI**

Add the optional label to `theme.style_dropdown`. In `tab_backdash.py` add the style popup to the right of Auto Activate, rebuild settings/preview on change, hide wait controls for Low Ping, and add the Low Ping preview steps.

- [ ] **Step 4: Run test to verify it passes**

Run: `python _hunt_wait.py`
Expected: `SONUC: TUM KONTROLLER GECTI`.

- [ ] **Step 5: Commit**

```bash
git add ui/theme.py ui/tab_backdash.py _hunt_wait.py
git commit -m "feat: add backdash style selector and low ping ui"
```

---

### Task 5: Super Jump tab

**Files:**
- Create: `ui/tab_super_jump.py`
- Modify: `main.py`
- Test: `_super_jump_test.py` (create)

**Interfaces:**
- Produces: `ui.tab_super_jump.build(page, state, ctx)`.
- `main._TABS["super_jump"]` points to it; sidebar label is `Super Jump`.

- [ ] **Step 1: Write the failing test**

Use a fake page and the existing app harness pattern. Assert:
- Super Jump sidebar button exists and opens the tab.
- `ON MACRO`, hotkey `C`, and styles `Left Dash`/`Right Dash` exist.
- Enable + press `c` runs `superjumpleft`.
- Switching to `Right Dash` and pressing `c` runs `superjumpright`.
- Hotkey capture changes it to `k`; `k` triggers and `c` no longer triggers.
- `hud_bridge.write_state` contains a `Super Jump` entry.

- [ ] **Step 2: Run test to verify it fails**

Run: `python _super_jump_test.py`
Expected: FAIL because the tab does not exist.

- [ ] **Step 3: Implement the tab and registration**

Build the tab in the same pattern as `tab_lethal.py` with a style dropdown, preview and capture. Register it in `main.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python _super_jump_test.py`
Expected: `SONUC: TUM KONTROLLER GECTI`.

- [ ] **Step 5: Commit**

```bash
git add ui/tab_super_jump.py main.py _super_jump_test.py
git commit -m "feat: add super jump tab"
```

---

### Task 6: Overlay background and Super Jump indicator

**Files:**
- Modify: `macro_hud.py`
- Test: `_overlay_test.py` (create)

**Interfaces:**
- Consumes: HUD state with `Super Jump`.
- Produces: one background rectangle `(0, 0, width, height)` with `BOX_FILL`.
- Produces: no per-row `BOX_FILL` rectangles.

- [ ] **Step 1: Write the failing test**

Create `HudOverlay` with four Backdash rows + Super Jump. Assert:
- exactly one rectangle with `fill == "#050505"`;
- its coords are `(0, 0, width, height)`;
- `Super Jump` text is rendered;
- after placing at the right edge, showing and hiding the toggle row keeps the right edge at screen width.

- [ ] **Step 2: Run test to verify it fails**

Run: `python _overlay_test.py`
Expected: FAIL because per-row boxes exist and Super Jump is not in HUD state.

- [ ] **Step 3: Implement overlay fix**

Draw a single background rectangle before text. Remove per-row background rectangles. Keep text/bar colors, gray-out behavior and right-edge anchoring.

- [ ] **Step 4: Run test to verify it passes**

Run: `python _overlay_test.py`
Expected: `SONUC: TUM KONTROLLER GECTI`.

- [ ] **Step 5: Commit**

```bash
git add macro_hud.py _overlay_test.py
git commit -m "fix: use uniform overlay background"
```

---

### Task 7: Full regression

**Files:**
- Modify: `_apply_no_tabs.py`

- [ ] **Step 1: Add backward-compatibility checks**

Assert old config Apply produces Backdash style `Style 1` and Super Jump defaults (`False`, `c`, `Left Dash`).

- [ ] **Step 2: Run all tests**

```bash
python _chk_xy.py
python _state_styles_test.py
python _macro_sequences_test.py
python _hotkeys_styles_test.py
python _hunt_wait.py
python _super_jump_test.py
python _overlay_test.py
python _apply_no_tabs.py
python _toggle_test.py
```

Expected: every script prints `SONUC: TUM KONTROLLER GECTI`.

- [ ] **Step 3: Verify app startup**

Run `python macro_gui.py` for 5 seconds; confirm the process stays alive and stderr is empty. Capture a screenshot to confirm the Super Jump tab is present.

- [ ] **Step 4: Verify existing configs**

Load `configs/123.json`, `configs/off.json`, `configs/sedz.json` through `AppState.from_dict`; confirm no exception and Backdash style is `Style 1`.

- [ ] **Step 5: Commit**

```bash
git add _apply_no_tabs.py
git commit -m "test: cover backdash style and super jump regressions"
```
