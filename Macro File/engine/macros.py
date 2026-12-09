"""Makro govdeleri, bekleme sureleri ve hassasiyet hesaplayicisi.

Bu modul GUI'ye bagimli DEGILDIR. Makrolar `engine.input` fonksiyonlarini
kullanir; testler bu isimleri modul uzerinden patch'leyebilir.
"""
import threading

from .input import (
    click_mouse,
    hold,
    key_down,
    key_up,
    mouse_down,
    mouse_move,
    mouse_moveXY,
    mouse_up,
    press_key,
    release_all,
    sleep_ms,
)

# ========================================================================
#  Sensitivity hesaplayicisinin urettigi degiskenler (baslangic: 0.0)
#  roblox_sensitivity_calculator() her sens yazisinda bunlari gunceller.
#  Makrolarda direkt kullan: mouse_move(int(S1)), sleep_ms(abs(T1)) vb.
# ========================================================================
S1 = S2 = S3 = S4 = S5 = S6 = S7 = S8 = S9 = S10 = 0.0


# GUI'den ayarlanabilir bekleme sureleri (milisaniye)
WAIT_TIMES = {
    "wait1": 110,  # q'ya bastiktan sonraki bekleme
    "wait2": 10,   # mouse fazlari arasindaki bekleme
    "wait3": 7,    # son mouse fazindan onceki bekleme
    "wait4" : 200,
    "wait5" : 200,
    "wait7" : 90,  # Twist Dash Style 2 - q'ya bastiktan sonraki bekleme
    "wait8" : 60,   # Twist Dash Style 2 - mouse fazlari arasindaki bekleme
    "wait9" : 68,    # Twist Dash Style 2 - son mouse fazindan onceki bekleme
    "wait10" : 120,
    "wait11" : 170,

    "wait12" : 10,
    "wait13" : 10,
    "wait14" : 10,
    "wait15" : 10,
    "wait16" : 10,
    "wait17" : 10,
    "wait18" : 10,
    "wait19" : 10,
    "wait20" : 10,
    "wait21" : 10,
    "wait22" : 10,
    "wait23" : 10,
    "wait24" : 10,
    "wait25" : 10,
    "wait26" : 10,
    "wait27" : 10,


    "wait28" : 1000,
    "wait29" : 1000,
    "wait30" : 50,
}


# ---- Backdash Cancel makrolari ----
# Auto Activate: On  -> backdash1..4
# Auto Activate: Off -> backdash1..4styleoff


def backdash1():
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait12"])
        press_key("1")
        sleep_ms(WAIT_TIMES["wait13"])
        press_key("q")


def backdash2():
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait14"])
        press_key("2")
        sleep_ms(WAIT_TIMES["wait15"])
        press_key("q")


def backdash3():
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait16"])
        press_key("3")
        sleep_ms(WAIT_TIMES["wait17"])
        press_key("q")


def backdash4():
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait18"])
        press_key("4")
        sleep_ms(WAIT_TIMES["wait19"])
        press_key("q")


def backdash1styleoff():
    press_key("1")
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait20"])
        click_mouse()
        sleep_ms(WAIT_TIMES["wait21"])
        press_key("q")
        press_key("1")


def backdash2styleoff():
    press_key("2")
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait22"])
        click_mouse()
        sleep_ms(WAIT_TIMES["wait23"])
        press_key("q")
        press_key("2")


def backdash3styleoff():
    press_key("3")
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait24"])
        click_mouse()
        sleep_ms(WAIT_TIMES["wait25"])
        press_key("q")
        press_key("3")


def backdash4styleoff():
    press_key("4")
    with hold("s"):
        sleep_ms(WAIT_TIMES["wait26"])
        click_mouse()
        sleep_ms(WAIT_TIMES["wait27"])
        press_key("q")
        press_key("4")


BACKDASH_MACROS_ON = {
    "Backdash + 1": backdash1,
    "Backdash + 2": backdash2,
    "Backdash + 3": backdash3,
    "Backdash + 4": backdash4,
}

BACKDASH_MACROS_OFF = {
    "Backdash + 1": backdash1styleoff,
    "Backdash + 2": backdash2styleoff,
    "Backdash + 3": backdash3styleoff,
    "Backdash + 4": backdash4styleoff,
}


# ---- Backdash Cancel: Low Ping makrolari ----
# Sabit zamanlama; GUI wait degerleri kullanilmaz.

def backdash1low():
    with hold("1"):
        pass
    with hold("s"):
        with hold("q"):
            pass


def backdash2low():
    with hold("2"):
        pass
    with hold("s"):
        with hold("q"):
            pass


def backdash3low():
    with hold("3"):
        pass
    with hold("s"):
        with hold("q"):
            pass


def backdash4low():
    with hold("4"):
        pass
    with hold("s"):
        with hold("q"):
            pass


