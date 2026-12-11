import sys
import os
import json
import time
import math
import random
import ctypes
import socket
import threading
import subprocess
from ctypes import wintypes
from collections import deque
from pathlib import Path

import psutil
from pynput import keyboard

from PySide6.QtCore import Qt, QObject, QEvent, QTimer, QThread, Signal, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QColor, QLinearGradient, QRadialGradient, QConicalGradient,
    QPen, QFont, QPainterPath, QPixmap, QIcon
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QSlider, QCheckBox, QComboBox, QLineEdit, QSpinBox,
    QStackedWidget, QFrame, QScrollArea
)

IS_WINDOWS = sys.platform == "win32"

if IS_WINDOWS:
    import winreg
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    winmm = ctypes.WinDLL("winmm", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    try:
        ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
    except Exception:
        ntdll = None

    INPUT_MOUSE = 0
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004
    ULONG_PTR = ctypes.POINTER(ctypes.c_ulong)
    HIGH_PRIORITY_CLASS = 0x00000080
    ABOVE_NORMAL_PRIORITY_CLASS = 0x00008000
    NORMAL_PRIORITY_CLASS = 0x00000020
    PROCESS_SET_INFORMATION = 0x0200
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [
            ("mi", MOUSEINPUT),
            ("ki", KEYBDINPUT),
            ("hi", HARDWAREINPUT),
        ]

    class INPUT(ctypes.Structure):
        _anonymous_ = ("_input",)
        _fields_ = [
            ("type", wintypes.DWORD),
            ("_input", _INPUT_UNION),
        ]

    def send_mouse_event(flags: int, dx: int = 0, dy: int = 0) -> bool:
        inp = INPUT(type=INPUT_MOUSE)
        inp.mi = MOUSEINPUT(dx=dx, dy=dy, mouseData=0, dwFlags=flags, time=0, dwExtraInfo=None)
        ctypes.set_last_error(0)
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        return sent == 1

    def set_timer_resolution(enable: bool):
        if enable:
            winmm.timeBeginPeriod(1)
            if ntdll:
                cur = wintypes.ULONG()
                ntdll.NtSetTimerResolution(5000, True, ctypes.byref(cur))
        else:
            winmm.timeEndPeriod(1)
            if ntdll:
                cur = wintypes.ULONG()
                ntdll.NtSetTimerResolution(156250, False, ctypes.byref(cur))

    def set_high_perf_power_plan(enable: bool) -> bool:
        try:
            guid = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c" if enable else "381b4222-f694-41f0-9685-ff5bb260df2e"
            subprocess.run(["powercfg", "/setactive", guid], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            return False

    def set_roblox_fso_flag(enable: bool) -> bool:
        try:
            key_path = r"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers"
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS) as k:
                for proc in psutil.process_iter(["exe", "name"]):
                    try:
                        if proc.info["name"] and "RobloxPlayerBeta" in proc.info["name"] and proc.info["exe"]:
                            exe = proc.info["exe"]
                            if enable:
                                winreg.SetValueEx(k, exe, 0, winreg.REG_SZ, "~ DISABLEDXMAXIMIZEDWINDOWEDMODE")
                            else:
                                try:
                                    winreg.DeleteValue(k, exe)
                                except FileNotFoundError:
                                    pass
                    except Exception:
                        continue
            return True
        except Exception:
            return False

    def boost_roblox_priority(level_name: str, enable: bool, all_cores: bool = True) -> int:
        if not enable:
            return 0
        cls_map = {
            "Normal": NORMAL_PRIORITY_CLASS,
            "Above Normal": ABOVE_NORMAL_PRIORITY_CLASS,
            "High": HIGH_PRIORITY_CLASS,
        }
        prio = cls_map.get(level_name, HIGH_PRIORITY_CLASS)
        boosted = 0
        cpu_count = os.cpu_count() or 1
        mask = (1 << cpu_count) - 1
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                if proc.info["name"] and "RobloxPlayerBeta" in proc.info["name"]:
                    h = kernel32.OpenProcess(PROCESS_SET_INFORMATION | PROCESS_QUERY_LIMITED_INFORMATION, False, proc.info["pid"])
                    if h:
                        if kernel32.SetPriorityClass(h, prio):
                            boosted += 1
                        if all_cores and mask > 0:
                            kernel32.SetProcessAffinityMask(h, mask)
                        kernel32.CloseHandle(h)
            except Exception:
                continue
        return boosted

    def flush_standby_memory() -> int:
        cleaned = 0
        for proc in psutil.process_iter(["pid"]):
            try:
                h = kernel32.OpenProcess(0x001F0FFF, False, proc.info["pid"])
                if h:
                    psapi.EmptyWorkingSet(h)
                    kernel32.CloseHandle(h)
                    cleaned += 1
            except Exception:
                continue
        return cleaned

    def set_start_with_windows(enable: bool, script_path: str) -> bool:
        try:
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS) as k:
                if enable:
                    cmd = f'"{sys.executable}" "{script_path}"'
                    winreg.SetValueEx(k, "SolitudeUtility", 0, winreg.REG_SZ, cmd)
                else:
                    try:
                        winreg.DeleteValue(k, "SolitudeUtility")
                    except FileNotFoundError:
                        pass
            return True
        except Exception:
            return False
else:
    def send_mouse_event(flags: int, dx: int = 0, dy: int = 0) -> bool:
        return True

    def set_timer_resolution(enable: bool):
        pass

    def set_high_perf_power_plan(enable: bool) -> bool:
        return False

    def set_roblox_fso_flag(enable: bool) -> bool:
        return False

    def boost_roblox_priority(level_name: str, enable: bool, all_cores: bool = True) -> int:
        return 0

    def flush_standby_memory() -> int:
        return 0

    def set_start_with_windows(enable: bool, script_path: str) -> bool:
        return False


