# Macro GUI Modül Refaktörü Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `macro_gui.py` içindeki tek dosyalık GUI/motor kodunu davranışı değiştirmeden `engine/`, `state.py`, `hotkeys.py`, `ui/` ve `main.py` modüllerine bölmek.

**Architecture:** Motor (`engine/`) UI'den bağımsız olur. `AppState` tek doğru durum kaynağıdır ve config'e `to_dict()/from_dict()` ile çevrilir. Sekmeler `build(page, state, ctx)` girişiyle yalnızca state'i okur/yazar; `state.subscribe/notify` ile Apply sonrası açık sekmeler yenilenir. `HotkeyManager` uygulama açılışında tüm tetikleyicileri ve capture mantığını kurar.

**Tech Stack:** Python 3.10+, flet 0.28, keyboard, ctypes (Windows).

**Spec:** Kullanıcı mesajındaki hedef yapı ve kurallar (2026-12-03 onaylı plan).

## Global Constraints

- Davranış birebir korunur: varsayılanlar, wait değerleri, görünüm, HUD, config formatı.
- Mevcut `configs/*.json` yeni yapıda yüklenebilir; eksik anahtarlar varsayılanla dolar.
- `engine/` hiçbir UI modülünü import etmez; dairesel import yok.
- Yeni bağımlılık yok; Python 3.10+ uyumlu.
- `macro_gui.py` orijinali `macro_gui_old.py` olarak yedeklenir, silinmez.
- Sessiz `except: pass` yerlerinde en az `print` log bırakılır.
- Lethal Dash Style 2'nin mevcut `wait5` yazıp `wait4` okuma davranışı dahil tüm mevcut davranış korunur.
- Sekmeler açılmasa da config Apply/Save eksiksiz çalışır; hotkey dinleyicileri açılışta aktiftir.

## Review Focus

- Kısmi/eski config: eksik `_wait_times` anahtarı KeyError üretmemeli, varsayılanla dolmalı.
- Sekmesi hiç açılmamış makro: Apply sonrası state güncellenmeli ve sonradan açılan sekme yeni değeri göstermeli.
- Hotkey capture sırasında sekme değişimi: capture sahibi olmayan sekmenin hotkey'i ezilmemeli.
- Auto-repeat: tuş basılı tutulurken makro ikinci kez tetiklenmemeli.
- Overlay `pos`: GUI `hud_state.json` yazarken overlay'in yazdığı konumu korumalı.

---

### Task 1: Yedek + motor modülleri

**Files:**
- Create: `macro_gui_old.py` (kopya), `engine/__init__.py`, `engine/input.py`, `engine/roblox.py`, `engine/macros.py`
- Test: `_chk_xy.py`

**Interfaces:**
- Produces: `engine.input` içinde `mouse_move`, `mouse_moveXY`, `mouse_move_abs`, `key_down`, `key_up`, `hold`, `press_key`, `release_all`, `mouse_down`, `mouse_up`, `click_mouse`, `sleep_ms`, `lock`, `_send`, `_xy_lock`, `user32`, flag sabitleri.
- Produces: `engine.roblox.is_roblox_active()`, `_foreground_process_name()`.
- Produces: `engine.macros.WAIT_TIMES`, `S1..S9`, `backdash1..4`, `backdash*styleoff`, `twistdashstyle1..3`, `lethaldashstyle1..3`, `BACKDASH_MACROS_ON/OFF`, `run_macro(fn)`, `roblox_sensitivity_calculator(sens)`.

- [ ] **Step 1:** Orijinali `macro_gui_old.py` olarak kopyala.
- [ ] **Step 2:** Motor kodunu yukarıdaki üç modüle taşı; davranış ve imzaları koru.
- [ ] **Step 3:** `_chk_xy.py`'yi `engine.input` üzerinde çalışacak şekilde uyarla.
- [ ] **Step 4:** `python _chk_xy.py` çalıştır; tüm kontroller geçmeli.

### Task 2: AppState + config + HUD köprüsü

**Files:**
- Create: `state.py`, `hud_bridge.py`
- Modify: `config_manager.py`

**Interfaces:**
- Produces: `AppState()`; `state.lethal`, `state.twist`, `state.backdash`, `state.overlay_enabled`, `state.overlay_locked`, `state.roblox_check`, `state.roblox_sensitivity`, `state.hud_pos`.
- Produces: `AppState.to_dict() -> dict`, `AppState.from_dict(cfg) -> None`, `AppState.subscribe(fn)`, `AppState.notify()`, `AppState.set_sensitivity(value)`.
- Produces: `hud_bridge.read_pos()`, `write_pos(pos)`, `write_state(state)`, `start_process()`, `stop_process()`, `refresh(state)`.
- Produces: `config_manager.sanitize_name(name)`, atomik `save_config`.

