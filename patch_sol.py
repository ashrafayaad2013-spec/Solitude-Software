from pathlib import Path
import re

target = Path(r"C:\Users\ashra\Desktop\5ol_utility\sol_utility.py")
code = target.read_text(encoding="utf-8")

if "QObject" not in code:
    code = code.replace("from PySide6.QtCore import (", "from PySide6.QtCore import (\n    QObject,", 1)

no_wheel_class = '''class NoWheelEventFilter(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Wheel and isinstance(obj, (QSlider, QSpinBox)):
            return True
        return super().eventFilter(obj, event)
'''

code = re.sub(
    r"class NoWheelEventFilter\(.*?\):\s+def eventFilter\(self, obj, event\):.*?(?=\n\n|\nVK_MAP)",
    no_wheel_class.strip(),
    code,
    flags=re.S,
)

if "installEventFilter" not in code:
    code = code.replace(
        "self.wheel_filter = NoWheelEventFilter(self)",
        "self.wheel_filter = NoWheelEventFilter(self)\n        QApplication.instance().installEventFilter(self.wheel_filter)",
        1,
    )

if "QPushButton:checked" not in code:
    btn_css = '''
    QPushButton:checked {
        background-color: rgba(34, 197, 94, 65);
        border: 1px solid #22c55e;
        color: #dcfce7;
        font-weight: 700;
    }
    QPushButton:!checked {
        background-color: rgba(239, 68, 68, 45);
        border: 1px solid #ef4444;
        color: #fecaca;
    }
    '''
    code = code.replace("#AccentBtn {", btn_css.strip() + "\n        #AccentBtn {", 1)

if "self.autosave_timer" not in code:
    code = code.replace(
        "self.anim_timer.start(24)",
        "self.anim_timer.start(24)\n        self.autosave_timer = QTimer(self)\n        self.autosave_timer.timeout.connect(self.storage.save_all)\n        self.autosave_timer.start(2500)",
        1,
    )

target.write_text(code, encoding="utf-8")
print("UPDATED_SOL_UTILITY_SUCCESS")
