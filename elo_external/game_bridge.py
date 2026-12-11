import ctypes
from typing import Tuple

user32 = ctypes.windll.user32

def get_roblox_status() -> Tuple[bool, str]:
    hwnd = user32.FindWindowW(None, "Roblox")
    if not hwnd:
        return False, "NO ROBLOX"
    fg = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, buf, 256)
    title = buf.value or "Roblox"
    active = (fg == hwnd)
    return True, ("BEDWARS / ACTIVE" if active else f"{title} (BG)")
