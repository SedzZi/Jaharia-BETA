# Overlay Row Padding, Preview Alignment, Exit Button

**Goal:** Restore per-row overlay boxes with symmetric padding, put every tab's preview at the same x as the Backdash preview (under the Backdash style selector), and add a bottom-left Exit button.

**Architecture:** Keep the existing tab structure. Introduce one shared preview offset constant and a helper that lays settings and preview side by side, so all tabs align identically. Restore per-row boxes in `macro_hud.redraw` while reserving symmetric inner padding so boxes never clip at the window edge.

**Tech Stack:** Python 3.12, Flet 0.28, Tkinter overlay.

## Constraints

- Do not change existing macro behavior, hotkeys, config, or toggle logic.
- Overlay must keep right-edge anchoring and gray-out behavior.
- Backdash preview must stay inside the 900x600 window.
- Exit must terminate the GUI and the overlay child process.

## Task 1: Overlay per-row boxes with symmetric padding

- Modify `macro_hud.py`.
- Test `_overlay_test.py`: expect one box per row, every box inside `0..width`, and equal left/right content padding.

## Task 2: Shared preview alignment

- Modify `ui/theme.py` (constant + layout helper), `ui/tab_backdash.py`, `ui/tab_lethal.py`, `ui/tab_twist.py`, `ui/tab_super_jump.py`.
- Test `_hunt_wait.py` + `_super_jump_test.py`: every preview row uses offset 390 and the preview sits at that x.

## Task 3: Bottom-left Exit button

- Modify `main.py`: sidebar bottom button calls `release_all`, `hud_bridge.stop_process`, `page.window.destroy`.
- Test `_super_jump_test.py`: Exit button exists and destroys the window.

## Task 4: Full regression and visual check

- Run all 9 tests plus `_overlay_test.py`.
- Launch the app, screenshot, verify preview placement, uniform row boxes, and Exit position.