class NoWheelFilter(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Wheel and isinstance(obj, (QSlider, QSpinBox)):
            return True
        return super().eventFilter(obj, event)


BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
PRESETS_FILE = BASE_DIR / "presets.json"
STATE_FILE = BASE_DIR / "show_hide_state.json"
GUARD_SCRIPT = BASE_DIR / "sol_hotkey_guard.py"
LOGO_FILE = BASE_DIR / "sol_logo.png"

SKYBOXES = ["Default", "Galaxy", "Sunset", "Minimal Dark", "Anime Sky", "Midnight Rain"]
CROSSHAIRS = ["None", "Dot", "Small Cross", "Circle", "T-Shape", "Diamond"]
FPS_PRESETS = ["Uncapped", "144 FPS", "240 FPS", "360 FPS", "480 FPS", "999 FPS"]

DEFAULT_PRESETS = {
    "Default": {
        "cps": 34,
        "cdc": 50,
        "ping_comp": 45,
        "smoothness": 20,
        "anti_ghost": True,
        "hit_fix": True,
        "random_variance": 5,
        "mode": "Toggle",
        "hotkey": "r",
    },
    "Bedwars / Jitter": {
        "cps": 34,
        "cdc": 45,
        "ping_comp": 60,
        "smoothness": 35,
        "anti_ghost": True,
        "hit_fix": True,
        "random_variance": 2,
        "mode": "Hold",
        "hotkey": "v",
    },
    "Burst": {
        "cps": 120,
        "cdc": 50,
        "ping_comp": 30,
        "smoothness": 10,
        "anti_ghost": True,
        "hit_fix": True,
        "random_variance": 2,
        "mode": "Hold",
        "hotkey": "x",
    },
}

DEFAULT_CONFIG = {
    "active_preset": "Default",
    "theme": "Smoke",
    "font_size": 13,
    "auto_save": True,
    "settings": {
        "only_in_roblox": False,
        "start_with_windows": False,
        "show_hide_key": "f8",
    },
    "tweaks": {
        "high_priority": False,
        "timer_res": False,
        "nagle_disabled": False,
        "high_perf_plan": False,
        "roblox_boost": False,
        "bg_trim": False,
        "disable_fso": False,
        "all_cores": True,
        "low_latency_gpu": False,
        "fps_uncap_enabled": True,
        "fps_mode": "Uncapped",
        "fps_cap_val": 360,
        "priority_level": "High",
    },
    "macros": {
        "quick_switch": False,
        "sword_slot": "1",
        "item_slot": "2",
        "quick_hotkey": "q",
        "quick_delay": 25,
        "crossbow": False,
        "crossbow_slot": "3",
        "followup_slot": "1",
        "cb_hotkey": "z",
        "cb_delay": 35,
    },
    "hud": {
        "show_cps": False,
        "show_ping": False,
        "show_keys": False,
        "show_fps": False,
        "show_profile": False,
        "show_roblox": False,
        "fps_warn": 60,
        "fps_crit": 30,
        "ping_warn": 100,
        "ping_crit": 200,
        "scale": 100,
        "opacity": 88,
        "pos_x": 40,
        "pos_y": 40,
    },
    "mods": {
        "custom_skybox": False,
        "skybox_name": "Default",
        "custom_crosshair": False,
        "crosshair_name": "None",
        "fps_unlock": False,
        "fps_cap": 240,
    },
}

THEMES = {
    "Smoke": {"bg1": "#111216", "bg2": "#191b21", "accent": "#94a3b8", "glow": "#64748b", "effect": "mist"},
    "Aurora": {"bg1": "#071315", "bg2": "#0c2223", "accent": "#2dd4bf", "glow": "#14b8a6", "effect": "waves"},
    "Blueprint": {"bg1": "#081120", "bg2": "#0e1d34", "accent": "#60a5fa", "glow": "#3b82f6", "effect": "grid_pulse"},
    "Nebula": {"bg1": "#0f081a", "bg2": "#190d2d", "accent": "#c084fc", "glow": "#9333ea", "effect": "vortex"},
    "Wildfire": {"bg1": "#160b07", "bg2": "#221009", "accent": "#fb923c", "glow": "#ea580c", "effect": "embers"},
    "Obsidian": {"bg1": "#090a0d", "bg2": "#111318", "accent": "#cbd5e1", "glow": "#475569", "effect": "sheen"},
}


class StorageManager:
    def __init__(self):
        self._lock = threading.Lock()
        self.config = self.load_json(CONFIG_FILE, DEFAULT_CONFIG)
        self.config["auto_save"] = True
        self.config.get("macros", {}).pop("auto_kit", None)
        self.config.get("macros", {}).pop("kit_slot", None)
        self.config.get("hud", {}).pop("show_graph", None)
        self.presets = self.load_json(PRESETS_FILE, DEFAULT_PRESETS)
        for p in self.presets.values():
            p.pop("hitreg_34_pace", None)
            p.pop("cb_40_41_pace", None)
            p.pop("random_ms", None)
        self.save_all()

    def load_json(self, path: Path, fallback: dict) -> dict:
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                merged = json.loads(json.dumps(fallback))
                self._deep_update(merged, data)
                return merged
            except Exception:
                pass
        self.save_json(path, fallback)
        return json.loads(json.dumps(fallback))

    def _deep_update(self, base: dict, upd: dict):
        for k, v in upd.items():
            if isinstance(v, dict) and isinstance(base.get(k), dict):
                self._deep_update(base[k], v)
            else:
                base[k] = v

    def save_json(self, path: Path, data: dict):
        with self._lock:
            try:
                tmp = path.with_suffix(path.suffix + ".tmp")
                tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
                os.replace(tmp, path)
            except Exception as e:
                print(f"Save error {path}: {e}")

    def save_all(self):
        self.save_json(CONFIG_FILE, self.config)
        self.save_json(PRESETS_FILE, self.presets)


def load_logo_pixmap(size: int = 32) -> QPixmap:
    if LOGO_FILE.exists():
        pm = QPixmap(str(LOGO_FILE))
        if not pm.isNull():
            return pm.scaled(size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    pm = QPixmap(size, size)
    pm.fill(QColor("#111318"))
    return pm


def ensure_guard_running():
    try:
        for proc in psutil.process_iter(["cmdline"]):
            cmd = proc.info.get("cmdline") or []
            if any("sol_hotkey_guard.py" in str(arg) for arg in cmd):
                return
        if GUARD_SCRIPT.exists():
            subprocess.Popen(
                [sys.executable, "-u", str(GUARD_SCRIPT)],
                cwd=str(BASE_DIR),
                creationflags=subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0,
            )
    except Exception:
        pass


def mark_closed_state(closed: bool):
    try:
        STATE_FILE.write_text(json.dumps({"closed": bool(closed)}, indent=2), encoding="utf-8")
    except Exception:
        pass


def is_roblox_running() -> bool:
    for proc in psutil.process_iter(["name"]):
        try:
            if proc.info["name"] and "RobloxPlayerBeta" in proc.info["name"]:
                return True
        except Exception:
            continue
    return False


def measure_ping() -> int:
    try:
        t0 = time.perf_counter()
        s = socket.create_connection(("1.1.1.1", 443), timeout=0.35)
        s.close()
        return max(10, min(299, int((time.perf_counter() - t0) * 1000)))
    except Exception:
        return 42


def draw_icon(p: QPainter, kind: str, cx: float, cy: float, color: QColor, size: float = 12.0):
    p.save()
    p.setPen(QPen(color, 1.6))
    p.setBrush(Qt.NoBrush)
    h = size * 0.5
    if kind == "home":
        p.drawLine(QPointF(cx - h, cy), QPointF(cx, cy - h))
        p.drawLine(QPointF(cx, cy - h), QPointF(cx + h, cy))
        p.drawRect(QRectF(cx - h * 0.65, cy, h * 1.3, h * 0.9))
    elif kind == "clicker" or kind == "power":
        p.drawEllipse(QPointF(cx, cy), h * 0.85, h * 0.85)
        p.drawLine(QPointF(cx, cy - h * 0.45), QPointF(cx, cy + h * 0.45))
        p.drawLine(QPointF(cx - h * 0.45, cy), QPointF(cx + h * 0.45, cy))
    elif kind == "macros" or kind == "bolt":
        path = QPainterPath()
        path.moveTo(cx + h * 0.2, cy - h)
        path.lineTo(cx - h * 0.6, cy + h * 0.05)
        path.lineTo(cx, cy + h * 0.05)
        path.lineTo(cx - h * 0.2, cy + h)
        path.lineTo(cx + h * 0.6, cy - h * 0.05)
        path.lineTo(cx, cy - h * 0.05)
        path.closeSubpath()
        p.drawPath(path)
    elif kind == "tweaks" or kind == "gauge":
        p.drawArc(QRectF(cx - h, cy - h * 0.6, h * 2, h * 1.6), 0, 180 * 16)
        p.drawLine(QPointF(cx, cy + h * 0.2), QPointF(cx + h * 0.55, cy - h * 0.35))
    elif kind == "hud" or kind == "display":
        p.drawRect(QRectF(cx - h, cy - h * 0.7, h * 2, h * 1.4))
        p.drawLine(QPointF(cx - h * 0.4, cy + h * 0.95), QPointF(cx + h * 0.4, cy + h * 0.95))
    elif kind == "mods" or kind == "cube":
        p.drawRect(QRectF(cx - h * 0.7, cy - h * 0.4, h * 1.1, h * 1.1))
        p.drawLine(QPointF(cx - h * 0.7, cy - h * 0.4), QPointF(cx - h * 0.2, cy - h * 0.9))
        p.drawLine(QPointF(cx + h * 0.4, cy - h * 0.4), QPointF(cx + h * 0.9, cy - h * 0.9))
        p.drawLine(QPointF(cx - h * 0.2, cy - h * 0.9), QPointF(cx + h * 0.9, cy - h * 0.9))
    elif kind == "themes" or kind == "palette":
        p.drawEllipse(QPointF(cx, cy), h * 0.9, h * 0.9)
        p.drawEllipse(QPointF(cx - h * 0.3, cy - h * 0.2), 1.6, 1.6)
        p.drawEllipse(QPointF(cx + h * 0.25, cy - h * 0.15), 1.6, 1.6)
    elif kind == "settings" or kind == "gear":
        p.drawEllipse(QPointF(cx, cy), h * 0.75, h * 0.75)
        p.drawEllipse(QPointF(cx, cy), h * 0.28, h * 0.28)
        for ang in range(0, 360, 60):
            rad = math.radians(ang)
            p.drawLine(
                QPointF(cx + math.cos(rad) * h * 0.75, cy + math.sin(rad) * h * 0.75),
                QPointF(cx + math.cos(rad) * h, cy + math.sin(rad) * h),
            )
    elif kind == "shield":
        path = QPainterPath()
        path.moveTo(cx, cy - h)
        path.lineTo(cx + h * 0.8, cy - h * 0.5)
        path.lineTo(cx + h * 0.65, cy + h * 0.45)
        path.lineTo(cx, cy + h)
        path.lineTo(cx - h * 0.65, cy + h * 0.45)
        path.lineTo(cx - h * 0.8, cy - h * 0.5)
        path.closeSubpath()
        p.drawPath(path)
    elif kind == "target":
        p.drawEllipse(QPointF(cx, cy), h * 0.85, h * 0.85)
        p.drawLine(QPointF(cx - h, cy), QPointF(cx + h, cy))
        p.drawLine(QPointF(cx, cy - h), QPointF(cx, cy + h))
    elif kind == "folder":
        p.drawRoundedRect(QRectF(cx - h, cy - h * 0.65, h * 2, h * 1.4), 2, 2)
        p.drawLine(QPointF(cx - h, cy - h * 0.65), QPointF(cx - h * 0.2, cy - h * 0.9))
    elif kind == "reset":
        p.drawArc(QRectF(cx - h * 0.8, cy - h * 0.8, h * 1.6, h * 1.6), 30 * 16, 290 * 16)
    else:
        p.drawEllipse(QPointF(cx, cy), h * 0.6, h * 0.6)
    p.restore()


def paint_keystrokes_cluster(p: QPainter, cx: float, cy: float, active_key: str, cps_val: int, scale: float = 1.0):
    k_act = (active_key or "").upper()
    kw = 30 * scale
    kh = 24 * scale
    gap = 4 * scale
    w_rect = QRectF(cx - kw * 0.5, cy - kh * 1.85, kw, kh)
    a_rect = QRectF(cx - kw * 1.5 - gap, cy - kh * 0.7, kw, kh)
    s_rect = QRectF(cx - kw * 0.5, cy - kh * 0.7, kw, kh)
    d_rect = QRectF(cx + kw * 0.5 + gap, cy - kh * 0.7, kw, kh)

    for label, rect in [("W", w_rect), ("A", a_rect), ("S", s_rect), ("D", d_rect)]:
        pressed = (k_act == label)
        path = QPainterPath()
        path.addRoundedRect(rect, 5 * scale, 5 * scale)
        p.fillPath(path, QColor("#f8fafc") if pressed else QColor(24, 27, 34))
        p.setPen(QPen(QColor("#ffffff") if pressed else QColor(255, 255, 255, 28), 1.0))
        p.drawPath(path)
        p.setPen(QColor("#090a0d") if pressed else QColor("#e2e8f0"))
        p.setFont(QFont("Segoe UI", max(7, int(8 * scale)), QFont.Bold))
        p.drawText(rect, Qt.AlignCenter, label)

    mw = 46 * scale
    mh = 26 * scale
    lmb_rect = QRectF(cx - mw - gap * 0.5, cy + kh * 0.45, mw, mh)
    rmb_rect = QRectF(cx + gap * 0.5, cy + kh * 0.45, mw, mh)
    for label, sub, mrect, lit in [
        ("LMB", f"{cps_val} CPS", lmb_rect, cps_val > 0),
        ("RMB", "0 CPS", rmb_rect, False),
    ]:
        mpath = QPainterPath()
        mpath.addRoundedRect(mrect, 5 * scale, 5 * scale)
        p.fillPath(mpath, QColor(34, 42, 56) if lit else QColor(24, 27, 34))
        p.setPen(QPen(QColor(255, 255, 255, 28), 1.0))
        p.drawPath(mpath)
        p.setPen(QColor("#f8fafc"))
        p.setFont(QFont("Segoe UI", max(7, int(7.5 * scale)), QFont.Bold))
        p.drawText(QRectF(mrect.left(), mrect.top() + 2 * scale, mrect.width(), mrect.height() * 0.5), Qt.AlignCenter, label)
        p.setPen(QColor("#94a3b8"))
        p.setFont(QFont("Segoe UI", max(6, int(6.5 * scale)), QFont.Bold))
        p.drawText(QRectF(mrect.left(), mrect.top() + mrect.height() * 0.46, mrect.width(), mrect.height() * 0.48), Qt.AlignCenter, sub)


class HudOverlayWindow(QWidget):
    def __init__(self, storage: StorageManager):
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.storage = storage
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.items = []
        self.show_keys_cluster = False
        self.active_key = "W"
        self.cps_val = 0
        self.accent_hex = "#94a3b8"
        self.resize(260, 160)

    def update_data(self, items: list[tuple[str, str]], show_keys_cluster: bool, active_key: str, cps_val: int, accent_hex: str):
        self.items = items
        self.show_keys_cluster = show_keys_cluster
        self.active_key = active_key
        self.cps_val = cps_val
        self.accent_hex = accent_hex
        h_cfg = self.storage.config.get("hud", {})
        px = int(h_cfg.get("pos_x", 40))
        py = int(h_cfg.get("pos_y", 40))
        op = max(0.2, min(1.0, int(h_cfg.get("opacity", 88)) / 100.0))
        scale = max(0.75, min(1.5, int(h_cfg.get("scale", 100)) / 100.0))
        self.setWindowOpacity(op)
        self.move(px, py)
        if items or show_keys_cluster:
            row_h = int(22 * scale)
            keys_h = int(84 * scale) if show_keys_cluster else 0
            w_box = int((260 if not show_keys_cluster else 160) * scale)
            h_box = max(40, int(14 * scale) + len(items) * row_h + keys_h)
            self.resize(w_box, h_box)
            if not self.isVisible():
                self.show()
            self.update()
        else:
            if self.isVisible():
                self.hide()

    def paintEvent(self, event):
        if not self.items and not self.show_keys_cluster:
            return
        h_cfg = self.storage.config.get("hud", {})
        scale = max(0.75, min(1.5, int(h_cfg.get("scale", 100)) / 100.0))
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 9, 9)
        p.fillPath(path, QColor(11, 14, 21, 222))
        acc = QColor(self.accent_hex)
        acc.setAlpha(150)
        p.setPen(QPen(acc, 1.2))
        p.drawPath(path)

        f = QFont("Segoe UI", max(8, int(9 * scale)), QFont.Bold)
        p.setFont(f)
        row_h = 22 * scale
        y = r.top() + 18 * scale
        for idx, (text, col_hex) in enumerate(self.items):
            p.setPen(QColor(col_hex if col_hex else (self.accent_hex if idx == 0 else "#f8fafc")))
            p.drawText(QRectF(r.left() + 12 * scale, y - 11 * scale, r.width() - 24 * scale, 18 * scale), Qt.AlignLeft | Qt.AlignVCenter, text)
            y += row_h

        if self.show_keys_cluster:
            k_center_y = y + 32 * scale if self.items else r.center().y() + 14 * scale
            paint_keystrokes_cluster(p, r.center().x(), k_center_y, self.active_key, self.cps_val, scale)


class HudPreviewCard(QFrame):
    def __init__(self):
        super().__init__()
        self.mode = "FPS"
        self.accent_hex = "#94a3b8"
        self.fps_val = 144
        self.ping_val = 38
        self.cps_val = 18
        self.key_val = "W"
        self.fps_warn = 60
        self.fps_crit = 30
        self.ping_warn = 100
        self.ping_crit = 200
        self.setMinimumHeight(136)
        self.setStyleSheet("background:#07080a;border:1px solid rgba(255,255,255,24);border-radius:10px;")

    def configure_preview(self, mode: str, accent_hex: str, fps_val: int, ping_val: int, cps_val: int, key_val: str, fps_warn: int, fps_crit: int, ping_warn: int, ping_crit: int):
        self.mode = mode
        self.accent_hex = accent_hex
        self.fps_val = fps_val
        self.ping_val = ping_val
        self.cps_val = cps_val
        self.key_val = key_val
        self.fps_warn = fps_warn
        self.fps_crit = fps_crit
        self.ping_warn = ping_warn
        self.ping_crit = ping_crit
        self.update()

    def _draw_pill(self, p: QPainter, rect: QRectF, text: str, border_col: QColor, text_col: QColor):
        path = QPainterPath()
        path.addRoundedRect(rect, 11, 11)
        p.fillPath(path, QColor(18, 20, 26, 235))
        p.setPen(QPen(border_col, 1.3))
        p.drawPath(path)
        p.setPen(text_col)
        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.drawText(rect, Qt.AlignCenter, text)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        cx = r.center().x()
        cy = r.center().y()

        if self.mode == "FPS":
            col = QColor("#ef4444") if self.fps_val < self.fps_crit else (QColor("#f59e0b") if self.fps_val < self.fps_warn else QColor("#f8fafc"))
            self._draw_pill(p, QRectF(cx - 56, cy - 16, 112, 32), f"⚡ {self.fps_val} FPS", QColor(self.accent_hex), col)
        elif self.mode == "Ping":
            col = QColor("#ef4444") if self.ping_val > self.ping_crit else (QColor("#f59e0b") if self.ping_val > self.ping_warn else QColor("#f8fafc"))
            self._draw_pill(p, QRectF(cx - 52, cy - 16, 104, 32), f"📶 {self.ping_val} MS", QColor(self.accent_hex), col)
        elif self.mode == "Keystrokes":
            paint_keystrokes_cluster(p, cx, cy + 16, self.key_val, self.cps_val, 1.0)
        elif self.mode == "CPS":
            self._draw_pill(p, QRectF(cx - 54, cy - 16, 108, 32), f"🖱 {self.cps_val} CPS", QColor(self.accent_hex), QColor("#f8fafc"))
        else:
            self._draw_pill(p, QRectF(cx - 86, cy - 16, 172, 32), f"{self.mode.upper()}  •  LIVE", QColor(self.accent_hex), QColor("#f8fafc"))


class SkyboxPreviewBox(QFrame):
    def __init__(self):
        super().__init__()
        self.sky_name = "Default"
        self.enabled = False
        self.phase = 0.0
        self.setFixedHeight(112)
        self.setObjectName("PreviewBox")

    def set_state(self, sky_name: str, enabled: bool):
        self.sky_name = sky_name
        self.enabled = enabled
        self.update()

    def step_phase(self, dt: float):
        self.phase += dt
        if self.isVisible():
            self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        clip = QPainterPath()
        clip.addRoundedRect(r, 8, 8)
        p.save()
        p.setClipPath(clip)

        name = self.sky_name
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        if name == "Galaxy":
            g.setColorAt(0.0, QColor("#090518"))
            g.setColorAt(0.55, QColor("#1b0e3a"))
            g.setColorAt(1.0, QColor("#2d1348"))
        elif name == "Sunset":
            g.setColorAt(0.0, QColor("#1c1033"))
            g.setColorAt(0.5, QColor("#7c2d3b"))
            g.setColorAt(1.0, QColor("#c96432"))
        elif name == "Minimal Dark":
            g.setColorAt(0.0, QColor("#0d0f14"))
            g.setColorAt(1.0, QColor("#181c24"))
        elif name == "Anime Sky":
            g.setColorAt(0.0, QColor("#143b6b"))
            g.setColorAt(0.6, QColor("#2b6cb0"))
            g.setColorAt(1.0, QColor("#7ab8e6"))
        elif name == "Midnight Rain":
            g.setColorAt(0.0, QColor("#070d16"))
            g.setColorAt(1.0, QColor("#122033"))
        else:
            g.setColorAt(0.0, QColor("#152947"))
            g.setColorAt(1.0, QColor("#365d8c"))
        p.fillRect(r, g)

        if name in ("Galaxy", "Anime Sky", "Midnight Rain"):
            p.setPen(Qt.NoPen)
            for i in range(16):
                sx = r.left() + ((i * 73 + self.phase * 8) % max(1.0, r.width()))
                sy = r.top() + ((i * 29) % max(1.0, r.height() * 0.65))
                p.setBrush(QColor(240, 248, 255, 110 if name == "Galaxy" else 65))
                p.drawEllipse(QPointF(sx, sy), 1.3, 1.3)

        if name == "Sunset":
            sun_y = r.top() + r.height() * 0.68 + math.sin(self.phase) * 3.0
            rg = QRadialGradient(QPointF(r.center().x(), sun_y), 38.0)
            rg.setColorAt(0.0, QColor(251, 146, 60, 140))
            rg.setColorAt(1.0, QColor(251, 146, 60, 0))
            p.fillRect(r, rg)
        elif name == "Galaxy":
            neb = QRadialGradient(QPointF(r.width() * 0.65 + math.cos(self.phase * 0.6) * 14, r.height() * 0.42), 54.0)
            neb.setColorAt(0.0, QColor(168, 85, 247, 75))
            neb.setColorAt(1.0, QColor(168, 85, 247, 0))
            p.fillRect(r, neb)
        elif name == "Midnight Rain":
            p.setPen(QPen(QColor(148, 197, 233, 55), 1.0))
            for i in range(18):
                rx = r.left() + ((i * 41 + self.phase * 28) % max(1.0, r.width()))
                ry = r.top() + ((i * 19 + self.phase * 95) % max(1.0, r.height() - 18))
                p.drawLine(QPointF(rx, ry), QPointF(rx - 3, ry + 11))

        hp = QPainterPath()
        hp.moveTo(r.left(), r.bottom())
        for x in range(int(r.left()), int(r.right()) + 12, 12):
            hy = r.bottom() - 16 - math.sin(x * 0.03 + self.phase * 0.4) * 4.0
            hp.lineTo(x, hy)
        hp.lineTo(r.right(), r.bottom())
        hp.closeSubpath()
        p.fillPath(hp, QColor(10, 12, 16, 175))

        if not self.enabled:
            p.fillRect(r, QColor(10, 12, 16, 115))

        p.setPen(QColor("#e5e7eb"))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        status = "ACTIVE" if self.enabled else "PREVIEW (MOD OFF)"
        p.drawText(QRectF(r.left() + 10, r.top() + 6, r.width() - 20, 18), Qt.AlignLeft, f"SKYBOX: {name.upper()}  •  {status}")
        p.restore()


class CrosshairPreviewBox(QFrame):
    def __init__(self):
        super().__init__()
        self.ch_name = "None"
        self.enabled = False
        self.phase = 0.0
        self.setFixedHeight(112)
        self.setObjectName("PreviewBox")

    def set_state(self, ch_name: str, enabled: bool):
        self.ch_name = ch_name
        self.enabled = enabled
        self.update()

    def step_phase(self, dt: float):
        self.phase += dt
        if self.isVisible():
            self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        clip = QPainterPath()
        clip.addRoundedRect(r, 8, 8)
        p.save()
        p.setClipPath(clip)

        p.fillRect(r, QColor("#0d1016"))
        p.setPen(QPen(QColor(255, 255, 255, 12), 1.0))
        cx = r.center().x()
        cy = r.center().y()
        p.drawLine(QPointF(r.left(), cy), QPointF(r.right(), cy))
        p.drawLine(QPointF(cx, r.top()), QPointF(cx, r.bottom()))

        col = QColor("#4ade80" if self.enabled else "#cbd5e1")
        p.setPen(QPen(col, 1.8))
        p.setBrush(col)

        name = self.ch_name
        if name == "Dot":
            p.drawEllipse(QPointF(cx, cy), 3.0, 3.0)
        elif name == "Small Cross":
            gap = 4.0
            arm = 11.0
            p.drawLine(QPointF(cx - arm, cy), QPointF(cx - gap, cy))
            p.drawLine(QPointF(cx + gap, cy), QPointF(cx + arm, cy))
            p.drawLine(QPointF(cx, cy - arm), QPointF(cx, cy - gap))
            p.drawLine(QPointF(cx, cy + gap), QPointF(cx, cy + arm))
        elif name == "Circle":
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, cy), 12.0, 12.0)
            p.setBrush(col)
            p.drawEllipse(QPointF(cx, cy), 1.8, 1.8)
        elif name == "T-Shape":
            p.drawLine(QPointF(cx - 12, cy), QPointF(cx - 3, cy))
            p.drawLine(QPointF(cx + 3, cy), QPointF(cx + 12, cy))
            p.drawLine(QPointF(cx, cy + 3), QPointF(cx, cy + 12))
        elif name == "Diamond":
            p.setBrush(Qt.NoBrush)
            d = 11.0
            dp = QPainterPath()
            dp.moveTo(cx, cy - d)
            dp.lineTo(cx + d, cy)
            dp.lineTo(cx, cy + d)
            dp.lineTo(cx - d, cy)
            dp.closeSubpath()
            p.drawPath(dp)
            p.setBrush(col)
            p.drawEllipse(QPointF(cx, cy), 1.8, 1.8)
        else:
            p.setPen(QColor("#94a3b8"))
            p.setFont(QFont("Segoe UI", 9))
            p.drawText(QRectF(cx - 50, cy - 10, 100, 20), Qt.AlignCenter, "No Crosshair")

        p.setPen(QColor("#e5e7eb"))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        status = "ACTIVE" if self.enabled else "PREVIEW (MOD OFF)"
        p.drawText(QRectF(r.left() + 10, r.top() + 6, r.width() - 20, 18), Qt.AlignLeft, f"CROSSHAIR: {name.upper()}  •  {status}")
        p.restore()


