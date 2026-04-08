"""
Toggle Switch — animated slide toggle for Short / Detailed mode.
"""

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt6.QtCore import Qt, pyqtSignal, pyqtProperty, QPropertyAnimation, QEasingCurve, QRect
from PyQt6.QtGui import QPainter, QColor, QFont


class ToggleSwitch(QWidget):
    toggled = pyqtSignal(bool)  # True = detailed, False = short

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_detailed = False
        self._knob_x = 4
        self.setFixedSize(56, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._animation = QPropertyAnimation(self, b"knob_x")
        self._animation.setDuration(200)
        self._animation.setEasingCurve(QEasingCurve.Type.InOutCubic)

    @pyqtProperty(int)
    def knob_x(self):
        return self._knob_x

    @knob_x.setter
    def knob_x(self, val):
        self._knob_x = val
        self.update()

    def is_detailed(self) -> bool:
        return self._is_detailed

    def mousePressEvent(self, event):
        self._is_detailed = not self._is_detailed
        start = 4 if self._is_detailed else 32
        end = 32 if self._is_detailed else 4
        self._animation.setStartValue(start)
        self._animation.setEndValue(end)
        self._animation.start()
        self.toggled.emit(self._is_detailed)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Track
        track_color = QColor("#6C63FF") if self._is_detailed else QColor("#555555")
        painter.setBrush(track_color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, 56, 28, 14, 14)

        # Knob
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(int(self._knob_x), 4, 20, 20)
        painter.end()


class ToggleBar(QWidget):
    """Horizontal bar: [Short] (toggle) [Detailed]"""
    mode_changed = pyqtSignal(str)  # "short" or "detailed"

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.label_short = QLabel("Short")
        self.label_short.setObjectName("toggleLabel")

        self.toggle = ToggleSwitch()

        self.label_detailed = QLabel("Detailed")
        self.label_detailed.setObjectName("toggleLabel")

        layout.addWidget(self.label_short)
        layout.addWidget(self.toggle)
        layout.addWidget(self.label_detailed)

        self.toggle.toggled.connect(self._on_toggle)
        self._update_labels(False)

    def _on_toggle(self, is_detailed: bool):
        self._update_labels(is_detailed)
        self.mode_changed.emit("detailed" if is_detailed else "short")

    def _update_labels(self, is_detailed: bool):
        active = "#FFFFFF"
        dim = "#888888"
        self.label_short.setStyleSheet(f"color: {dim if is_detailed else active}; font-weight: {'normal' if is_detailed else 'bold'};")
        self.label_detailed.setStyleSheet(f"color: {active if is_detailed else dim}; font-weight: {'bold' if is_detailed else 'normal'};")