def backdash1lowstyleoff():
    press_key("1")
    sleep_ms(15)
    with hold("mouse_left"):
        pass
    with hold("s"):
        with hold("q"):
            pass
    sleep_ms(15)
    press_key("1")


def backdash2lowstyleoff():
    press_key("2")
    sleep_ms(15)
    with hold("mouse_left"):
        pass
    with hold("s"):
        with hold("q"):
            pass
    sleep_ms(15)
    press_key("2")


def backdash3lowstyleoff():
    press_key("3")
    sleep_ms(15)
    with hold("mouse_left"):
        pass
    with hold("s"):
        with hold("q"):
            pass
    sleep_ms(15)
    press_key("3")


def backdash4lowstyleoff():
    press_key("4")
    sleep_ms(15)
    with hold("mouse_left"):
        pass
    with hold("s"):
        with hold("q"):
            pass
    sleep_ms(15)
    press_key("4")


BACKDASH_LOW_MACROS_ON = {
    "Backdash + 1": backdash1low,
    "Backdash + 2": backdash2low,
    "Backdash + 3": backdash3low,
    "Backdash + 4": backdash4low,
}

BACKDASH_LOW_MACROS_OFF = {
    "Backdash + 1": backdash1lowstyleoff,
    "Backdash + 2": backdash2lowstyleoff,
    "Backdash + 3": backdash3lowstyleoff,
    "Backdash + 4": backdash4lowstyleoff,
}


# ---- Super Jump ----

def superjumpleft():
    with hold("a"):
        sleep_ms(2)
        with hold("q", "space"):
            press_key("q")
            sleep_ms(10)


def superjumpright():
    with hold("d"):
        sleep_ms(2)
        with hold("q", "space"):
            press_key("q")
            sleep_ms(10)


def superjumplefttab():
    with hold("a"):
        sleep_ms(3)
        with hold("q", "space"):
            sleep_ms(30)
            mouse_moveXY(540, 10)
            sleep_ms(5)
            with hold("space", "mouse_left"):
                sleep_ms(WAIT_TIMES["wait28"])


def superjumprighttab():
    with hold("d"):
        sleep_ms(3)
        with hold("q", "space"):
            sleep_ms(30)
            mouse_moveXY(540, 10)
            sleep_ms(5)
            with hold("space", "mouse_left"):
                sleep_ms(WAIT_TIMES["wait29"])


SUPER_JUMP_STYLE1_MACROS = {
    "Left Dash": superjumpleft,
    "Right Dash": superjumpright,
}

SUPER_JUMP_TAB_MACROS = {
    "Left Dash": superjumplefttab,
    "Right Dash": superjumprighttab,
}


# ---- Side Front Dash ----

def sidefrontdashleft():
    press_key("q")
    with hold("a"):
        sleep_ms(5)
        press_key("q")


def sidefrontdashright():
    press_key("q")
    with hold("d"):
        sleep_ms(5)
        press_key("q")


SIDE_FRONT_DASH_MACROS = {
    "Left Dash": sidefrontdashleft,
    "Right Dash": sidefrontdashright,
}


# ---- Hit x Jump ----

def hitxjump():
    with hold("mouse_left"):
        sleep_ms(WAIT_TIMES["wait30"])
        with hold("space"):
            sleep_ms(10)


def twistdashstyle1():
    press_key("q")
    sleep_ms(WAIT_TIMES["wait1"])
    for _ in range(15):
        mouse_move(int(S1))
        sleep_ms(2)
    sleep_ms(WAIT_TIMES["wait2"])
    for _ in range(10):
        mouse_move(int(S2))
        sleep_ms(8)
    sleep_ms(WAIT_TIMES["wait3"])
    for _ in range(10):
        mouse_move(int(S3))
        sleep_ms(3)


def twistdashstyle2():
    press_key("q")
    sleep_ms(WAIT_TIMES["wait7"])
    mouse_move(int(S5))
    sleep_ms(WAIT_TIMES["wait8"])
    mouse_move(int(S6))
    sleep_ms(WAIT_TIMES["wait9"])
    mouse_move(int(S5))


def twistdashstyle3():
    press_key("q")
    mouse_move(int(S6))
    sleep_ms(WAIT_TIMES["wait10"])
    mouse_move(int(S7))


def lethaldashstyle1():
    press_key("q")
    with hold("space"):
        sleep_ms(WAIT_TIMES["wait4"])
        mouse_move(int(S4))


def lethaldashstyle2():
    press_key("q")
    with hold("space"):
        sleep_ms(WAIT_TIMES["wait5"])
        press_key("shift")


def lethaldashstyle3():
    press_key("q")
    with hold("space"):
        mouse_move(int(S8))
        sleep_ms(WAIT_TIMES["wait11"])
        mouse_move(int(S9))


# ---------------------------------------------------- Custom Macro adimlari

