from typing import List, Optional

from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPropertyAnimation,
    QRectF,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QWidget,
)


class PillToggle(QWidget):
    """Smooth animated pill switch with a crisp thumb indicator."""

    toggled = Signal(bool)

    def __init__(
        self,
        checked: bool = False,
        duration_ms: int = 160,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._checked = checked
        self._thumb_pos = 1.0 if checked else 0.0
        self._duration_ms = max(60, duration_ms)
        self.setFixedSize(36, 20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"thumb_pos", self)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def set_animation_duration(self, ms: int) -> None:
        self._duration_ms = max(60, ms)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, state: bool, animate: bool = True) -> None:
        state = bool(state)
        if self._checked == state and not animate:
            self._thumb_pos = 1.0 if state else 0.0
            self.update()
            return
        self._checked = state
        target = 1.0 if state else 0.0
        self._anim.stop()
        if animate:
            self._anim.setDuration(self._duration_ms)
            self._anim.setStartValue(self._thumb_pos)
            self._anim.setEndValue(target)
            self._anim.start()
        else:
            self._thumb_pos = target
            self.update()
        self.toggled.emit(self._checked)

    def get_thumb_pos(self) -> float:
        return self._thumb_pos

    def set_thumb_pos(self, value: float) -> None:
        self._thumb_pos = value
        self.update()

    thumb_pos = Property(float, get_thumb_pos, set_thumb_pos)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked, animate=True)
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        radius = rect.height() / 2.0

        off_track = QColor("#222222")
        on_track = QColor("#FFFFFF")
        track_color = QColor(
            int(off_track.red() + (on_track.red() - off_track.red()) * self._thumb_pos),
            int(off_track.green() + (on_track.green() - off_track.green()) * self._thumb_pos),
            int(off_track.blue() + (on_track.blue() - off_track.blue()) * self._thumb_pos),
        )

        border_color = QColor("#3A3A3A" if self._thumb_pos < 0.5 else "#FFFFFF")
        painter.setBrush(track_color)
        painter.setPen(QPen(border_color, 1.0))
        painter.drawRoundedRect(rect, radius, radius)

        margin = 3.0
        diameter = self.height() - margin * 2.0
        travel = self.width() - margin * 2.0 - diameter
        x = margin + travel * self._thumb_pos

        thumb_color = QColor("#0D0D0D" if self._thumb_pos > 0.55 else "#B5B5B5")
        painter.setBrush(thumb_color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QRectF(x, margin, diameter, diameter))


class ColorPickerRow(QWidget):
    """Compact setting row with hex swatch button and QColorDialog support."""

    colorChanged = Signal(str)

    def __init__(
        self,
        label: str,
        hex_color: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._hex = hex_color or "#FFFFFF"
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(10)

        self.lbl = QLabel(label)
        self.lbl.setObjectName("SettingLabel")
        layout.addWidget(self.lbl)
        layout.addStretch(1)

        self.hex_label = QLabel(self._hex.upper())
        self.hex_label.setObjectName("ValueReadout")
        layout.addWidget(self.hex_label)

        self.swatch_btn = QPushButton()
        self.swatch_btn.setFixedSize(28, 20)
        self.swatch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.swatch_btn.clicked.connect(self._open_picker)
        self._apply_swatch_style()
        layout.addWidget(self.swatch_btn)

    def set_color(self, hex_color: str) -> None:
        self._hex = hex_color or "#FFFFFF"
        self.hex_label.setText(self._hex.upper())
        self._apply_swatch_style()

    def _apply_swatch_style(self) -> None:
        self.swatch_btn.setStyleSheet(
            f"background-color: {self._hex}; border: 1px solid #3A3A3A; border-radius: 4px;"
        )

    def _open_picker(self) -> None:
        chosen = QColorDialog.getColor(
            QColor(self._hex), self, "Select Color"
        )
        if chosen.isValid():
            self._hex = chosen.name().upper()
            self.hex_label.setText(self._hex)
            self._apply_swatch_style()
            self.colorChanged.emit(self._hex)


class SliderSettingRow(QWidget):
    """Compact horizontal slider with live numeric readout."""

    valueChanged = Signal(int)

    def __init__(
        self,
        label: str,
        value: int,
        min_val: int = 0,
        max_val: int = 100,
        unit: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._unit = unit
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(10)

        self.lbl = QLabel(label)
        self.lbl.setObjectName("SettingLabel")
        layout.addWidget(self.lbl)
        layout.addStretch(1)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(min_val, max_val)
        self.slider.setValue(int(value))
        self.slider.setFixedWidth(130)
        self.slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.slider.valueChanged.connect(self._on_change)
        layout.addWidget(self.slider)

        self.readout = QLabel(f"{int(value)}{self._unit}")
        self.readout.setObjectName("ValueReadout")
        self.readout.setFixedWidth(52)
        self.readout.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.readout)

    def _on_change(self, val: int) -> None:
        self.readout.setText(f"{val}{self._unit}")
        self.valueChanged.emit(val)

    def set_value(self, val: int) -> None:
        self.slider.blockSignals(True)
        self.slider.setValue(int(val))
        self.readout.setText(f"{int(val)}{self._unit}")
        self.slider.blockSignals(False)


class DropdownSettingRow(QWidget):
    """Compact dropdown selector row."""

    optionChanged = Signal(str)

    def __init__(
        self,
        label: str,
        options: List[str],
        current: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(10)

        self.lbl = QLabel(label)
        self.lbl.setObjectName("SettingLabel")
        layout.addWidget(self.lbl)
        layout.addStretch(1)

        self.combo = QComboBox()
        self.combo.addItems(options)
        idx = self.combo.findText(str(current))
        if idx >= 0:
            self.combo.setCurrentIndex(idx)
        self.combo.setFixedWidth(148)
        self.combo.currentTextChanged.connect(self.optionChanged.emit)
        layout.addWidget(self.combo)

    def set_value(self, value: str) -> None:
        self.combo.blockSignals(True)
        idx = self.combo.findText(str(value))
        if idx >= 0:
            self.combo.setCurrentIndex(idx)
        self.combo.blockSignals(False)


class ToggleSettingRow(QWidget):
    """Compact toggle row with label and PillToggle."""

    toggled = Signal(bool)

    def __init__(
        self,
        label: str,
        checked: bool,
        anim_ms: int = 160,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(10)

        self.lbl = QLabel(label)
        self.lbl.setObjectName("SettingLabel")
        layout.addWidget(self.lbl)
        layout.addStretch(1)

        self.toggle = PillToggle(checked=checked, duration_ms=anim_ms)
        self.toggle.toggled.connect(self.toggled.emit)
        layout.addWidget(self.toggle)

    def set_value(self, checked: bool) -> None:
        self.toggle.setChecked(bool(checked), animate=False)


class ActionSettingRow(QWidget):
    """Compact action trigger row for restore/preview actions."""

    triggered = Signal()

    def __init__(
        self,
        label: str,
        button_text: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(10)

        self.lbl = QLabel(label)
        self.lbl.setObjectName("SettingLabel")
        layout.addWidget(self.lbl)
        layout.addStretch(1)

        self.btn = QPushButton(button_text)
        self.btn.setObjectName("SecondaryButton")
        self.btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn.clicked.connect(self.triggered.emit)
        layout.addWidget(self.btn)