class IconFeatureBtn(QPushButton):
    def __init__(self, text: str, icon_kind: str, checkable: bool = True, checked: bool = False):
        super().__init__(text)
        self.icon_kind = icon_kind
        self.setCheckable(checkable)
        self.setChecked(checked)
        self.setMinimumHeight(38)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        fg = QColor("#86efac") if self.isChecked() else QColor("#fca5a5")
        draw_icon(p, self.icon_kind, self.width() - 22, self.height() * 0.5, fg, 13.0)


class SubSettingsBox(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("SubBox")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(14, 10, 14, 10)
        self.lay.setSpacing(8)

    def add_row(self, label_text: str, icon_kind: str, widget: QWidget):
        row = QHBoxLayout()
        row.setSpacing(8)
        icon_pad = QWidget()
        icon_pad.setFixedSize(16, 16)
        lbl = QLabel(label_text)
        lbl.setStyleSheet("color:#cbd5e1;font-size:12px;background:transparent;")
        row.addWidget(icon_pad)
        row.addWidget(lbl)
        row.addStretch()
        row.addWidget(widget)
        self.lay.addLayout(row)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for i in range(self.lay.count()):
            item = self.lay.itemAt(i)
            if item and item.layout() and item.layout().count() > 0:
                first_item = item.layout().itemAt(0)
                if first_item and first_item.widget():
                    w = first_item.widget()
                    center = w.mapTo(self, w.rect().center())
                    draw_icon(p, "gear", center.x(), center.y(), QColor("#94a3b8"), 11.0)


class ClickerWorker(QThread):
    cps_updated = Signal(int)
    active_changed = Signal(bool)

    def __init__(self, storage: StorageManager):
        super().__init__()
        self.storage = storage
        self.running = True
        self.clicking = False
        self._ts = []
        self._mouse_down_state = False

    def set_clicking(self, state: bool):
        if state and self.storage.config.get("settings", {}).get("only_in_roblox", False):
            if not is_roblox_running():
                state = False
        if self.clicking != state:
            self.clicking = state
            if not state and self._mouse_down_state and IS_WINDOWS:
                send_mouse_event(MOUSEEVENTF_LEFTUP)
                self._mouse_down_state = False
            self.active_changed.emit(state)

    def _safe_press(self) -> bool:
        if not IS_WINDOWS:
            return True
        if self._mouse_down_state:
            send_mouse_event(MOUSEEVENTF_LEFTUP)
            self._mouse_down_state = False
            time.sleep(0.0005)
        ok = send_mouse_event(MOUSEEVENTF_LEFTDOWN)
        if ok:
            self._mouse_down_state = True
        return ok

    def _safe_release(self) -> bool:
        if not IS_WINDOWS:
            return True
        ok = send_mouse_event(MOUSEEVENTF_LEFTUP)
        if ok or not self._mouse_down_state:
            self._mouse_down_state = False
        return ok

    def _compute_sword_hitreg_period(self, cps: int, ping_ms: float, variance: int, hit_fix: bool) -> float:
        base_period = 1.0 / max(1, cps)
        scale = 0.25 if hit_fix else 0.45
        jitter = random.gauss(0, (max(1, variance) * scale) / 2200.0) if variance > 0 else 0.0
        period = max(0.0018, base_period + jitter)
        if hit_fix:
            period = max(period, (ping_ms / 1000.0) * 0.08 + base_period)
        return period

    def _compute_cb_hitreg_period(self, cps: int, ping_ms: float, variance: int, hit_fix: bool) -> float:
        base_period = 1.0 / max(1, cps)
        scale = 0.22 if hit_fix else 0.40
        jitter = random.gauss(0, (max(1, variance) * scale) / 2400.0) if variance > 0 else 0.0
        period = max(0.0018, base_period + jitter)
        if hit_fix:
            period = max(period, (ping_ms / 1000.0) * 0.08 + base_period)
        return period

    def run(self):
        last_emit = time.perf_counter()
        last_rbx_check = 0.0
        rbx_ok = True
        while self.running:
            now = time.perf_counter()
            if now - last_emit >= 0.25:
                self._ts = [x for x in self._ts if x >= now - 1.0]
                self.cps_updated.emit(len(self._ts))
                last_emit = now

            only_rbx = bool(self.storage.config.get("settings", {}).get("only_in_roblox", False))
            if only_rbx and (now - last_rbx_check >= 0.5):
                rbx_ok = is_roblox_running()
                last_rbx_check = now
                if not rbx_ok and self.clicking:
                    self.set_clicking(False)

            if not self.clicking or (only_rbx and not rbx_ok):
                if self._mouse_down_state and IS_WINDOWS:
                    self._safe_release()
                time.sleep(0.005)
                continue

            p = self.storage.presets.get(
                self.storage.config.get("active_preset", "Default"),
                DEFAULT_PRESETS["Default"],
            )
            cps = max(1, min(500, int(p.get("cps", 18))))
            cdc = max(1, min(100, int(p.get("cdc", 50)))) / 100.0
            anti_ghost = bool(p.get("anti_ghost", True))
            hit_fix = bool(p.get("hit_fix", True))
            variance = int(p.get("random_variance", 5))
            ping_ms = max(0.0, float(p.get("ping_comp", 45)))

            macros = self.storage.config.get("macros", {})
            cb_active = bool(macros.get("crossbow", False))

            if cb_active:
                period = self._compute_cb_hitreg_period(cps, ping_ms, variance, hit_fix)
            else:
                period = self._compute_sword_hitreg_period(cps, ping_ms, variance, hit_fix)

            down_t = period * cdc
            up_t = period * (1.0 - cdc)
            if anti_ghost:
                min_edge = 0.0012 if hit_fix else 0.0008
                down_t = max(min_edge, down_t)
                up_t = max(min_edge, up_t)

            if self._safe_press():
                self._sleep(down_t)
                if self._safe_release():
                    self._ts.append(time.perf_counter())
            self._sleep(up_t)

    def _sleep(self, d: float):
        if d <= 0:
            return
        end = time.perf_counter() + d
        if d > 0.003:
            time.sleep(d - 0.002)
        while time.perf_counter() < end and self.clicking and self.running:
            pass

    def stop(self):
        self.running = False
        self.clicking = False
        if self._mouse_down_state and IS_WINDOWS:
            self._safe_release()
        self.wait(500)


class HotkeyWorker(QThread):
    key_pressed = Signal(str)
    close_completely_requested = Signal()

    def __init__(self, storage: StorageManager, clicker: ClickerWorker):
        super().__init__()
        self.storage = storage
        self.clicker = clicker
        self.running = True
        self._held = set()
        self._boot_guard = 0.0

    def _normalize_key(self, key) -> str:
        if hasattr(key, "char") and key.char:
            return key.char.lower()
        name = getattr(key, "name", None)
        if name:
            return str(name).lower()
        return ""

    def run(self):
        def on_press(key):
            if not self.running:
                return False
            k = self._normalize_key(key)
            if not k or k in self._held:
                return
            self._held.add(k)
            if len(k) == 1 and k.isalpha():
                self.key_pressed.emit(k.upper())

            sh_key = str(self.storage.config.get("settings", {}).get("show_hide_key", "f8")).strip().lower()
            if sh_key and k == sh_key and time.monotonic() > self._boot_guard:
                self.close_completely_requested.emit()
                return

            p = self.storage.presets.get(
                self.storage.config.get("active_preset", "Default"),
                DEFAULT_PRESETS["Default"],
            )
            if k == p.get("hotkey", "r").lower():
                if p.get("mode", "Toggle") == "Toggle":
                    self.clicker.set_clicking(not self.clicker.clicking)
                else:
                    self.clicker.set_clicking(True)

        def on_release(key):
            if not self.running:
                return False
            k = self._normalize_key(key)
            self._held.discard(k)
            p = self.storage.presets.get(
                self.storage.config.get("active_preset", "Default"),
                DEFAULT_PRESETS["Default"],
            )
            if k == p.get("hotkey", "r").lower() and p.get("mode", "Toggle") == "Hold":
                self.clicker.set_clicking(False)

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.start()
        while self.running:
            time.sleep(0.1)
        listener.stop()

    def stop(self):
        self.running = False
        self.wait(500)


class SliderRow(QWidget):
    valueChanged = Signal(int)

    def __init__(self, title: str, icon_kind: str, lo: int, hi: int, val: int, suffix: str = ""):
        super().__init__()
        self.icon_kind = icon_kind
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(3)

        top = QHBoxLayout()
        self.icon_pad = QWidget()
        self.icon_pad.setFixedSize(18, 18)
        lbl = QLabel(title)
        lbl.setStyleSheet("font-weight:600;color:#e5e7eb;background:transparent;")
        top.addWidget(self.icon_pad)
        top.addWidget(lbl)
        top.addStretch()

        self.spin = QSpinBox()
        self.spin.setRange(lo, hi)
        self.spin.setValue(val)
        if suffix:
            self.spin.setSuffix(f" {suffix}")
        self.spin.setFixedWidth(98)
        top.addWidget(self.spin)
        lay.addLayout(top)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(lo, hi)
        self.slider.setValue(val)
        lay.addWidget(self.slider)

        self.slider.valueChanged.connect(self._from_s)
        self.spin.valueChanged.connect(self._from_p)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        draw_icon(p, self.icon_kind, 9, 11, QColor("#9ca3af"), 12.0)

    def _from_s(self, v):
        self.spin.blockSignals(True)
        self.spin.setValue(v)
        self.spin.blockSignals(False)
        self.valueChanged.emit(v)

    def _from_p(self, v):
        self.slider.blockSignals(True)
        self.slider.setValue(v)
        self.slider.blockSignals(False)
        self.valueChanged.emit(v)

    def setValue(self, v):
        self.slider.blockSignals(True)
        self.spin.blockSignals(True)
        self.slider.setValue(v)
        self.spin.setValue(v)
        self.slider.blockSignals(False)
        self.spin.blockSignals(False)


class HomeCard(QFrame):
    clicked = Signal(int)

    def __init__(self, target_idx: int, title: str, subtitle: str, icon_kind: str):
        super().__init__()
        self.target_idx = target_idx
        self.title = title
        self.subtitle = subtitle
        self.icon_kind = icon_kind
        self.accent_hex = "#94a3b8"
        self.setObjectName("HomeCard")
        self.setMinimumHeight(116)
        self.setCursor(Qt.PointingHandCursor)

    def set_accent(self, hex_col: str):
        self.accent_hex = hex_col
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.target_idx)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())

        acc = QColor(self.accent_hex)
        acc.setAlpha(130)
        p.setPen(QPen(acc, 1.5))
        p.drawLine(QPointF(r.left() + 14, r.top() + 1), QPointF(r.left() + 92, r.top() + 1))

        p.setPen(QColor("#ffffff"))
        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.drawText(QRectF(22, 20, r.width() - 120, 24), Qt.AlignLeft | Qt.AlignVCenter, self.title)
        p.setPen(QColor("#cbd5e1"))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRectF(22, 46, r.width() - 120, 24), Qt.AlignLeft | Qt.AlignVCenter, self.subtitle)

        badge_c = QColor(self.accent_hex)
        badge_c.setAlpha(42)
        p.setBrush(badge_c)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(22, 76, 74, 20), 6, 6)
        p.setPen(QColor(self.accent_hex))
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRectF(22, 76, 74, 20), Qt.AlignCenter, "OPEN TAB")

        draw_icon(p, self.icon_kind, r.width() - 54, r.height() * 0.5 + 2, QColor(255, 255, 255, 32), 38.0)