def _as_int(value, fallback=0):
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return fallback


def _custom_raw_delta(step):
    x = abs(_as_int(step.get("raw_x")))
    y = abs(_as_int(step.get("raw_y")))
    if step.get("x_dir") == "left":
        x = -x
    if step.get("y_dir") == "up":
        y = -y
    return x, y


def execute_custom_step(step):
    """Tek bir custom macro adimini calistirir."""
    if not isinstance(step, dict):
        return
    kind = step.get("type")
    if kind == "keyboard":
        key = str(step.get("key") or "q").lower()
        action = step.get("action") or "release"
        if action == "hold":
            key_down(key)
        elif action == "up":
            key_up(key)
        else:
            press_key(key)
        return
    if kind == "wait_time":
        wait = max(0, _as_int(step.get("wait_ms"), 500))
        if wait > 0:
            sleep_ms(wait)
        return
    if kind != "mouse":
        return
    kind = step.get("kind") or "coordinate"
    if kind == "coordinate":
        mouse_moveXY(_as_int(step.get("x")), _as_int(step.get("y")))
        return
    if kind == "raw":
        x, y = _custom_raw_delta(step)
        count = max(1, _as_int(step.get("step"), 1))
        wait = max(0, _as_int(step.get("step_wait"))) if count > 1 else 0
        dx = int(round(x / count))
        dy = int(round(y / count))
        for _ in range(count):
            mouse_move(dx, dy)
            if wait > 0:
                sleep_ms(wait)
        return
    if kind == "click":
        button = step.get("button")
        if button not in ("left", "right"):
            button = "left"
        action = step.get("click_mode") or "release"
        if action == "hold":
            if button == "left":
                mouse_down()
            else:
                mouse_down(button)
        elif action == "up":
            if button == "left":
                mouse_up()
            else:
                mouse_up(button)
        else:
            click_mouse(button=button)


def execute_custom_steps(steps, stop_event=None):
    for step in steps or []:
        if stop_event and stop_event.is_set():
            return
        execute_custom_step(step)


def run_custom_macro(macro):
    run_macro(lambda: execute_custom_steps(macro.get("steps")))


def execute_custom_hold(macro, stop_event):
    """Hold modu: tus birakilana kadar adimlari tekrar tekrar calistirir."""
    steps = macro.get("steps") or []
    while not stop_event.is_set():
        execute_custom_steps(steps, stop_event)
        if stop_event.wait(0.01):
            break


def run_custom_macro_hold(macro, stop_event):
    """Hold dongusunu arka planda baslatir; baslatildiysa True doner."""
    if not _macro_lock.acquire(blocking=False):
        return False

    def worker():
        try:
            execute_custom_hold(macro, stop_event)
        except Exception as exc:
            print(f"Makro hatasi: {exc}")
        finally:
            try:
                release_all()
            except Exception as exc:
                print(f"Makro temizlik hatasi: {exc}")
            finally:
                _macro_lock.release()

    threading.Thread(target=worker, daemon=True).start()
    return True


# ---------------------------------------------------------------- runner

_macro_lock = threading.Lock()


def run_macro(fn):
    """Makroyu ayri thread'de, ust uste binmeden ve guvenli sekilde calistirir."""
    if not _macro_lock.acquire(blocking=False):
        return

    def worker():
        try:
            fn()
        except Exception as exc:
            print(f"Makro hatasi: {exc}")
        finally:
            try:
                release_all()      # hata olsa bile tus basili kalmasin
            except Exception as exc:
                print(f"Makro temizlik hatasi: {exc}")
            finally:
                _macro_lock.release()

    threading.Thread(target=worker, daemon=True).start()


# -------------------------------------------------- Roblox Sensitivity hesaplayici

# (L1..L4, T1..T3, S1..S6 tanimlari dosyanin basindadir; her sens yazisinda
#  roblox_sensitivity_calculator() tarafindan guncellenir.)

def roblox_sensitivity_calculator(sens_value):
    try:
        sens = float(sens_value)
    except (TypeError, ValueError):
        sens = 0.4
    if sens <= 0:
        sens = 0.4  # gecersiz / negatif degerde AHK'deki gibi default

    # Referans degerler (burayi elle duzenle)
    r1 = -12
    r2 = 36
    r3 = -18
    r4 = 360
    r5 = -100
    r6 = 200
    r7 = -244.4
    r8 = 360
    r9 = 350

    # Hesaplamalar -> modul genelinde makrolar icin kullanilabilir degiskenler
    g = globals()
    g["S1"] = r1 / sens
    g["S2"] = r2 / sens
    g["S3"] = r3 / sens
    g["S4"] = r4 / sens
    g["S5"] = r5 / sens
    g["S6"] = r6 / sens
    g["S7"] = r7 / sens
    g["S8"] = r8 / sens
    g["S9"] = r9 / sens