- [ ] **Step 1:** `state.py`'de varsayılanları ve `to_dict/from_dict` round-trip'ini yaz.
- [ ] **Step 2:** `config_manager.py`'ye temizleme + atomik yazma ekle.
- [ ] **Step 3:** `hud_bridge.py`'yi state ile çalışacak şekilde yaz.
- [ ] **Step 4:** Üç mevcut config'i `from_dict` ile yükle; round-trip değerlerini doğrula.

### Task 3: HotkeyManager

**Files:**
- Create: `hotkeys.py`

**Interfaces:**
- Consumes: `AppState`, `engine.macros`, `engine.roblox`.
- Produces: `HotkeyManager(state, refresh_hud=None)`; `start()`, `begin_capture(owner, on_done)`, `cancel_capture(owner=None)`, `handle_press(name)`, `handle_release(name)`.

- [ ] **Step 1:** Tek global `on_press/on_release` dinleyicisi ve auto-repeat koruması ekle.
- [ ] **Step 2:** Lethal/Twist/Backdash tetikleme ve wait aktarımını mevcut mantıkla taşı.
- [ ] **Step 3:** Capture (ESC iptal, modifier birleştirme) mantığını taşı.
- [ ] **Step 4:** Capture/auto-repeat davranışını test et.

### Task 4: UI teması + sekmeler

**Files:**
- Create: `ui/__init__.py`, `ui/theme.py`, `ui/tab_general.py`, `ui/tab_lethal.py`, `ui/tab_twist.py`, `ui/tab_backdash.py`, `ui/tab_config.py`

**Interfaces:**
- Produces: `ui.theme` renk sabitleri, `round_btn`, `hotkey_box`, `wait_time_control`, `preview_column`.
- Produces: her sekmede `build(page, state, ctx) -> ft.Control`.
- `ctx` alanları: `refresh_hud`, `apply_config(cfg)`, `gather_config()`, `begin_capture(owner, cb)`, `cancel_capture(owner)`, `safe_update(control)`.

- [ ] **Step 1:** `ui/theme.py` ortak widget'larını yaz.
- [ ] **Step 2:** General sekmesini state'e bağla.
- [ ] **Step 3:** Lethal ve Twist sekmelerini state'e bağla.
- [ ] **Step 4:** Backdash alt-sekmelerini state'e bağla.
- [ ] **Step 5:** Config sekmesini `state.to_dict()` / `ctx.apply_config` ile bağla.
- [ ] **Step 6:** FakePage ile sekme kurulumlarını doğrula.

### Task 5: main.py + launcher

**Files:**
- Create: `main.py`
- Modify: `macro_gui.py` (ince launcher)

**Interfaces:**
- Produces: `main(page)`; ayrıca test edilebilir `apply_config(state, cfg, refresh_hud=None)`.
- `main`, `AppState`, `HotkeyManager`, `hud_bridge`, sekme cache'i ve açılış animasyonunu kurar.

- [ ] **Step 1:** Pencere/sidebar/sekme geçişi ve açılış animasyonunu taşı.
- [ ] **Step 2:** State/hotkey/HUD bağlantısını kur; listener'ları hemen başlat.
- [ ] **Step 3:** `macro_gui.py`'yi `main.main` çağıran launcher yap.
- [ ] **Step 4:** FakePage smoke testi çalıştır.

### Task 6: Testlerin uyarlanması + yeni test

**Files:**
- Modify: `macro_test.py`, `_hunt_wait.py`, `_chk_xy.py`
- Create: `_apply_no_tabs.py`

- [ ] **Step 1:** `macro_test.py`'yi `engine.input`/`engine.macros` kullanacak şekilde sadeleştir.
- [ ] **Step 2:** `_hunt_wait.py`'yi yeni modüllere ve auto-repeat'e uyarla.
- [ ] **Step 3:** `_apply_no_tabs.py`: hiç sekme kurmadan `apply_config` çağır; state alanlarını config ile karşılaştır.
- [ ] **Step 4:** Tüm testleri çalıştır: `_chk_xy.py`, `_hunt_wait.py`, `_apply_no_tabs.py`, `python -c "import main"`.

### Task 7: Son doğrulama + taşıma özeti

- [ ] **Step 1:** Tüm testleri yeniden çalıştır.
- [ ] **Step 2:** `git status` ile beklenmeyen değişiklik olmadığını kontrol et.
- [ ] **Step 3:** Neyin nereye taşındığını kısa liste olarak kullanıcıya bildir.
