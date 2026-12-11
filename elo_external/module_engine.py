import ctypes
import random
import time
from typing import Any, Dict, Tuple

user32 = ctypes.windll.user32

INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010

VK_LBUTTON = 0x01
VK_RBUTTON = 0x02

SPI_GETMOUSESPEED = 0x0070
SPI_SETMOUSESPEED = 0x0071


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("mi", MOUSEINPUT)]


def is_roblox_foreground() -> bool:
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return False
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, buf, 256)
    return "roblox" in (buf.value or "").lower()


def _is_key_down(vk_code: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk_code) & 0x8000)


def _send_mouse_button(down_flag: int, up_flag: int) -> None:
    extra = ctypes.c_ulong(0)
    down_ev = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(0, 0, 0, down_flag, 0, ctypes.pointer(extra)))
    up_ev = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(0, 0, 0, up_flag, 0, ctypes.pointer(extra)))
    user32.SendInput(1, ctypes.byref(down_ev), ctypes.sizeof(INPUT))
    user32.SendInput(1, ctypes.byref(up_ev), ctypes.sizeof(INPUT))


def _get_mouse_speed() -> int:
    speed = ctypes.c_int(10)
    user32.SystemParametersInfoW(SPI_GETMOUSESPEED, 0, ctypes.byref(speed), 0)
    return speed.value


def _set_mouse_speed(speed: int) -> None:
    clamped = max(1, min(20, int(speed)))
    user32.SystemParametersInfoW(SPI_SETMOUSESPEED, 0, clamped, 0)


class ModuleEngine:
    """Executes gated, humanized OS-level Combat and Utility helpers when Roblox is focused."""

    def __init__(self) -> None:
        self._next_click_ts: float = 0.0
        self._next_place_ts: float = 0.0
        self._base_mouse_speed: int = _get_mouse_speed()
        self._dampened: bool = False
        self.last_status: str = "IDLE"

    def _restore_mouse_speed(self) -> None:
        if self._dampened:
            _set_mouse_speed(self._base_mouse_speed)
            self._dampened = False

    def tick(self, modules: Dict[str, Dict[str, Any]]) -> Tuple[int, str]:
        active_count = sum(1 for cfg in modules.values() if isinstance(cfg, dict) and cfg.get("enabled"))
        if not is_roblox_foreground():
            self._restore_mouse_speed()
            self.last_status = f"STANDBY ({active_count} ON)"
            return active_count, self.last_status

        now = time.monotonic()
        actions_run = []
        lmb_held = _is_key_down(VK_LBUTTON)
        rmb_held = _is_key_down(VK_RBUTTON)

        # AIM ASSIST: Smooths/dampens mouse sensitivity while engaging in combat
        aim_cfg = modules.get("aim_assist", {})
        if aim_cfg.get("enabled") and (lmb_held or rmb_held):
            strength = max(0, min(100, int(aim_cfg.get("strength", 35))))
            reduction = int((strength / 100.0) * (self._base_mouse_speed * 0.6))
            target_speed = max(1, self._base_mouse_speed - reduction)
            if not self._dampened:
                self._base_mouse_speed = _get_mouse_speed()
                _set_mouse_speed(target_speed)
                self._dampened = True
            actions_run.append(f"AimSmooth({strength}%)")
        else:
            self._restore_mouse_speed()

        # KILLAURA: Hold-LMB gated, humanized CPS jitter
        killaura_cfg = modules.get("killaura", {})
        if killaura_cfg.get("enabled") and lmb_held:
            cps = max(4, min(16, int(killaura_cfg.get("cps_cap", 12))))
            if now >= self._next_click_ts:
                _send_mouse_button(MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP)
                jitter = random.uniform(0.82, 1.18)
                self._next_click_ts = now + (1.0 / float(cps)) * jitter
            actions_run.append(f"Aura@{cps}CPS")

        # FAST PLACE: Hold-RMB gated block placement cadence
        fast_place_cfg = modules.get("fast_place", {})
        if fast_place_cfg.get("enabled") and rmb_held:
            delay_ms = max(25, int(fast_place_cfg.get("interval_ms", 25)))
            if now >= self._next_place_ts:
                _send_mouse_button(MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP)
                self._next_place_ts = now + (delay_ms / 1000.0) * random.uniform(0.9, 1.1)
            actions_run.append(f"Place@{delay_ms}ms")

        if actions_run:
            self.last_status = "RUN: " + ", ".join(actions_run)
        else:
            self.last_status = f"READY ({active_count} ON)"
        return active_count, self.last_status
