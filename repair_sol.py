from pathlib import Path
import re

path = Path(r"C:\Users\ashra\Desktop\5ol_utility\sol_utility.py")
text = path.read_text(encoding="utf-8-sig").lstrip("\ufeff")
changes = []

if "QObject" not in text:
    new_text, n = re.subn(
        r"(from PySide6\.QtCore import\s*\()",
        r"\1\n    QObject,",
        text,
        count=1,
    )
    if n:
        text = new_text
        changes.append("added QObject import")

wheel_block = """class NoWheelEventFilter(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Wheel and isinstance(obj, (QSlider, QSpinBox)):
            return True
        return super().eventFilter(obj, event)"""

if "super().eventFilter(obj, event)" not in text:
    new_text, n = re.subn(
        r"class NoWheelEventFilter\(.*?\):\s+def eventFilter\(self, obj, event\):.*?(?=\n\nclass |\nVK_MAP)",
        wheel_block,
        text,
        count=1,
        flags=re.S,
    )
    if n:
        text = new_text
        changes.append("updated NoWheelEventFilter")

if "installEventFilter(self.wheel_filter)" not in text:
    new_text, n = re.subn(
        r"(self\.wheel_filter\s*=\s*NoWheelEventFilter\(self\))",
        r"\1\n        QApplication.instance().installEventFilter(self.wheel_filter)",
        text,
        count=1,
    )
    if n:
        text = new_text
        changes.append("installed wheel filter on QApplication")

if "QPushButton:checked {{" not in text:
    css_fix = """        QPushButton:checked {{
            background-color: rgba(34, 197, 94, 65);
            border: 1px solid #22c55e;
            color: #dcfce7;
            font-weight: 700;
        }}
        QPushButton:!checked {{
            background-color: rgba(239, 68, 68, 45);
            border: 1px solid #ef4444;
            color: #fecaca;
        }}
"""
    text = re.sub(r"\s*QPushButton:(?:!)?checked\s*\{[^{}]*\}\s*", "\n", text)
    new_text, n = re.subn(r"(\s*#AccentBtn\s*\{\{)", css_fix + r"\1", text, count=1)
    if n:
        text = new_text
        changes.append("added green/red checkable button styles")

if "autosave_timer" not in text:
    new_text, n = re.subn(
        r"(self\.anim_timer\.start\(24\))",
        r"\1\n        self.autosave_timer = QTimer(self)\n        self.autosave_timer.timeout.connect(self.storage.save_all)\n        self.autosave_timer.start(2000)",
        text,
        count=1,
    )
    if n:
        text = new_text
        changes.append("added autosave_timer")

compile(text, str(path), "exec")
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)

print("PATCHED_OK:", changes if changes else ["already up to date"])