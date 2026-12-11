import sys, json, threading, subprocess
from pathlib import Path
from pynput import keyboard
BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE, STATE_FILE, MAIN_SCRIPT = BASE_DIR / "config.json", BASE_DIR / "show_hide_state.json", BASE_DIR / "sol_utility.py"
def _get_python_exe() -> str:
    pyw = Path(sys.executable).resolve().parent / "pythonw.exe"
    return str(pyw) if pyw.exists() else sys.executable
def get_show_hide_key() -> str:
    try:
        if CONFIG_FILE.exists():
            k = str(json.loads(CONFIG_FILE.read_text(encoding="utf-8")).get("settings", {}).get("show_hide_key", "f8")).strip().lower()
            if k: return k
    except Exception: pass
    return "f8"
def is_closed() -> bool:
    try: return bool(json.loads(STATE_FILE.read_text(encoding="utf-8")).get("closed", False)) if STATE_FILE.exists() else False
    except Exception: return False
def set_closed(val: bool):
    try: STATE_FILE.write_text(json.dumps({"closed": bool(val)}, separators=(",", ":")), encoding="utf-8")
    except Exception: pass
def norm_key(key) -> str:
    if hasattr(key, "char") and key.char: return key.char.lower()
    name = getattr(key, "name", None)
    return str(name).lower() if name else ""
def _launch_main():
    set_closed(False)
    subprocess.Popen([_get_python_exe(), "-u", str(MAIN_SCRIPT)], cwd=str(BASE_DIR), creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
def main():
    held, stop_event = set(), threading.Event()
    def on_press(key):
        k = norm_key(key)
        if not k or k in held: return
        held.add(k)
        if k == get_show_hide_key() and is_closed(): threading.Thread(target=_launch_main, daemon=True).start()
    def on_release(key): held.discard(norm_key(key))
    listener = keyboard.Listener(on_press=on_press, on_release=on_release); listener.start()
    try: stop_event.wait()
    finally: listener.stop()
if __name__ == "__main__": main()
