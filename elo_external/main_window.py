import sys
from collections import defaultdict
from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt, QTimer
from pathlib import Path
from PySide6.QtGui import QIcon, QKeySequence, QPainter, QPainterPath, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from config_manager import ConfigManager
from module_engine import ModuleEngine
from game_bridge import get_roblox_status
from module_registry import (
    CATEGORIES,
    get_category_counts,
    get_modules_by_category,
)
from widgets import (
    ActionSettingRow,
    ColorPickerRow,
    DropdownSettingRow,
    PillToggle,
    SliderSettingRow,
    ToggleSettingRow,
)


CATEGORY_GLYPHS: Dict[str, str] = {
    "visuals": "◈",
    "combat": "⌖",
    "world": "◎",
    "utilities": "⚙",
    "client": "▣",
    "settings": "☰",
}


class EloExternalWindow(QMainWindow):
    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config = config
        self.setWindowTitle("Elo External — BedWars Client")
        self.resize(1180, 740)
        self.setMinimumSize(940, 600)

        self._current_category: str = "visuals"
        self._selected_module_id: Optional[str] = "arrows"
        self._category_buttons: Dict[str, QPushButton] = {}
        self._category_count_labels: Dict[str, QLabel] = {}
        self._module_toggles: Dict[str, PillToggle] = {}
        self._module_rows: Dict[str, QFrame] = {}

        self._build_ui()
        self._bind_shortcuts()
        self._engine = ModuleEngine()
        self._engine_timer = QTimer(self)
        self._engine_timer.setInterval(20)
        self._engine_timer.timeout.connect(self._poll_engine)
        self._engine_timer.start()
        self._game_timer = QTimer(self)
        self._game_timer.timeout.connect(self._poll_game_state)
        self._game_timer.start(1000)
        self.refresh_all()

    def _bind_shortcuts(self) -> None:
        search_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        search_shortcut.activated.connect(self._focus_search)

    def _focus_search(self) -> None:
        self.search_input.setFocus()
        self.search_input.selectAll()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootBg")
        self.setCentralWidget(root)

        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ---------------- TOP BAR ----------------
        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_bar.setFixedHeight(48)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(14, 0, 14, 0)
        top_layout.setSpacing(10)

        logo_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "logo.png"
        brand_dot = QLabel()
        brand_dot.setFixedSize(28, 28)
        if logo_path.exists():
            src = QPixmap(str(logo_path)).scaled(28, 28, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            circ = QPixmap(28, 28)
            circ.fill(Qt.GlobalColor.transparent)
            p = QPainter(circ)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            clip = QPainterPath()
            clip.addEllipse(0, 0, 28, 28)
            p.setClipPath(clip)
            p.drawPixmap(0, 0, src)
            p.end()
            brand_dot.setPixmap(circ)
            self.setWindowIcon(QIcon(circ))
        else:
            brand_dot.setText("●")
            brand_dot.setObjectName("BrandDot")
        top_layout.addWidget(brand_dot)

        brand_lbl = QLabel("ELO EXTERNAL")
        brand_lbl.setObjectName("BrandTitle")
        top_layout.addWidget(brand_lbl)

        self.status_badge = QLabel("READY")
        self.status_badge.setObjectName("StatusBadge")
        top_layout.addWidget(self.status_badge)

        top_layout.addSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchBox")
        self.search_input.setPlaceholderText("Search modules & settings... (Ctrl + K)")
        self.search_input.setFixedWidth(280)
        self.search_input.textChanged.connect(self._on_search_changed)
        top_layout.addWidget(self.search_input)

        top_layout.addStretch(1)

        prof_lbl = QLabel("PROFILE")
        prof_lbl.setObjectName("MutedUpper")
        top_layout.addWidget(prof_lbl)

        self.profile_combo = QComboBox()
        self.profile_combo.setObjectName("ProfileCombo")
        self.profile_combo.setFixedWidth(155)
        self.profile_combo.currentTextChanged.connect(self._on_profile_selected)
        top_layout.addWidget(self.profile_combo)

        self.new_profile_btn = QPushButton("+")
        self.new_profile_btn.setObjectName("IconActionBtn")
        self.new_profile_btn.setToolTip("Create new profile")
        self.new_profile_btn.setFixedSize(28, 28)
        self.new_profile_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_profile_btn.clicked.connect(self._on_new_profile)
        top_layout.addWidget(self.new_profile_btn)

        self.save_profile_btn = QPushButton("Save to Profile")
        self.save_profile_btn.setObjectName("PrimaryActionBtn")
        self.save_profile_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_profile_btn.clicked.connect(self._on_save_profile)
        top_layout.addWidget(self.save_profile_btn)

        root_layout.addWidget(top_bar)

        self.search_results_list = QListWidget()
        self.search_results_list.setObjectName("SearchPopup")
        self.search_results_list.setMaximumHeight(190)
        self.search_results_list.hide()
        self.search_results_list.itemClicked.connect(self._on_search_result_clicked)
        root_layout.addWidget(self.search_results_list)

        # ---------------- THREE-COLUMN BODY ----------------
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("LeftSidebar")
        sidebar.setFixedWidth(205)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(8, 12, 8, 12)
        sidebar_layout.setSpacing(4)

        cat_header = QLabel("CATEGORIES")
        cat_header.setObjectName("SectionCap")
        sidebar_layout.addWidget(cat_header)
        sidebar_layout.addSpacing(4)

        for cat in CATEGORIES:
            cid = cat["id"]
            btn = QPushButton()
            btn.setObjectName("CategoryBtn")
            btn.setFixedHeight(36)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, c=cid: self.select_category(c))

            row = QHBoxLayout(btn)
            row.setContentsMargins(10, 0, 10, 0)
            row.setSpacing(8)

            icon_lbl = QLabel(CATEGORY_GLYPHS.get(cid, "•"))
            icon_lbl.setObjectName("CatIcon")
            row.addWidget(icon_lbl)

            name_lbl = QLabel(cat["label"])
            name_lbl.setObjectName("CatLabel")
            row.addWidget(name_lbl)
            row.addStretch(1)

            count_lbl = QLabel("0")
            count_lbl.setObjectName("CatCount")
            row.addWidget(count_lbl)

            sidebar_layout.addWidget(btn)
            self._category_buttons[cid] = btn
            self._category_count_labels[cid] = count_lbl

        sidebar_layout.addStretch(1)

        footer_info = QLabel("v1.0.0 · Local Config")
        footer_info.setObjectName("SidebarFooter")
        sidebar_layout.addWidget(footer_info)

        body_layout.addWidget(sidebar)
        body_layout.addWidget(self._v_divider())

        middle_panel = QFrame()
        middle_panel.setObjectName("MiddlePanel")
        middle_panel.setFixedWidth(275)
        middle_outer = QVBoxLayout(middle_panel)
        middle_outer.setContentsMargins(0, 0, 0, 0)
        middle_outer.setSpacing(0)

        self.middle_header = QLabel("VISUALS")
        self.middle_header.setObjectName("PanelHeader")
        middle_outer.addWidget(self.middle_header)

        self.middle_scroll = QScrollArea()
        self.middle_scroll.setWidgetResizable(True)
        self.middle_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.middle_scroll.setObjectName("CleanScroll")

        self.middle_container = QWidget()
        self.middle_container.setObjectName("MiddlePanel")
        self.middle_layout = QVBoxLayout(self.middle_container)
        self.middle_layout.setContentsMargins(10, 10, 10, 12)
        self.middle_layout.setSpacing(10)

        self.middle_scroll.setWidget(self.middle_container)
        middle_outer.addWidget(self.middle_scroll)

        body_layout.addWidget(middle_panel)
        body_layout.addWidget(self._v_divider())

        right_panel = QFrame()
        right_panel.setObjectName("RightPanel")
        right_outer = QVBoxLayout(right_panel)
        right_outer.setContentsMargins(0, 0, 0, 0)
        right_outer.setSpacing(0)

        self.right_header = QLabel("CONFIGURATION")
        self.right_header.setObjectName("PanelHeader")
        right_outer.addWidget(self.right_header)

        self.right_scroll = QScrollArea()
        self.right_scroll.setWidgetResizable(True)
        self.right_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.right_scroll.setObjectName("CleanScroll")

        self.right_container = QWidget()
        self.right_container.setObjectName("RightPanel")
        self.right_layout = QVBoxLayout(self.right_container)
        self.right_layout.setContentsMargins(18, 16, 18, 20)
        self.right_layout.setSpacing(10)

        self.right_scroll.setWidget(self.right_container)
        right_outer.addWidget(self.right_scroll)

        body_layout.addWidget(right_panel, stretch=1)

        root_layout.addWidget(body, stretch=1)

    @staticmethod
    def _v_divider() -> QFrame:
        line = QFrame()
        line.setObjectName("VDivider")
        line.setFrameShape(QFrame.Shape.VLine)
        line.setFixedWidth(1)
        return line

    def _flash_status(self, text: str, duration_ms: int = 1800) -> None:
        self.status_badge.setText(text.upper())
        QTimer.singleShot(duration_ms, lambda: self.status_badge.setText("READY"))

    def refresh_all(self) -> None:
        self._sync_profiles_combo()
        self._update_category_counts()
        self._highlight_active_category()
        self._rebuild_middle_panel()
        self._rebuild_right_panel()

    def _sync_profiles_combo(self) -> None:
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        names = list(self.config.profiles.keys())
        self.profile_combo.addItems(names)
        idx = self.profile_combo.findText(self.config.active_profile_name)
        if idx >= 0:
            self.profile_combo.setCurrentIndex(idx)
        self.profile_combo.blockSignals(False)

    def _update_category_counts(self) -> None:
        counts = get_category_counts()
        for cid, lbl in self._category_count_labels.items():
            lbl.setText(str(counts.get(cid, 0)))

    def _highlight_active_category(self) -> None:
        for cid, btn in self._category_buttons.items():
            active = cid == self._current_category
            btn.setProperty("active", "true" if active else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def select_category(self, category_id: str) -> None:
        self._current_category = category_id
        self._highlight_active_category()

        if category_id == "settings":
            self._selected_module_id = "ui_interface"
        else:
            mods = get_modules_by_category(category_id)
            if mods and self._selected_module_id not in [m["id"] for m in mods]:
                self._selected_module_id = mods[0]["id"]
            elif not mods:
                self._selected_module_id = None

        self._rebuild_middle_panel()
        self._rebuild_right_panel()

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _rebuild_middle_panel(self) -> None:
        self._clear_layout(self.middle_layout)
        self._module_toggles.clear()
        self._module_rows.clear()

        cat_label = next(
            (c["label"].upper() for c in CATEGORIES if c["id"] == self._current_category),
            "MODULES",
        )
        self.middle_header.setText(cat_label)

        if self._current_category == "settings":
            sections = [
                ("ui_interface", "Interface & Theme", "Theme, accent, scale, speed, font"),
                ("ui_profiles", "Profiles & I/O", "Import, export, and manage profiles"),
                ("ui_reset", "Reset Defaults", "Restore default settings"),
                ("ui_about", "Application Info", "Build & environment details"),
            ]
            card = QFrame()
            card.setObjectName("GroupCard")
            c_layout = QVBoxLayout(card)
            c_layout.setContentsMargins(8, 8, 8, 8)
            c_layout.setSpacing(4)

            grp_title = QLabel("CLIENT SETTINGS")
            grp_title.setObjectName("GroupTitle")
            c_layout.addWidget(grp_title)

            for sec_id, title, sub in sections:
                row = self._make_nav_item(sec_id, title, sub, show_switch=False)
                c_layout.addWidget(row)

            self.middle_layout.addWidget(card)
            self.middle_layout.addStretch(1)
            return

        modules = get_modules_by_category(self._current_category)
        grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        group_order: List[str] = []
        for m in modules:
            g = m["group"]
            if g not in grouped:
                group_order.append(g)
            grouped[g].append(m)

        anim_ms = int(self.config.ui_settings.get("animation_speed", 180))

        for g_name in group_order:
            card = QFrame()
            card.setObjectName("GroupCard")
            c_layout = QVBoxLayout(card)
            c_layout.setContentsMargins(8, 8, 8, 8)
            c_layout.setSpacing(4)

            grp_lbl = QLabel(g_name.upper())
            grp_lbl.setObjectName("GroupTitle")
            c_layout.addWidget(grp_lbl)

            for mod in grouped[g_name]:
                mid = mod["id"]
                mod_state = self.config.get_module(mid)
                row = self._make_nav_item(
                    mid,
                    mod["name"],
                    mod["subtitle"],
                    show_switch=True,
                    checked=bool(mod_state.get("enabled", False)),
                    anim_ms=anim_ms,
                )
                c_layout.addWidget(row)

            self.middle_layout.addWidget(card)

        self.middle_layout.addStretch(1)

    def _make_nav_item(
        self,
        item_id: str,
        title: str,
        subtitle: str,
        show_switch: bool,
        checked: bool = False,
        anim_ms: int = 160,
    ) -> QFrame:
        selected = item_id == self._selected_module_id
        row = QFrame()
        row.setObjectName("ModuleRow")
        row.setProperty("selected", "true" if selected else "false")
        row.setCursor(Qt.CursorShape.PointingHandCursor)

        h = QHBoxLayout(row)
        h.setContentsMargins(8, 6, 8, 6)
        h.setSpacing(8)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)

        title_lbl = QLabel(title)
        title_lbl.setObjectName("ModuleRowTitle")
        text_col.addWidget(title_lbl)

        sub_lbl = QLabel(subtitle)
        sub_lbl.setObjectName("ModuleRowSub")
        text_col.addWidget(sub_lbl)

        h.addLayout(text_col, stretch=1)

        if show_switch:
            toggle = PillToggle(checked=checked, duration_ms=anim_ms)
            toggle.toggled.connect(
                lambda state, m_id=item_id: self._on_module_toggled(m_id, state)
            )
            h.addWidget(toggle)
            self._module_toggles[item_id] = toggle

        row.mousePressEvent = lambda event, i_id=item_id: self._on_module_row_clicked(
            event, i_id
        )
        self._module_rows[item_id] = row
        return row

    def _on_module_row_clicked(self, event, item_id: str) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._selected_module_id = item_id
            for mid, frame in self._module_rows.items():
                frame.setProperty("selected", "true" if mid == item_id else "false")
                frame.style().unpolish(frame)
                frame.style().polish(frame)
            self._rebuild_right_panel()

    def _on_module_toggled(self, module_id: str, enabled: bool) -> None:
        self.config.set_module_value(module_id, "enabled", enabled)
        self.config.save_all()
        self._flash_status("Saved")

    def _rebuild_right_panel(self) -> None:
        self._clear_layout(self.right_layout)

        if self._current_category == "settings":
            self._build_settings_panel()
            return

        mod_lookup = {
            m["id"]: m for m in get_modules_by_category(self._current_category)
        }
        mod = mod_lookup.get(self._selected_module_id or "")
        if not mod:
            empty = QLabel("Select a module on the left to inspect its settings.")
            empty.setObjectName("MutedText")
            self.right_layout.addWidget(empty)
            self.right_layout.addStretch(1)
            return

        self.right_header.setText(f"{mod['name'].upper()} CONFIGURATION")
        mod_state = self.config.get_module(mod["id"])
        anim_ms = int(self.config.ui_settings.get("animation_speed", 180))

        top_card = QFrame()
        top_card.setObjectName("ConfigCard")
        t_lay = QHBoxLayout(top_card)
        t_lay.setContentsMargins(14, 12, 14, 12)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)
        t_lbl = QLabel(mod["name"])
        t_lbl.setObjectName("ConfigTitle")
        info_col.addWidget(t_lbl)

        s_lbl = QLabel(mod["subtitle"])
        s_lbl.setObjectName("MutedText")
        info_col.addWidget(s_lbl)
        t_lay.addLayout(info_col, stretch=1)

        master_toggle = PillToggle(
            checked=bool(mod_state.get("enabled", False)), duration_ms=anim_ms
        )
        master_toggle.toggled.connect(
            lambda val, m_id=mod["id"]: self._on_master_toggle(m_id, val)
        )
        t_lay.addWidget(master_toggle)
        self.right_layout.addWidget(top_card)

        settings_card = QFrame()
        settings_card.setObjectName("ConfigCard")
        s_lay = QVBoxLayout(settings_card)
        s_lay.setContentsMargins(14, 12, 14, 12)
        s_lay.setSpacing(8)

        sec_lbl = QLabel("PARAMETERS")
        sec_lbl.setObjectName("GroupTitle")
        s_lay.addWidget(sec_lbl)

        for setting in mod["settings"]:
            stype = setting["type"]
            key = setting["key"]
            label = setting["label"]
            val = mod_state.get(key)

            if stype == "toggle":
                row = ToggleSettingRow(label, bool(val), anim_ms=anim_ms)
                row.toggled.connect(
                    lambda v, m_id=mod["id"], k=key: self._on_setting_changed(m_id, k, v)
                )
                s_lay.addWidget(row)
            elif stype == "color":
                row = ColorPickerRow(label, str(val or "#FFFFFF"))
                row.colorChanged.connect(
                    lambda v, m_id=mod["id"], k=key: self._on_setting_changed(m_id, k, v)
                )
                s_lay.addWidget(row)
            elif stype == "slider":
                row = SliderSettingRow(
                    label,
                    int(val if val is not None else setting.get("min", 0)),
                    min_val=int(setting.get("min", 0)),
                    max_val=int(setting.get("max", 100)),
                    unit=str(setting.get("unit", "")),
                )
                row.valueChanged.connect(
                    lambda v, m_id=mod["id"], k=key: self._on_setting_changed(m_id, k, v)
                )
                s_lay.addWidget(row)
            elif stype == "dropdown":
                opts = list(setting.get("options", []))
                current = str(val if val is not None else (opts[0] if opts else ""))
                row = DropdownSettingRow(label, opts, current)
                row.optionChanged.connect(
                    lambda v, m_id=mod["id"], k=key: self._on_setting_changed(m_id, k, v)
                )
                s_lay.addWidget(row)
            elif stype == "action_button":
                row = ActionSettingRow(label, str(setting.get("button_text", "Run")))
                row.triggered.connect(
                    lambda m_id=mod["id"], k=key: self._on_module_action(m_id, k)
                )
                s_lay.addWidget(row)

        self.right_layout.addWidget(settings_card)
        self.right_layout.addStretch(1)

    def _on_master_toggle(self, module_id: str, enabled: bool) -> None:
        self.config.set_module_value(module_id, "enabled", enabled)
        if module_id in self._module_toggles:
            self._module_toggles[module_id].setChecked(enabled, animate=False)
        self.config.save_all()
        self._flash_status("Saved")

    def _on_setting_changed(self, module_id: str, key: str, value: Any) -> None:
        self.config.set_module_value(module_id, key, value)
        self.config.save_all()
        self._flash_status("Saved")

    def _on_module_action(self, module_id: str, key: str) -> None:
        if module_id == "no_textures" and key == "restore_default_btn":
            self.config.set_module_value("no_textures", "texture_visibility", "Default Textures")
            self.config.set_module_value("no_textures", "enabled", False)
            self.config.save_all()
            self._rebuild_middle_panel()
            self._rebuild_right_panel()
            self._flash_status("Textures Restored")
        elif module_id == "blurry_textures" and key == "preview_btn":
            intensity = self.config.get_module("blurry_textures").get("blur_intensity", 35)
            QMessageBox.information(
                self,
                "Blurry Textures Preview",
                f"Local blur swatch preview active at {intensity}% intensity.",
            )

    def _build_settings_panel(self) -> None:
        self.right_header.setText("CLIENT SETTINGS")
        ui = self.config.ui_settings

        ui_card = QFrame()
        ui_card.setObjectName("ConfigCard")
        u_lay = QVBoxLayout(ui_card)
        u_lay.setContentsMargins(14, 12, 14, 12)
        u_lay.setSpacing(8)

        u_title = QLabel("INTERFACE CUSTOMIZATION")
        u_title.setObjectName("GroupTitle")
        u_lay.addWidget(u_title)

        theme_row = DropdownSettingRow(
            "Theme Selection",
            ["Obsidian Dark (#0D0D0D)", "Midnight Slate (#101214)", "Pure Void (#080808)"],
            str(ui.get("theme", "Obsidian Dark (#0D0D0D)")),
        )
        theme_row.optionChanged.connect(lambda v: self._update_ui_setting("theme", v))
        u_lay.addWidget(theme_row)

        accent_row = ColorPickerRow("Accent Color", str(ui.get("accent_color", "#FFFFFF")))
        accent_row.colorChanged.connect(lambda v: self._update_ui_setting("accent_color", v))
        u_lay.addWidget(accent_row)

        scale_row = SliderSettingRow(
            "UI Scale", int(ui.get("ui_scale", 100)), min_val=85, max_val=125, unit="%"
        )
        scale_row.valueChanged.connect(lambda v: self._update_ui_setting("ui_scale", v))
        u_lay.addWidget(scale_row)

        anim_row = SliderSettingRow(
            "Animation Speed",
            int(ui.get("animation_speed", 180)),
            min_val=60,
            max_val=400,
            unit=" ms",
        )
        anim_row.valueChanged.connect(
            lambda v: self._update_ui_setting("animation_speed", v)
        )
        u_lay.addWidget(anim_row)

        font_row = SliderSettingRow(
            "Font Size", int(ui.get("font_size", 13)), min_val=11, max_val=17, unit=" px"
        )
        font_row.valueChanged.connect(lambda v: self._update_ui_setting("font_size", v))
        u_lay.addWidget(font_row)

        self.right_layout.addWidget(ui_card)

        io_card = QFrame()
        io_card.setObjectName("ConfigCard")
        io_lay = QVBoxLayout(io_card)
        io_lay.setContentsMargins(14, 12, 14, 12)
        io_lay.setSpacing(8)

        io_title = QLabel("PROFILE MANAGEMENT & IMPORT / EXPORT")
        io_title.setObjectName("GroupTitle")
        io_lay.addWidget(io_title)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        create_btn = QPushButton("New Profile")
        create_btn.setObjectName("SecondaryButton")
        create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        create_btn.clicked.connect(self._on_new_profile)
        btn_row.addWidget(create_btn)

        import_btn = QPushButton("Import JSON")
        import_btn.setObjectName("SecondaryButton")
        import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        import_btn.clicked.connect(self._on_import_json)
        btn_row.addWidget(import_btn)

        export_btn = QPushButton("Export JSON")
        export_btn.setObjectName("SecondaryButton")
        export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        export_btn.clicked.connect(self._on_export_json)
        btn_row.addWidget(export_btn)

        btn_row.addStretch(1)
        io_lay.addLayout(btn_row)
        self.right_layout.addWidget(io_card)

        sys_card = QFrame()
        sys_card.setObjectName("ConfigCard")
        sys_lay = QVBoxLayout(sys_card)
        sys_lay.setContentsMargins(14, 12, 14, 12)
        sys_lay.setSpacing(8)

        sys_title = QLabel("RESET & APPLICATION INFORMATION")
        sys_title.setObjectName("GroupTitle")
        sys_lay.addWidget(sys_title)

        info_lbl = QLabel(
            "Client: Elo External · Stack: Python 3 + PySide6 · Profiles stored locally in JSON"
        )
        info_lbl.setObjectName("MutedText")
        sys_lay.addWidget(info_lbl)

        reset_btn = QPushButton("Reset All Settings")
        reset_btn.setObjectName("DangerButton")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self._on_reset_all)
        sys_lay.addWidget(reset_btn)

        self.right_layout.addWidget(sys_card)
        self.right_layout.addStretch(1)

    def _update_ui_setting(self, key: str, value: Any) -> None:
        self.config.ui_settings[key] = value
        self.config.save_all()
        if key in ("theme", "accent_color", "font_size"):
            app = self.parentWidget()
            if app is None and hasattr(self, "apply_theme_callback"):
                self.apply_theme_callback()
        elif key == "animation_speed":
            self._rebuild_middle_panel()
            self._rebuild_right_panel()
        self._flash_status("UI Saved")

    def _on_profile_selected(self, profile_name: str) -> None:
        if not profile_name:
            return
        self.config.active_profile_name = profile_name
        self._rebuild_middle_panel()
        self._rebuild_right_panel()
        self._flash_status(f"Profile: {profile_name}")

    def _on_new_profile(self) -> None:
        name, ok = QInputDialog.getText(
            self, "New Profile", "Enter profile name:"
        )
        if ok and name.strip():
            if self.config.create_profile(name):
                self._sync_profiles_combo()
                self._flash_status("Profile Created")
            else:
                QMessageBox.warning(
                    self, "Profile Exists", "Choose a unique non-empty profile name."
                )

    def _on_save_profile(self) -> None:
        self.config.save_all()
        self._flash_status(f"Saved: {self.config.active_profile_name}")

    def _on_import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Configuration JSON", "", "JSON Files (*.json)"
        )
        if not path:
            return
        try:
            self.config.import_profile_json(path, "Imported Config")
            self.refresh_all()
            self._flash_status("Imported")
        except Exception as exc:
            QMessageBox.critical(self, "Import Failed", str(exc))

    def _on_export_json(self) -> None:
        default_name = f"elo_external_{self.config.active_profile_name.lower().replace(' ', '_')}.json"
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Configuration JSON", default_name, "JSON Files (*.json)"
        )
        if not path:
            return
        try:
            self.config.export_profile_json(path)
            self._flash_status("Exported")
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", str(exc))

    def _on_reset_all(self) -> None:
        reply = QMessageBox.question(
            self,
            "Reset All Settings",
            "Reset all modules, profiles, and UI settings back to default values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.config.reset_all()
            self.refresh_all()
            self._flash_status("Reset Complete")

    def _on_search_changed(self, text: str) -> None:
        matches = self.config.search_entries(text)
        self.search_results_list.clear()
        if not matches:
            self.search_results_list.hide()
            return
        for item in matches[:10]:
            lw_item = QListWidgetItem(f"{item['name']}  —  {item['detail']}")
            lw_item.setData(Qt.ItemDataRole.UserRole, item)
            self.search_results_list.addItem(lw_item)
        self.search_results_list.show()

    def _on_search_result_clicked(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        self._current_category = data["category_id"]
        self._selected_module_id = data["module_id"]
        self.search_results_list.hide()
        self.search_input.clear()
        self._highlight_active_category()
        self._rebuild_middle_panel()
        self._rebuild_right_panel()




        _, label = get_roblox_status()
        self.status_badge.setText(label)

    def _poll_game_state(self) -> None:
        _, label = get_roblox_status()
        self.status_badge.setText(label)
    def _poll_engine(self) -> None:
        if hasattr(self, "config") and hasattr(self, "status_badge"):
            _, status_txt = self._engine.tick(self.config.active_modules)
            self.status_badge.setText(status_txt)