class RailBtn(QPushButton):
    def __init__(self, idx: int, kind: str, tip: str):
        super().__init__()
        self.idx = idx
        self.kind = kind
        self.setToolTip(tip)
        self.setCheckable(True)
        self.setFixedSize(36, 34)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        path = QPainterPath()
        path.addRoundedRect(r, 8, 8)
        if self.isChecked():
            p.fillPath(path, QColor(34, 197, 94, 68))
            p.setPen(QPen(QColor("#22c55e"), 1.3))
            fg = QColor("#86efac")
        else:
            p.fillPath(path, QColor(239, 68, 68, 42))
            p.setPen(QPen(QColor("#ef4444"), 1.1))
            fg = QColor("#fca5a5")
        p.drawPath(path)
        draw_icon(p, self.kind, r.center().x(), r.center().y(), fg, 13.0)


class SolitudeApp(QMainWindow):
    def __init__(self):
        super().__init__()
        mark_closed_state(False)
        ensure_guard_running()
        self.storage = StorageManager()
        self.wheel_filter = NoWheelFilter(self)
        QApplication.instance().installEventFilter(self.wheel_filter)
        self.phase = 0.0
        self._embers = [
            (random.random(), random.random(), 1.5 + random.random() * 2.0, 0.0008 + random.random() * 0.0012, random.random() * 6.28)
            for _ in range(18)
        ]
        self.last_key = "W"
        self.last_cps = 0
        self.last_ping = 38
        self._fps_frames = 0
        self._fps_last = time.perf_counter()
        self.current_fps = 144
        self.home_cards = []
        self.hud_selected = "FPS"

        self.setWindowTitle("Solitude")
        self.setWindowIcon(QIcon(load_logo_pixmap(64)))
        self.resize(1160, 720)
        self.setMinimumSize(960, 620)

        self.hud_win = HudOverlayWindow(self.storage)
        self.clicker = ClickerWorker(self.storage)
        self.hotkey = HotkeyWorker(self.storage, self.clicker)
        self.hotkey.key_pressed.connect(self._on_key_pressed)
        self.hotkey.close_completely_requested.connect(self._close_completely_and_save)

        self._build_ui()
        self._apply_theme()
        self._sync_hud_overlay()

        self.clicker.start()
        self.hotkey.start()

        self.anim = QTimer(self)
        self.anim.timeout.connect(self._tick)
        self.anim.start(30)

        self.autosave = QTimer(self)
        self.autosave.timeout.connect(self.storage.save_all)
        self.autosave.start(1500)

    def _close_completely_and_save(self):
        ensure_guard_running()
        mark_closed_state(True)
        self.clicker.set_clicking(False)
        self.storage.save_all()
        try:
            self.hud_win.hide()
        except Exception:
            pass
        os._exit(0)

    def _wrap_scroll(self, inner: QWidget) -> QScrollArea:
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setStyleSheet("background:transparent;")
        inner.setStyleSheet("background:transparent;")
        sc.setWidget(inner)
        return sc

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(48)
        tl = QHBoxLayout(topbar)
        tl.setContentsMargins(16, 0, 16, 0)
        tl.setSpacing(10)

        logo_lbl = QLabel()
        logo_lbl.setFixedSize(28, 28)
        logo_lbl.setPixmap(load_logo_pixmap(28))
        logo_lbl.setStyleSheet("border-radius:6px;background:transparent;")
        tl.addWidget(logo_lbl)

        brand = QLabel("SOLITUDE")
        brand.setStyleSheet("font-weight:800;font-size:15px;letter-spacing:1.2px;color:#ffffff;background:transparent;")
        tl.addWidget(brand)

        self.top_preset_badge = QLabel(self.storage.config.get("active_preset", "Default"))
        self.top_preset_badge.setObjectName("AccentBadge")
        tl.addWidget(self.top_preset_badge)
        tl.addStretch()

        self.search = QLineEdit()
        self.search.setObjectName("SearchBox")
        self.search.setPlaceholderText("Search Solitude")
        self.search.setFixedWidth(250)
        self.search.textChanged.connect(self._on_search)
        tl.addWidget(self.search)

        ctrl_k = QLabel("Ctrl K")
        ctrl_k.setStyleSheet("color:#cbd5e1;font-size:11px;font-weight:600;background:rgba(30,36,48,225);border:1px solid rgba(255,255,255,26);padding:3px 8px;border-radius:6px;")
        tl.addWidget(ctrl_k)
        tl.addStretch()
        outer.addWidget(topbar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        rail = QFrame()
        rail.setObjectName("LeftRail")
        rail.setFixedWidth(54)
        rl = QVBoxLayout(rail)
        rl.setContentsMargins(9, 12, 9, 12)
        rl.setSpacing(6)

        self.rail_btns = []
        for i, (k, tip) in enumerate([
            ("home", "Home"),
            ("clicker", "Clicker"),
            ("macros", "Macros"),
            ("tweaks", "Tweaks"),
            ("hud", "HUD"),
            ("mods", "Mods"),
            ("themes", "Themes"),
            ("settings", "Settings"),
        ]):
            rb = RailBtn(i, k, tip)
            rb.setChecked(i == 0)
            rb.clicked.connect(lambda ch, idx=i: self._go(idx))
            rl.addWidget(rb)
            self.rail_btns.append(rb)
        rl.addStretch()
        body.addWidget(rail)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._page_home())
        self.stack.addWidget(self._page_clicker())
        self.stack.addWidget(self._page_macros())
        self.stack.addWidget(self._page_tweaks())
        self.stack.addWidget(self._page_hud())
        self.stack.addWidget(self._page_mods())
        self.stack.addWidget(self._page_themes())
        self.stack.addWidget(self._page_settings())
        body.addWidget(self.stack, 1)
        outer.addLayout(body, 1)

        self.clicker.cps_updated.connect(self._on_cps_updated)
        self.clicker.active_changed.connect(self._on_clicker_state)

    def _on_cps_updated(self, v: int):
        self.last_cps = v
        self.cps_badge.setText(f"{v} CPS")
        self._sync_hud_overlay()

    def _on_key_pressed(self, k_str: str):
        self.last_key = k_str
        self._sync_hud_overlay()

    def _page_home(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(46, 28, 46, 28)
        l.setSpacing(16)

        top_h = QHBoxLayout()
        left_h = QVBoxLayout()
        left_h.setSpacing(6)

        w_lbl = QLabel("Welcome to Solitude")
        w_lbl.setStyleSheet("font-size:26px;font-weight:700;color:#ffffff;background:transparent;")
        left_h.addWidget(w_lbl)

        pill_row = QHBoxLayout()
        pill_row.setSpacing(8)
        running = is_roblox_running()
        self.rbx_pill = QLabel("● Roblox running" if running else "● Roblox not running")
        self.rbx_pill.setStyleSheet("background:rgba(28,31,38,215);border:1px solid rgba(255,255,255,24);color:#cbd5e1;padding:4px 10px;border-radius:10px;font-size:11px;font-weight:600;")
        self.prof_pill = QLabel(f"● {len(self.storage.presets)} profiles on")
        self.prof_pill.setStyleSheet("background:rgba(24,38,30,220);border:1px solid rgba(34,197,94,90);color:#4ade80;padding:4px 10px;border-radius:10px;font-size:11px;font-weight:600;")
        pill_row.addWidget(self.rbx_pill)
        pill_row.addWidget(self.prof_pill)
        pill_row.addStretch()
        left_h.addLayout(pill_row)
        top_h.addLayout(left_h)

        ver_box = QFrame()
        ver_box.setObjectName("VerBox")
        ver_box.setFixedWidth(142)
        vl = QVBoxLayout(ver_box)
        vl.setContentsMargins(12, 8, 12, 8)
        vl.setSpacing(2)
        vl.addWidget(QLabel("VERSION", styleSheet="font-size:10px;font-weight:700;color:#94a3b8;letter-spacing:1px;background:transparent;"))
        vl.addWidget(QLabel("✓ Up to date", styleSheet="font-size:12px;font-weight:700;color:#ffffff;background:transparent;"))
        vl.addWidget(QLabel("v0.5.1", styleSheet="font-size:11px;color:#cbd5e1;background:transparent;"))
        top_h.addWidget(ver_box, 0, Qt.AlignTop)
        l.addLayout(top_h)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.home_cards.clear()
        for idx, (target, t, sub, kind) in enumerate([
            (1, "Clicker", "CPS, hit-reg timing, Anti-Ghost and Hit-Fix.", "clicker"),
            (2, "Macros", "Quick-Switch and Crossbow slot sequences.", "macros"),
            (3, "Tweaks", "FPS Uncap, FSO off, priority & power tweaks.", "tweaks"),
            (7, "Settings", "Only in Roblox, Start with Windows & Show/Hide Key.", "settings"),
        ]):
            card = HomeCard(target, t, sub, kind)
            card.clicked.connect(self._go)
            grid.addWidget(card, idx // 2, idx % 2)
            self.home_cards.append(card)
        l.addLayout(grid)

        bot = QHBoxLayout()
        bot.setSpacing(24)

        qa = QVBoxLayout()
        qa.setSpacing(6)
        qa.addWidget(QLabel("QUICK ACTIONS", styleSheet="font-size:10px;font-weight:700;color:#94a3b8;letter-spacing:1px;background:transparent;"))

        b_tw = IconFeatureBtn("Apply recommended tweaks", "bolt", True, bool(self.storage.config["tweaks"].get("timer_res", False)))
        b_tw.clicked.connect(self._apply_rec_tweaks)
        qa.addWidget(b_tw)

        b_pg = IconFeatureBtn("Test ping to Roblox", "gauge", True, False)
        b_pg.clicked.connect(self._test_ping)
        qa.addWidget(b_pg)

        self.ping_out = QLabel("")
        self.ping_out.setStyleSheet("color:#cbd5e1;font-size:11px;background:transparent;")
        qa.addWidget(self.ping_out)
        bot.addLayout(qa, 1)

        wn_box = QFrame()
        wn_box.setObjectName("SubBox")
        wn = QVBoxLayout(wn_box)
        wn.setContentsMargins(14, 10, 14, 10)
        wn.setSpacing(4)
        wn.addWidget(QLabel("WHAT'S NEW", styleSheet="font-size:10px;font-weight:700;color:#94a3b8;letter-spacing:1px;background:transparent;"))
        for line in [
            "• Custom auto clicker logo added to top bar & Clicker tab.",
            "• Show/Hide Key closes completely & reopens on press while saving.",
            "• Settings tab: Only in Roblox, Start with Windows & Show/Hide Key.",
            "• Keystrokes overlay renders WASD + LMB/RMB CPS matching preview.",
        ]:
            lbl = QLabel(line)
            lbl.setStyleSheet("color:#e2e8f0;font-size:11px;background:transparent;")
            wn.addWidget(lbl)
        bot.addWidget(wn_box, 1)
        l.addLayout(bot)

        return self._wrap_scroll(w)

    def _page_clicker(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(36, 22, 36, 22)
        l.setSpacing(9)

        p = self.storage.presets.get(
            self.storage.config.get("active_preset", "Default"),
            DEFAULT_PRESETS["Default"],
        )

        top = QHBoxLayout()
        clicker_logo = QLabel()
        clicker_logo.setFixedSize(32, 32)
        clicker_logo.setPixmap(load_logo_pixmap(32))
        clicker_logo.setStyleSheet("border-radius:7px;background:transparent;")
        top.addWidget(clicker_logo)
        top.addWidget(QLabel("Clicker", styleSheet="font-size:20px;font-weight:700;color:#fff;background:transparent;"))
        self.prof_cmb = QComboBox()
        self.prof_cmb.addItems(list(self.storage.presets.keys()))
        self.prof_cmb.setCurrentText(self.storage.config.get("active_preset", "Default"))
        self.prof_cmb.currentTextChanged.connect(self._on_prof)
        top.addWidget(self.prof_cmb)
        top.addStretch()
        self.cps_badge = QLabel("0 CPS")
        self.cps_badge.setObjectName("AccentBadge")
        top.addWidget(self.cps_badge)
        l.addLayout(top)

        self.sl_cps = SliderRow("Clicks Per Second", "bolt", 1, 500, p["cps"], "CPS")
        self.sl_cdc = SliderRow("Click Duty Cycle", "gauge", 1, 100, p["cdc"], "%")
        self.sl_ping = SliderRow("Ping Offset", "target", 20, 300, p["ping_comp"], "ms")
        self.sl_sm = SliderRow("Smoothness", "palette", 1, 100, p["smoothness"], "%")
        for s in (self.sl_cps, self.sl_cdc, self.sl_ping, self.sl_sm):
            s.valueChanged.connect(self._sync_prof)
            l.addWidget(s)

        mr = QHBoxLayout()
        self.mode_cmb = QComboBox()
        self.mode_cmb.addItems(["Toggle", "Hold"])
        self.mode_cmb.setCurrentText(p.get("mode", "Toggle"))
        self.mode_cmb.currentTextChanged.connect(self._sync_prof)

        self.hk_inp = QLineEdit(p.get("hotkey", "r").upper())
        self.hk_inp.setMaxLength(1)
        self.hk_inp.setFixedWidth(44)
        self.hk_inp.setAlignment(Qt.AlignCenter)
        self.hk_inp.textChanged.connect(self._sync_prof)

        mr.addWidget(QLabel("Mode:"))
        mr.addWidget(self.mode_cmb)
        mr.addWidget(QLabel("Hotkey:"))
        mr.addWidget(self.hk_inp)
        mr.addStretch()
        l.addLayout(mr)

        self.chk_g = QCheckBox("Anti-Ghost")
        self.chk_g.setChecked(p["anti_ghost"])
        self.chk_g.stateChanged.connect(self._sync_prof)

        self.chk_h = QCheckBox("Hit-Fix")
        self.chk_h.setChecked(p["hit_fix"])
        self.chk_h.stateChanged.connect(self._sync_prof)

        for c in (self.chk_g, self.chk_h):
            l.addWidget(c)

        self.act_btn = IconFeatureBtn("Auto Clicker: OFF", "power", True, False)
        self.act_btn.setFixedHeight(40)
        self.act_btn.clicked.connect(lambda ch: (self.clicker.set_clicking(ch), self.storage.save_all()))
        l.addWidget(self.act_btn)
        return self._wrap_scroll(w)

    def _page_macros(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(36, 22, 36, 22)
        l.setSpacing(10)
        l.addWidget(QLabel("Macros", styleSheet="font-size:20px;font-weight:700;color:#fff;background:transparent;"))
        m = self.storage.config.setdefault("macros", dict(DEFAULT_CONFIG["macros"]))
        m.pop("auto_kit", None)
        m.pop("kit_slot", None)

        qs_btn = IconFeatureBtn("Quick-Switch Macro", "bolt", True, bool(m.get("quick_switch", False)))
        qs_box = SubSettingsBox()
        sword_slot = QLineEdit(str(m.get("sword_slot", "1")))
        sword_slot.setMaxLength(2)
        sword_slot.setFixedWidth(56)
        sword_slot.setAlignment(Qt.AlignCenter)

        item_slot = QLineEdit(str(m.get("item_slot", "2")))
        item_slot.setMaxLength(2)
        item_slot.setFixedWidth(56)
        item_slot.setAlignment(Qt.AlignCenter)

        qs_hk = QLineEdit(str(m.get("quick_hotkey", "q")).upper())
        qs_hk.setMaxLength(1)
        qs_hk.setFixedWidth(44)
        qs_hk.setAlignment(Qt.AlignCenter)

        qs_delay = QSpinBox()
        qs_delay.setRange(5, 500)
        qs_delay.setSuffix(" ms")
        qs_delay.setValue(int(m.get("quick_delay", 25)))
        qs_delay.setFixedWidth(96)

        def sync_qs():
            m["quick_switch"] = qs_btn.isChecked()
            s_val = sword_slot.text().strip()
            if s_val:
                m["sword_slot"] = s_val
            i_val = item_slot.text().strip()
            if i_val:
                m["item_slot"] = i_val
            hk = qs_hk.text().strip().lower()
            if hk:
                m["quick_hotkey"] = hk
            m["quick_delay"] = qs_delay.value()
            self.storage.save_all()

        qs_btn.clicked.connect(lambda ch: sync_qs())
        sword_slot.textChanged.connect(lambda _: sync_qs())
        item_slot.textChanged.connect(lambda _: sync_qs())
        qs_hk.textChanged.connect(lambda _: sync_qs())
        qs_delay.valueChanged.connect(lambda _: sync_qs())
        qs_box.add_row("Sword Slot", "bolt", sword_slot)
        qs_box.add_row("Item Slot", "cube", item_slot)
        qs_box.add_row("Trigger Key", "target", qs_hk)
        qs_box.add_row("Switch Delay", "gauge", qs_delay)
        l.addWidget(qs_btn)
        l.addWidget(qs_box)

        cb_btn = IconFeatureBtn("Crossbow Sequence", "target", True, bool(m.get("crossbow", False)))
        cb_box = SubSettingsBox()
        crossbow_slot = QLineEdit(str(m.get("crossbow_slot", "3")))
        crossbow_slot.setMaxLength(2)
        crossbow_slot.setFixedWidth(56)
        crossbow_slot.setAlignment(Qt.AlignCenter)

        followup_slot = QLineEdit(str(m.get("followup_slot", "1")))
        followup_slot.setMaxLength(2)
        followup_slot.setFixedWidth(56)
        followup_slot.setAlignment(Qt.AlignCenter)

        cb_hk = QLineEdit(str(m.get("cb_hotkey", "z")).upper())
        cb_hk.setMaxLength(1)
        cb_hk.setFixedWidth(44)
        cb_hk.setAlignment(Qt.AlignCenter)

        cb_delay = QSpinBox()
        cb_delay.setRange(5, 500)
        cb_delay.setSuffix(" ms")
        cb_delay.setValue(int(m.get("cb_delay", 35)))
        cb_delay.setFixedWidth(96)

        def sync_cb():
            m["crossbow"] = cb_btn.isChecked()
            c_val = crossbow_slot.text().strip()
            if c_val:
                m["crossbow_slot"] = c_val
            f_val = followup_slot.text().strip()
            if f_val:
                m["followup_slot"] = f_val
            hk = cb_hk.text().strip().lower()
            if hk:
                m["cb_hotkey"] = hk
            m["cb_delay"] = cb_delay.value()
            self.storage.save_all()

        cb_btn.clicked.connect(lambda ch: sync_cb())
        crossbow_slot.textChanged.connect(lambda _: sync_cb())
        followup_slot.textChanged.connect(lambda _: sync_cb())
        cb_hk.textChanged.connect(lambda _: sync_cb())
        cb_delay.valueChanged.connect(lambda _: sync_cb())
        cb_box.add_row("Crossbow Slot", "target", crossbow_slot)
        cb_box.add_row("Follow-Up Slot", "bolt", followup_slot)
        cb_box.add_row("Sequence Key", "target", cb_hk)
        cb_box.add_row("Step Delay", "gauge", cb_delay)
        l.addWidget(cb_btn)
        l.addWidget(cb_box)

        l.addStretch()
        return self._wrap_scroll(w)

    def _page_tweaks(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(36, 22, 36, 22)
        l.setSpacing(10)
        l.addWidget(QLabel("Tweaks", styleSheet="font-size:20px;font-weight:700;color:#fff;background:transparent;"))

        tw = self.storage.config.setdefault("tweaks", dict(DEFAULT_CONFIG["tweaks"]))

        uncap_btn = IconFeatureBtn("FPS Uncap / Limit Controller", "bolt", True, bool(tw.get("fps_uncap_enabled", True)))
        uncap_box = SubSettingsBox()
        fps_mode_cmb = QComboBox()
        fps_mode_cmb.addItems(FPS_PRESETS)
        fps_mode_cmb.setCurrentText(str(tw.get("fps_mode", "Uncapped")))
        fps_mode_cmb.setFixedWidth(130)

        fps_cap_spin = QSpinBox()
        fps_cap_spin.setRange(60, 1000)
        fps_cap_spin.setSuffix(" FPS")
        fps_cap_spin.setValue(int(tw.get("fps_cap_val", 360)))
        fps_cap_spin.setFixedWidth(110)

        def sync_uncap():
            tw["fps_uncap_enabled"] = uncap_btn.isChecked()
            mode_txt = fps_mode_cmb.currentText()
            tw["fps_mode"] = mode_txt
            if mode_txt == "Uncapped":
                tw["fps_cap_val"] = 999
                fps_cap_spin.setValue(999)
            else:
                try:
                    num = int(mode_txt.split()[0])
                    tw["fps_cap_val"] = num
                    fps_cap_spin.setValue(num)
                except Exception:
                    tw["fps_cap_val"] = fps_cap_spin.value()
            self.storage.save_all()

        uncap_btn.clicked.connect(lambda ch: sync_uncap())
        fps_mode_cmb.currentTextChanged.connect(lambda _: sync_uncap())
        fps_cap_spin.valueChanged.connect(lambda v: (tw.__setitem__("fps_cap_val", v), self.storage.save_all()))
        uncap_box.add_row("FPS Mode", "gauge", fps_mode_cmb)
        uncap_box.add_row("Custom Cap Target", "bolt", fps_cap_spin)
        l.addWidget(uncap_btn)
        l.addWidget(uncap_box)

        hp_btn = IconFeatureBtn("High Process Priority & CPU Affinity", "bolt", True, bool(tw.get("high_priority", False)))
        hp_box = SubSettingsBox()
        prio_cmb = QComboBox()
        prio_cmb.addItems(["Normal", "Above Normal", "High"])
        prio_cmb.setCurrentText(str(tw.get("priority_level", "High")))
        prio_cmb.setFixedWidth(130)

        cores_cmb = QComboBox()
        cores_cmb.addItems(["All Cores", "Balanced"])
        cores_cmb.setCurrentText("All Cores" if tw.get("all_cores", True) else "Balanced")
        cores_cmb.setFixedWidth(130)

        def sync_hp():
            tw["high_priority"] = hp_btn.isChecked()
            tw["priority_level"] = prio_cmb.currentText()
            tw["all_cores"] = (cores_cmb.currentText() == "All Cores")
            if tw["high_priority"]:
                boost_roblox_priority(tw["priority_level"], True, tw["all_cores"])
            self.storage.save_all()

        hp_btn.clicked.connect(lambda ch: sync_hp())
        prio_cmb.currentTextChanged.connect(lambda _: sync_hp())
        cores_cmb.currentTextChanged.connect(lambda _: sync_hp())
        hp_box.add_row("Priority Class", "gauge", prio_cmb)
        hp_box.add_row("CPU Core Mask", "cube", cores_cmb)
        l.addWidget(hp_btn)
        l.addWidget(hp_box)

        fso_b = IconFeatureBtn("Disable Fullscreen Optimizations (Roblox)", "display", True, bool(tw.get("disable_fso", False)))
        fso_b.clicked.connect(lambda ch: (tw.__setitem__("disable_fso", ch), set_roblox_fso_flag(ch), self.storage.save_all()))
        l.addWidget(fso_b)

        gpu_b = IconFeatureBtn("GPU Low-Latency / Frame Pacing Mode", "cube", True, bool(tw.get("low_latency_gpu", False)))
        gpu_b.clicked.connect(lambda ch: (tw.__setitem__("low_latency_gpu", ch), set_timer_resolution(ch or bool(tw.get("timer_res", False))), self.storage.save_all()))
        l.addWidget(gpu_b)

        rbx_b = IconFeatureBtn("Boost Roblox Process Priority", "target", True, bool(tw.get("roblox_boost", False)))
        rbx_b.clicked.connect(lambda ch: (tw.__setitem__("roblox_boost", ch), boost_roblox_priority(str(tw.get("priority_level", "High")), ch, bool(tw.get("all_cores", True))), self.storage.save_all()))
        l.addWidget(rbx_b)

        pwr_b = IconFeatureBtn("High Performance Power Plan", "bolt", True, bool(tw.get("high_perf_plan", False)))
        pwr_b.clicked.connect(lambda ch: (tw.__setitem__("high_perf_plan", ch), set_high_perf_power_plan(ch), self.storage.save_all()))
        l.addWidget(pwr_b)

        tr_btn = IconFeatureBtn("1ms Timer Resolution", "gauge", True, bool(tw.get("timer_res", False)))
        tr_btn.clicked.connect(lambda ch: self._toggle_tweak("timer_res", ch))
        l.addWidget(tr_btn)

        ng_btn = IconFeatureBtn("Disable Nagle Algorithm", "shield", True, bool(tw.get("nagle_disabled", False)))
        ng_btn.clicked.connect(lambda ch: self._toggle_tweak("nagle_disabled", ch))
        l.addWidget(ng_btn)

        bg_b = IconFeatureBtn("Auto Background Memory Trim", "cube", True, bool(tw.get("bg_trim", False)))
        bg_b.clicked.connect(lambda ch: (tw.__setitem__("bg_trim", ch), flush_standby_memory() if ch else None, self.storage.save_all()))
        l.addWidget(bg_b)

        trim_b = IconFeatureBtn("Trim Working Sets Now", "reset", True, False)
        trim_b.clicked.connect(lambda ch: (flush_standby_memory(), trim_b.setChecked(False), self.storage.save_all()))
        l.addWidget(trim_b)

        l.addStretch()
        return self._wrap_scroll(w)

    def _page_hud(self) -> QWidget:
        root = QWidget()
        main_lay = QHBoxLayout(root)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        h_cfg = self.storage.config.setdefault("hud", dict(DEFAULT_CONFIG["hud"]))
        h_cfg.pop("show_graph", None)

        left_pane = QFrame()
        left_pane.setObjectName("SubBox")
        left_pane.setFixedWidth(215)
        lp_lay = QVBoxLayout(left_pane)
        lp_lay.setContentsMargins(12, 16, 12, 16)
        lp_lay.setSpacing(6)
        lp_lay.addWidget(QLabel("OVERLAYS", styleSheet="font-size:10px;font-weight:700;color:#94a3b8;letter-spacing:1px;background:transparent;"))

        overlay_defs = [
            ("FPS", "show_fps", "bolt"),
            ("Ping", "show_ping", "target"),
            ("Keystrokes", "show_keys", "display"),
            ("CPS", "show_cps", "gauge"),
            ("Status", "show_roblox", "cube"),
            ("Preset", "show_profile", "palette"),
        ]
        self.hud_nav_btns = {}
        self.hud_toggle_btns = {}

        for title, cfg_key, icon_k in overlay_defs:
            row = QHBoxLayout()
            row.setSpacing(6)
            sel_btn = QPushButton(f"  {title}")
            sel_btn.setCheckable(True)
            sel_btn.setChecked(title == self.hud_selected)
            sel_btn.setFixedHeight(32)
            sel_btn.setCursor(Qt.PointingHandCursor)

            t_btn = QPushButton("ON" if h_cfg.get(cfg_key, False) else "OFF")
            t_btn.setCheckable(True)
            t_btn.setChecked(bool(h_cfg.get(cfg_key, False)))
            t_btn.setFixedSize(44, 26)
            t_btn.setCursor(Qt.PointingHandCursor)

            def select_overlay(name=title):
                self.hud_selected = name
                for n, b in self.hud_nav_btns.items():
                    b.setChecked(n == name)
                self.hud_title_lbl.setText(name)
                self._refresh_hud_detail()

            def toggle_overlay(checked, k=cfg_key, tb=t_btn):
                h_cfg[k] = checked
                tb.setText("ON" if checked else "OFF")
                self._sync_hud_overlay()
                self.storage.save_all()

            sel_btn.clicked.connect(lambda ch, fn=select_overlay: fn())
            t_btn.clicked.connect(toggle_overlay)
            row.addWidget(sel_btn, 1)
            row.addWidget(t_btn)
            lp_lay.addLayout(row)
            self.hud_nav_btns[title] = sel_btn
            self.hud_toggle_btns[title] = t_btn

        lp_lay.addStretch()
        main_lay.addWidget(left_pane)

        detail_inner = QWidget()
        dl = QVBoxLayout(detail_inner)
        dl.setContentsMargins(28, 20, 28, 20)
        dl.setSpacing(12)

        d_top = QHBoxLayout()
        self.hud_title_lbl = QLabel(self.hud_selected)
        self.hud_title_lbl.setStyleSheet("font-size:22px;font-weight:700;color:#ffffff;background:transparent;")
        self.hud_active_switch = QPushButton("ON" if h_cfg.get("show_fps", False) else "OFF")
        self.hud_active_switch.setCheckable(True)
        self.hud_active_switch.setChecked(bool(h_cfg.get("show_fps", False)))
        self.hud_active_switch.setFixedSize(56, 30)
        self.hud_active_switch.setCursor(Qt.PointingHandCursor)

        def on_detail_switch(checked):
            mapping = {t: k for t, k, _ in overlay_defs}
            k = mapping.get(self.hud_selected, "show_fps")
            h_cfg[k] = checked
            self.hud_active_switch.setText("ON" if checked else "OFF")
            if self.hud_selected in self.hud_toggle_btns:
                tb = self.hud_toggle_btns[self.hud_selected]
                tb.blockSignals(True)
                tb.setChecked(checked)
                tb.setText("ON" if checked else "OFF")
                tb.blockSignals(False)
            self._sync_hud_overlay()
            self.storage.save_all()

        self.hud_active_switch.clicked.connect(on_detail_switch)
        d_top.addWidget(self.hud_title_lbl)
        d_top.addStretch()
        d_top.addWidget(self.hud_active_switch)
        dl.addLayout(d_top)

        self.hud_preview_card = HudPreviewCard()
        dl.addWidget(self.hud_preview_card)

        lim_box = SubSettingsBox()
        self.warn_spin = QSpinBox()
        self.warn_spin.setRange(5, 500)
        self.warn_spin.setValue(int(h_cfg.get("fps_warn", 60)))
        self.warn_spin.setFixedWidth(84)

        self.crit_spin = QSpinBox()
        self.crit_spin.setRange(5, 500)
        self.crit_spin.setValue(int(h_cfg.get("fps_crit", 30)))
        self.crit_spin.setFixedWidth(84)

        def sync_limits():
            if self.hud_selected == "Ping":
                h_cfg["ping_warn"] = self.warn_spin.value()
                h_cfg["ping_crit"] = self.crit_spin.value()
            else:
                h_cfg["fps_warn"] = self.warn_spin.value()
                h_cfg["fps_crit"] = self.crit_spin.value()
            self._refresh_hud_detail()
            self._sync_hud_overlay()
            self.storage.save_all()

        self.warn_spin.valueChanged.connect(lambda _: sync_limits())
        self.crit_spin.valueChanged.connect(lambda _: sync_limits())
        lim_box.add_row("Amber Limit", "gauge", self.warn_spin)
        lim_box.add_row("Red Limit", "target", self.crit_spin)
        dl.addWidget(lim_box)

        dl.addWidget(QLabel("LOOK AND POSITION", styleSheet="font-size:10px;font-weight:700;color:#94a3b8;letter-spacing:1px;background:transparent;"))

        pos_box = SubSettingsBox()
        self.scale_sl = SliderRow("Size", "display", 75, 150, int(h_cfg.get("scale", 100)), "%")
        op_spin = QSpinBox()
        op_spin.setRange(20, 100)
        op_spin.setSuffix(" %")
        op_spin.setValue(int(h_cfg.get("opacity", 88)))
        op_spin.setFixedWidth(96)

        x_spin = QSpinBox()
        x_spin.setRange(0, 3840)
        x_spin.setValue(int(h_cfg.get("pos_x", 40)))
        x_spin.setFixedWidth(96)

        y_spin = QSpinBox()
        y_spin.setRange(0, 2160)
        y_spin.setValue(int(h_cfg.get("pos_y", 40)))
        y_spin.setFixedWidth(96)

        reset_pos_btn = QPushButton("Reset position")
        reset_pos_btn.setCheckable(False)
        reset_pos_btn.setFixedWidth(115)
        reset_pos_btn.setCursor(Qt.PointingHandCursor)

        def sync_hud():
            h_cfg["scale"] = self.scale_sl.slider.value()
            h_cfg["opacity"] = op_spin.value()
            h_cfg["pos_x"] = x_spin.value()
            h_cfg["pos_y"] = y_spin.value()
            self._sync_hud_overlay()
            self.storage.save_all()

        def reset_pos():
            x_spin.setValue(40)
            y_spin.setValue(40)
            self.scale_sl.setValue(100)
            sync_hud()

        self.scale_sl.valueChanged.connect(lambda _: sync_hud())
        op_spin.valueChanged.connect(lambda _: sync_hud())
        x_spin.valueChanged.connect(lambda _: sync_hud())
        y_spin.valueChanged.connect(lambda _: sync_hud())
        reset_pos_btn.clicked.connect(reset_pos)

        pos_box.lay.addWidget(self.scale_sl)
        pos_box.add_row("Overlay Opacity", "display", op_spin)
        pos_box.add_row("Position X", "target", x_spin)
        pos_box.add_row("Position Y", "target", y_spin)
        pos_box.add_row("Reset Position", "reset", reset_pos_btn)
        dl.addWidget(pos_box)

        dl.addStretch()
        main_lay.addWidget(self._wrap_scroll(detail_inner), 1)
        self._refresh_hud_detail()
        return root

    def _refresh_hud_detail(self):
        if not hasattr(self, "hud_preview_card"):
            return
        h_cfg = self.storage.config.get("hud", {})
        t = THEMES.get(self.storage.config.get("theme", "Smoke"), THEMES["Smoke"])
        mapping = {"FPS": "show_fps", "Ping": "show_ping", "Keystrokes": "show_keys", "CPS": "show_cps", "Status": "show_roblox", "Preset": "show_profile"}
        k = mapping.get(self.hud_selected, "show_fps")
        en = bool(h_cfg.get(k, False))
        self.hud_active_switch.blockSignals(True)
        self.hud_active_switch.setChecked(en)
        self.hud_active_switch.setText("ON" if en else "OFF")
        self.hud_active_switch.blockSignals(False)

        self.warn_spin.blockSignals(True)
        self.crit_spin.blockSignals(True)
        if self.hud_selected == "Ping":
            self.warn_spin.setValue(int(h_cfg.get("ping_warn", 100)))
            self.crit_spin.setValue(int(h_cfg.get("ping_crit", 200)))
        else:
            self.warn_spin.setValue(int(h_cfg.get("fps_warn", 60)))
            self.crit_spin.setValue(int(h_cfg.get("fps_crit", 30)))
        self.warn_spin.blockSignals(False)
        self.crit_spin.blockSignals(False)

        self.hud_preview_card.configure_preview(
            self.hud_selected,
            t["accent"],
            self.current_fps,
            self.last_ping,
            self.last_cps,
            self.last_key,
            self.warn_spin.value(),
            self.crit_spin.value(),
            int(h_cfg.get("ping_warn", 100)),
            int(h_cfg.get("ping_crit", 200)),
        )

    def _sync_hud_overlay(self):
        if not hasattr(self, "hud_win"):
            return
        h = self.storage.config.get("hud", {})
        preset_name = self.storage.config.get("active_preset", "Default")
        p = self.storage.presets.get(preset_name, DEFAULT_PRESETS["Default"])
        t = THEMES.get(self.storage.config.get("theme", "Smoke"), THEMES["Smoke"])
        acc = t["accent"]
        items = []

        if h.get("show_fps"):
            fw = int(h.get("fps_warn", 60))
            fc = int(h.get("fps_crit", 30))
            col = "#ef4444" if self.current_fps < fc else ("#f59e0b" if self.current_fps < fw else "#f8fafc")
            items.append((f"⚡ {self.current_fps} FPS", col))
        if h.get("show_ping"):
            pw = int(h.get("ping_warn", 100))
            pc = int(h.get("ping_crit", 200))
            val = self.last_ping
            col = "#ef4444" if val > pc else ("#f59e0b" if val > pw else "#f8fafc")
            items.append((f"📶 {val} MS", col))
        if h.get("show_cps"):
            items.append((f"🖱 {self.last_cps} CPS", "#f8fafc"))
        if h.get("show_profile"):
            items.append((f"✦ {preset_name} ({p.get('mode', 'Toggle')})", acc))
        if h.get("show_roblox"):
            items.append(("● Roblox: Running" if is_roblox_running() else "○ Roblox: Standby", "#4ade80" if is_roblox_running() else "#94a3b8"))

        show_keys = bool(h.get("show_keys", False))
        self._refresh_hud_detail()
        self.hud_win.update_data(items, show_keys, self.last_key, self.last_cps, acc)

    def _page_mods(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(36, 22, 36, 22)
        l.setSpacing(10)
        l.addWidget(QLabel("Mods", styleSheet="font-size:20px;font-weight:700;color:#fff;background:transparent;"))
        md = self.storage.config.setdefault("mods", dict(DEFAULT_CONFIG["mods"]))

        sb_btn = IconFeatureBtn("Custom Skybox Texture", "cube", True, bool(md.get("custom_skybox", False)))
        sb_box = SubSettingsBox()
        sb_cmb = QComboBox()
        sb_cmb.addItems(SKYBOXES)
        sb_cmb.setCurrentText(str(md.get("skybox_name", "Default")))
        sb_cmb.setFixedWidth(150)

        self.sky_preview = SkyboxPreviewBox()
        self.sky_preview.set_state(sb_cmb.currentText(), sb_btn.isChecked())

        def sync_sb():
            md["custom_skybox"] = sb_btn.isChecked()
            md["skybox_name"] = sb_cmb.currentText()
            self.sky_preview.set_state(md["skybox_name"], md["custom_skybox"])
            self.storage.save_all()

        sb_btn.clicked.connect(lambda ch: sync_sb())
        sb_cmb.currentTextChanged.connect(lambda _: sync_sb())
        sb_box.add_row("Skybox Preset", "palette", sb_cmb)
        sb_box.lay.addWidget(self.sky_preview)
        l.addWidget(sb_btn)
        l.addWidget(sb_box)

        ch_btn = IconFeatureBtn("Custom Crosshair Overlay", "target", True, bool(md.get("custom_crosshair", False)))
        ch_box = SubSettingsBox()
        ch_cmb = QComboBox()
        ch_cmb.addItems(CROSSHAIRS)
        ch_cmb.setCurrentText(str(md.get("crosshair_name", "None")))
        ch_cmb.setFixedWidth(150)

        self.ch_preview = CrosshairPreviewBox()
        self.ch_preview.set_state(ch_cmb.currentText(), ch_btn.isChecked())

        def sync_ch():
            md["custom_crosshair"] = ch_btn.isChecked()
            md["crosshair_name"] = ch_cmb.currentText()
            self.ch_preview.set_state(md["crosshair_name"], md["custom_crosshair"])
            self.storage.save_all()

        ch_btn.clicked.connect(lambda ch: sync_ch())
        ch_cmb.currentTextChanged.connect(lambda _: sync_ch())
        ch_box.add_row("Crosshair Style", "target", ch_cmb)
        ch_box.lay.addWidget(self.ch_preview)
        l.addWidget(ch_btn)
        l.addWidget(ch_box)

        fp_btn = IconFeatureBtn("FPS Cap / Boost", "bolt", True, bool(md.get("fps_unlock", False)))
        fp_box = SubSettingsBox()
        fp_spin = QSpinBox()
        fp_spin.setRange(60, 1000)
        fp_spin.setSuffix(" FPS")
        fp_spin.setValue(int(md.get("fps_cap", 240)))
        fp_spin.setFixedWidth(110)

        def sync_fp():
            md["fps_unlock"] = fp_btn.isChecked()
            md["fps_cap"] = fp_spin.value()
            self.storage.save_all()

        fp_btn.clicked.connect(lambda ch: sync_fp())
        fp_spin.valueChanged.connect(lambda _: sync_fp())
        fp_box.add_row("Target Frame Rate", "gauge", fp_spin)
        l.addWidget(fp_btn)
        l.addWidget(fp_box)

        l.addStretch()
        return self._wrap_scroll(w)

    def _page_themes(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(36, 22, 36, 22)
        l.setSpacing(10)
        l.addWidget(QLabel("Themes", styleSheet="font-size:20px;font-weight:700;color:#fff;background:transparent;"))

        cur = self.storage.config.get("theme", "Smoke")
        self.theme_btns = {}
        for name, spec in THEMES.items():
            b = IconFeatureBtn(f"{name}  •  {spec['effect']}", "palette", True, name == cur)
            b.clicked.connect(lambda ch, n=name: self._set_theme(n))
            l.addWidget(b)
            self.theme_btns[name] = b
        l.addStretch()
        return self._wrap_scroll(w)

    def _page_settings(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(36, 22, 36, 22)
        l.setSpacing(10)
        l.addWidget(QLabel("Settings", styleSheet="font-size:20px;font-weight:700;color:#fff;background:transparent;"))

        st = self.storage.config.setdefault("settings", dict(DEFAULT_CONFIG["settings"]))

        rbx_only_btn = IconFeatureBtn("Only in Roblox", "target", True, bool(st.get("only_in_roblox", False)))
        def sync_only_rbx(checked):
            st["only_in_roblox"] = checked
            if checked and not is_roblox_running():
                self.clicker.set_clicking(False)
            self.storage.save_all()
        rbx_only_btn.clicked.connect(sync_only_rbx)
        l.addWidget(rbx_only_btn)

        win_start_btn = IconFeatureBtn("Start with Windows", "display", True, bool(st.get("start_with_windows", False)))
        def sync_start_win(checked):
            st["start_with_windows"] = checked
            set_start_with_windows(checked, str(Path(__file__).resolve()))
            self.storage.save_all()
        win_start_btn.clicked.connect(sync_start_win)
        l.addWidget(win_start_btn)

        sh_box = SubSettingsBox()
        sh_inp = QLineEdit(str(st.get("show_hide_key", "f8")).upper())
        sh_inp.setMaxLength(6)
        sh_inp.setFixedWidth(74)
        sh_inp.setAlignment(Qt.AlignCenter)

        def sync_sh_key():
            val = sh_inp.text().strip().lower()
            if val:
                st["show_hide_key"] = val
            self.storage.save_all()

        sh_inp.textChanged.connect(lambda _: sync_sh_key())
        sh_box.add_row("Show/Hide Key", "bolt", sh_inp)

        close_now_btn = QPushButton("Close Now (Save & Reopen on Key)")
        close_now_btn.setCheckable(False)
        close_now_btn.setCursor(Qt.PointingHandCursor)
        close_now_btn.clicked.connect(self._close_completely_and_save)
        sh_box.lay.addWidget(close_now_btn)
        l.addWidget(sh_box)

        l.addStretch()
        return self._wrap_scroll(w)

    def _go(self, idx: int):
        self.stack.setCurrentIndex(idx)
        for i, rb in enumerate(self.rail_btns):
            rb.setChecked(i == idx)
        self.storage.save_all()

    def _on_search(self, txt: str):
        q = txt.strip().lower()
        for k, idx in [
            ("home", 0), ("click", 1), ("cps", 1), ("hit", 1), ("macro", 2), ("sword", 2),
            ("item", 2), ("crossbow", 2), ("follow", 2), ("tweak", 3), ("fps", 3), ("uncap", 3),
            ("fso", 3), ("power", 3), ("roblox", 3), ("hud", 4), ("ping", 4), ("keystroke", 4),
            ("mod", 5), ("sky", 5), ("crosshair", 5), ("preview", 5), ("theme", 6), ("set", 7),
            ("only in roblox", 7), ("start with windows", 7), ("show/hide", 7),
        ]:
            if k in q:
                self._go(idx)
                break

    def _apply_rec_tweaks(self, checked: bool):
        tw = self.storage.config["tweaks"]
        tw["timer_res"] = checked
        tw["high_perf_plan"] = checked
        tw["roblox_boost"] = checked
        tw["disable_fso"] = checked
        set_timer_resolution(checked)
        set_high_perf_power_plan(checked)
        set_roblox_fso_flag(checked)
        boost_roblox_priority(str(tw.get("priority_level", "High")), checked, bool(tw.get("all_cores", True)))
        self.storage.save_all()

    def _test_ping(self, checked: bool):
        ms = measure_ping()
        self.last_ping = ms
        self.ping_out.setText(f"Ping to 1.1.1.1: {ms} ms")
        self._sync_hud_overlay()
        self.storage.save_all()

    def _toggle_tweak(self, key: str, checked: bool):
        self.storage.config["tweaks"][key] = checked
        if key == "timer_res":
            set_timer_resolution(checked)
        self.storage.save_all()

    def _set_theme(self, name: str):
        if name not in THEMES:
            return
        self.storage.config["theme"] = name
        for n, b in self.theme_btns.items():
            b.blockSignals(True)
            b.setChecked(n == name)
            b.blockSignals(False)
        self.storage.save_all()
        self._apply_theme()
        self._sync_hud_overlay()
        self.update()

    def _on_prof(self, name: str):
        self.storage.config["active_preset"] = name
        self.top_preset_badge.setText(name)
        p = self.storage.presets.get(name, DEFAULT_PRESETS["Default"])
        self.sl_cps.setValue(p["cps"])
        self.sl_cdc.setValue(p["cdc"])
        self.sl_ping.setValue(p["ping_comp"])
        self.sl_sm.setValue(p["smoothness"])
        self.chk_g.setChecked(p["anti_ghost"])
        self.chk_h.setChecked(p["hit_fix"])
        self.mode_cmb.setCurrentText(p.get("mode", "Toggle"))
        self.hk_inp.setText(p.get("hotkey", "r").upper())
        self._sync_hud_overlay()
        self.storage.save_all()

    def _sync_prof(self):
        name = self.storage.config.get("active_preset", "Default")
        self.top_preset_badge.setText(name)
        p = self.storage.presets.setdefault(name, dict(DEFAULT_PRESETS["Default"]))
        p["cps"] = self.sl_cps.slider.value()
        p["cdc"] = self.sl_cdc.slider.value()
        p["ping_comp"] = self.sl_ping.slider.value()
        p["smoothness"] = self.sl_sm.slider.value()
        p["anti_ghost"] = self.chk_g.isChecked()
        p["hit_fix"] = self.chk_h.isChecked()
        p["mode"] = self.mode_cmb.currentText()
        hk = self.hk_inp.text().strip().lower()
        if hk:
            p["hotkey"] = hk
        self._sync_hud_overlay()
        self.storage.save_all()

    def _on_clicker_state(self, active: bool):
        self.act_btn.blockSignals(True)
        self.act_btn.setChecked(active)
        self.act_btn.setText("Auto Clicker: ON" if active else "Auto Clicker: OFF")
        self.act_btn.blockSignals(False)

    def _apply_theme(self):
        t = THEMES.get(self.storage.config.get("theme", "Smoke"), THEMES["Smoke"])
        acc = t["accent"]
        fs = int(self.storage.config.get("font_size", 13))
        for card in self.home_cards:
            card.set_accent(acc)
        self.setStyleSheet(f"""
            QWidget {{ font-family: "Segoe UI", sans-serif; font-size: {fs}px; color: #e5e7eb; }}
            #TopBar {{ background-color: rgba(14, 16, 22, 225); border-bottom: 1px solid rgba(255,255,255,24); }}
            #LeftRail {{ background-color: rgba(11, 13, 18, 215); border-right: 1px solid rgba(255,255,255,22); }}
            #AccentBadge {{ background-color: rgba(255,255,255,14); border: 1px solid {acc}; border-radius: 6px; padding: 2px 8px; font-size: 11px; font-weight: 700; color: {acc}; }}
            #VerBox {{ background-color: rgba(20, 24, 34, 195); border: 1px solid {acc}; border-radius: 10px; }}
            #HomeCard {{ background-color: rgba(19, 23, 33, 185); border: 1px solid rgba(255,255,255,28); border-radius: 12px; }}
            #HomeCard:hover {{ border-color: {acc}; background-color: rgba(26, 32, 44, 210); }}
            #SubBox {{ background-color: rgba(17, 20, 29, 185); border: 1px solid rgba(255,255,255,26); border-radius: 10px; }}
            #PreviewBox {{ background-color: rgba(12, 15, 21, 215); border: 1px solid rgba(255,255,255,30); border-radius: 9px; }}
            #SearchBox {{ background-color: rgba(22, 25, 34, 225); border: 1px solid rgba(255,255,255,30); border-radius: 7px; padding: 4px 10px; color: #f1f5f9; }}
            #SearchBox:focus {{ border-color: {acc}; }}
            QPushButton {{ border-radius: 8px; padding: 6px 36px 6px 12px; font-weight: 600; text-align: left; }}
            QPushButton:checked {{ background-color: rgba(34, 197, 94, 66); border: 1px solid #22c55e; color: #dcfce7; }}
            QPushButton:!checked {{ background-color: rgba(239, 68, 68, 46); border: 1px solid #ef4444; color: #fecaca; }}
            QComboBox, QSpinBox, QLineEdit {{ background-color: rgba(20, 24, 33, 225); border: 1px solid rgba(255,255,255,30); border-radius: 6px; padding: 4px 8px; color: #f8fafc; }}
            QComboBox:hover, QSpinBox:hover, QLineEdit:hover {{ border-color: {acc}; }}
            QSlider::groove:horizontal {{ height: 6px; background: rgba(38, 42, 54, 220); border-radius: 3px; }}
            QSlider::sub-page:horizontal {{ background: {acc}; border-radius: 3px; }}
            QSlider::handle:horizontal {{ background: #ffffff; border: 1px solid {acc}; width: 14px; height: 14px; margin: -4px 0; border-radius: 7px; }}
            QCheckBox {{ spacing: 8px; color: #e2e8f0; }}
            QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid #ef4444; background: rgba(239,68,68,40); }}
            QCheckBox::indicator:checked {{ background: #22c55e; border-color: #22c55e; }}
        """)

    def _tick(self):
        dt = 0.012
        self.phase += dt
        self._fps_frames += 1
        now = time.perf_counter()
        if now - self._fps_last >= 1.0:
            self.current_fps = max(1, self._fps_frames)
            self._fps_frames = 0
            self._fps_last = now
            self._sync_hud_overlay()
        if hasattr(self, "sky_preview"):
            self.sky_preview.step_phase(dt)
        if hasattr(self, "ch_preview"):
            self.ch_preview.step_phase(dt)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = THEMES.get(self.storage.config.get("theme", "Smoke"), THEMES["Smoke"])
        r = QRectF(self.rect())
        w = r.width()
        h = r.height()
        eff = t.get("effect", "mist")

        base = QLinearGradient(r.topLeft(), r.bottomRight())
        base.setColorAt(0.0, QColor(t["bg1"]))
        base.setColorAt(1.0, QColor(t["bg2"]))
        p.fillRect(r, base)

        glow = QColor(t["glow"])
        acc = QColor(t["accent"])

        if eff == "mist":
            for idx, (rx, ry, rad_f, spd, a_alpha) in enumerate([
                (0.28, 0.35, 0.42, 0.7, 18),
                (0.72, 0.68, 0.48, -0.5, 15),
            ]):
                cx = w * (rx + math.sin(self.phase * spd + idx) * 0.08)
                cy = h * (ry + math.cos(self.phase * spd * 0.8 + idx) * 0.06)
                rg = QRadialGradient(QPointF(cx, cy), max(w, h) * rad_f)
                c0 = QColor(glow)
                c0.setAlpha(a_alpha)
                rg.setColorAt(0.0, c0)
                rg.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.fillRect(r, rg)

        elif eff == "waves":
            for band in range(3):
                path = QPainterPath()
                base_y = h * (0.28 + band * 0.22)
                path.moveTo(0, h)
                for x in range(0, int(w) + 24, 24):
                    y = base_y + math.sin(x * 0.006 + self.phase * (1.1 + band * 0.25) + band) * (22 + band * 6)
                    path.lineTo(x, y)
                path.lineTo(w, h)
                path.closeSubpath()
                wc = QColor(acc if band == 1 else glow)
                wc.setAlpha(15 - band * 3)
                p.fillPath(path, wc)

        elif eff == "grid_pulse":
            p.save()
            p.setPen(QPen(QColor(acc.red(), acc.green(), acc.blue(), 12), 1.0))
            step = 36
            for x in range(54, int(w), step):
                p.drawLine(x, 48, x, int(h))
            for y in range(48, int(h), step):
                p.drawLine(54, y, int(w), y)
            sweep_y = 48 + ((math.sin(self.phase * 0.7) + 1.0) * 0.5) * max(1.0, h - 48)
            sg = QLinearGradient(0, sweep_y - 45, 0, sweep_y + 45)
            sc = QColor(acc)
            sc.setAlpha(22)
            sg.setColorAt(0.0, QColor(0, 0, 0, 0))
            sg.setColorAt(0.5, sc)
            sg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.fillRect(QRectF(54, sweep_y - 45, max(0.0, w - 54), 90), sg)
            p.restore()

        elif eff == "vortex":
            center = QPointF(w * 0.58, h * 0.52)
            cg = QConicalGradient(center, math.degrees(self.phase * 0.45))
            c1 = QColor(glow)
            c1.setAlpha(16)
            c2 = QColor(acc)
            c2.setAlpha(12)
            cg.setColorAt(0.0, c1)
            cg.setColorAt(0.5, QColor(0, 0, 0, 0))
            cg.setColorAt(0.75, c2)
            cg.setColorAt(1.0, c1)
            p.fillRect(r, cg)

        elif eff == "embers":
            p.save()
            for idx, (bx, by, sz, spd, ph) in enumerate(self._embers):
                ey = ((by - self.phase * spd * 18) % 1.0) * h
                ex = (bx + math.sin(self.phase * 0.9 + ph) * 0.025) * w
                pulse = 0.55 + 0.45 * math.sin(self.phase * 2.0 + ph)
                ec = QColor(acc if idx % 2 == 0 else glow)
                ec.setAlpha(int(28 * pulse))
                rg = QRadialGradient(QPointF(ex, ey), sz * 4.0)
                rg.setColorAt(0.0, ec)
                rg.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.fillRect(QRectF(ex - sz * 4, ey - sz * 4, sz * 8, sz * 8), rg)
            p.restore()

        elif eff == "sheen":
            shift = math.sin(self.phase * 0.55) * w * 0.25
            lg = QLinearGradient(QPointF(w * 0.1 + shift, 0), QPointF(w * 0.9 + shift, h))
            sc = QColor(acc)
            sc.setAlpha(13)
            lg.setColorAt(0.0, QColor(0, 0, 0, 0))
            lg.setColorAt(0.5, sc)
            lg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.fillRect(r, lg)

        vig = QRadialGradient(QPointF(w * 0.5, h * 0.5), max(w, h) * 0.72)
        vig.setColorAt(0.0, QColor(0, 0, 0, 0))
        vig.setColorAt(1.0, QColor(0, 0, 0, 85))
        p.fillRect(r, vig)

    def closeEvent(self, event):
        self.storage.save_all()
        self.hud_win.close()
        self.autosave.stop()
        self.anim.stop()
        self.clicker.stop()
        self.hotkey.stop()
        event.accept()


if __name__ == "__main__":
    if IS_WINDOWS:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Solitude.AutoClicker.App")
    app = QApplication(sys.argv)
    w = SolitudeApp()
    w.show()
    sys.exit(app.exec())