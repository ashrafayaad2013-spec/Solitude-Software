import sys

import ctypes
from pathlib import Path
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from config_manager import ConfigManager
from main_window import EloExternalWindow


def build_stylesheet(theme: str, accent: str, font_px: int) -> str:
    main_bg = "#0D0D0D"
    if "Slate" in theme:
        main_bg = "#101214"
    elif "Void" in theme:
        main_bg = "#080808"

    sec_bg = "#121212"
    panel_bg = "#181818"
    primary_txt = "#FFFFFF"
    secondary_txt = "#888888"
    border_col = "#252525"
    acc = accent or "#FFFFFF"

    return f"""
    QWidget#RootBg {{
        background-color: {main_bg};
        color: {primary_txt};
        font-family: "Segoe UI", "Inter", sans-serif;
        font-size: {font_px}px;
    }}
    QFrame#TopBar {{
        background-color: {sec_bg};
        border-bottom: 1px solid {border_col};
    }}
    QLabel#BrandDot {{
        color: {acc};
        font-size: 11px;
    }}
    QLabel#BrandTitle {{
        color: {primary_txt};
        font-weight: 700;
        letter-spacing: 1px;
        font-size: {font_px + 1}px;
    }}
    QLabel#StatusBadge {{
        background-color: {panel_bg};
        color: {secondary_txt};
        border: 1px solid {border_col};
        border-radius: 4px;
        padding: 2px 7px;
        font-size: 10px;
        font-weight: 600;
    }}
    QLabel#MutedUpper, QLabel#SectionCap {{
        color: {secondary_txt};
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.8px;
    }}
    QLineEdit#SearchBox {{
        background-color: {panel_bg};
        color: {primary_txt};
        border: 1px solid {border_col};
        border-radius: 5px;
        padding: 4px 10px;
        font-size: {max(11, font_px - 1)}px;
    }}
    QLineEdit#SearchBox:focus {{
        border-color: {acc};
    }}
    QListWidget#SearchPopup {{
        background-color: {panel_bg};
        color: {primary_txt};
        border-bottom: 1px solid {border_col};
        outline: none;
    }}
    QListWidget#SearchPopup::item {{
        padding: 6px 14px;
    }}
    QListWidget#SearchPopup::item:hover {{
        background-color: #222222;
    }}
    QComboBox {{
        background-color: {panel_bg};
        color: {primary_txt};
        border: 1px solid {border_col};
        border-radius: 5px;
        padding: 4px 8px;
        font-size: {max(11, font_px - 1)}px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {panel_bg};
        color: {primary_txt};
        border: 1px solid {border_col};
        selection-background-color: #2A2A2A;
    }}
    QPushButton#PrimaryActionBtn {{
        background-color: {acc};
        color: #0D0D0D;
        border: none;
        border-radius: 5px;
        padding: 5px 12px;
        font-weight: 600;
        font-size: {max(11, font_px - 1)}px;
    }}
    QPushButton#PrimaryActionBtn:hover {{
        background-color: #E5E5E5;
    }}
    QPushButton#SecondaryButton {{
        background-color: {sec_bg};
        color: {primary_txt};
        border: 1px solid {border_col};
        border-radius: 5px;
        padding: 5px 11px;
        font-size: {max(11, font_px - 1)}px;
    }}
    QPushButton#SecondaryButton:hover {{
        background-color: #222222;
    }}
    QPushButton#DangerButton {{
        background-color: #241414;
        color: #FF7A7A;
        border: 1px solid #4A2323;
        border-radius: 5px;
        padding: 5px 11px;
        font-size: {max(11, font_px - 1)}px;
    }}
    QPushButton#IconActionBtn {{
        background-color: {panel_bg};
        color: {primary_txt};
        border: 1px solid {border_col};
        border-radius: 5px;
        font-weight: 700;
    }}
    QFrame#LeftSidebar {{
        background-color: {sec_bg};
    }}
    QPushButton#CategoryBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
        text-align: left;
    }}
    QPushButton#CategoryBtn:hover {{
        background-color: {panel_bg};
    }}
    QPushButton#CategoryBtn[active="true"] {{
        background-color: {panel_bg};
        border: 1px solid {border_col};
    }}
    QLabel#CatIcon {{
        color: {secondary_txt};
        font-size: 13px;
    }}
    QLabel#CatLabel {{
        color: {primary_txt};
        font-weight: 500;
    }}
    QLabel#CatCount {{
        color: {secondary_txt};
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#SidebarFooter {{
        color: {secondary_txt};
        font-size: 11px;
        padding: 4px 8px;
    }}
    QFrame#VDivider {{
        background-color: {border_col};
    }}
    QFrame#MiddlePanel, QWidget#MiddlePanel {{
        background-color: {main_bg};
    }}
    QFrame#RightPanel, QWidget#RightPanel {{
        background-color: {main_bg};
    }}
    QLabel#PanelHeader {{
        background-color: {sec_bg};
        color: {secondary_txt};
        border-bottom: 1px solid {border_col};
        padding: 10px 14px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.8px;
    }}
    QFrame#GroupCard, QFrame#ConfigCard {{
        background-color: {panel_bg};
        border: 1px solid {border_col};
        border-radius: 7px;
    }}
    QLabel#GroupTitle {{
        color: {secondary_txt};
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.7px;
        padding-bottom: 2px;
    }}
    QFrame#ModuleRow {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 5px;
    }}
    QFrame#ModuleRow:hover {{
        background-color: #1F1F1F;
    }}
    QFrame#ModuleRow[selected="true"] {{
        background-color: #222222;
        border: 1px solid #323232;
    }}
    QLabel#ModuleRowTitle {{
        color: {primary_txt};
        font-weight: 600;
        font-size: {font_px}px;
    }}
    QLabel#ModuleRowSub {{
        color: {secondary_txt};
        font-size: 11px;
    }}
    QLabel#ConfigTitle {{
        color: {primary_txt};
        font-size: {font_px + 3}px;
        font-weight: 700;
    }}
    QLabel#SettingLabel {{
        color: {primary_txt};
        font-size: {max(11, font_px - 1)}px;
    }}
    QLabel#ValueReadout {{
        color: {secondary_txt};
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#MutedText {{
        color: {secondary_txt};
        font-size: {max(11, font_px - 1)}px;
    }}
    QSlider::groove:horizontal {{
        height: 4px;
        background: #2B2B2B;
        border-radius: 2px;
    }}
    QSlider::sub-page:horizontal {{
        background: {acc};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: {primary_txt};
        width: 12px;
        height: 12px;
        margin: -4px 0;
        border-radius: 6px;
    }}
    QScrollArea#CleanScroll {{
        background-color: transparent;
    }}
    """


def main() -> int:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EloExternal.BedWars.Client")
        except Exception:
            pass
    app = QApplication(sys.argv)
    config = ConfigManager()
    window = EloExternalWindow(config)
    _logo = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "logo.png"
    if _logo.exists():
        app.setWindowIcon(QIcon(str(_logo)))
        window.setWindowIcon(QIcon(str(_logo)))

    def apply_theme() -> None:
        ui = config.ui_settings
        app.setStyleSheet(
            build_stylesheet(
                str(ui.get("theme", "Obsidian Dark (#0D0D0D)")),
                str(ui.get("accent_color", "#FFFFFF")),
                int(ui.get("font_size", 13)),
            )
        )

    window.apply_theme_callback = apply_theme  # type: ignore[attr-defined]
    apply_theme()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())



