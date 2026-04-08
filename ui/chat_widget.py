"""
Chat Widget — scrollable chat area with animated message bubbles
and a typing indicator.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QScrollArea, QGraphicsOpacityEffect, QSizePolicy,
)
from PyQt6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve,
)
from PyQt6.QtGui import QFont


class MessageBubble(QWidget):
    """Single chat bubble (user or AI)."""

    def __init__(self, text: str, is_user: bool, source: str = "", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)

        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        label.setMaximumWidth(520)
        label.setFont(QFont("Segoe UI", 11))

        if is_user:
            label.setObjectName("userBubble")
            layout.addStretch()
            layout.addWidget(label)
        else:
            label.setObjectName("aiBubble")
            layout.addWidget(label)
            layout.addStretch()

        # Source badge
        if source and not is_user:
            badge_text = {"local": "📚 Local", "api": "🌐 API", "dataset": "📖 Dataset"}.get(source, source)
            badge = QLabel(f"  {badge_text}")
            badge.setObjectName("sourceBadge")
            badge.setFont(QFont("Segoe UI", 8))
            if is_user:
                layout.insertWidget(layout.count() - 1, badge)
            else:
                layout.addWidget(badge)

        # Fade-in animation
        self._opacity_effect = QGraphicsOpacityEffect(self)
        self._opacity_effect.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity_effect)

        self._fade_anim = QPropertyAnimation(self._opacity_effect, b"opacity")
        self._fade_anim.setDuration(300)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def play_fade_in(self):
        self._fade_anim.start()


class TypingIndicator(QWidget):
    """Animated '...' dots while AI is thinking."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 4, 8, 4)
        self._label = QLabel("●  ●  ●")
        self._label.setObjectName("typingIndicator")
        self._label.setFont(QFont("Segoe UI", 14))
        layout.addWidget(self._label)
        layout.addStretch()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._step = 0
        self._frames = ["●  ●  ●", "◉  ●  ●", "●  ◉  ●", "●  ●  ◉"]
        self.hide()

    def start(self):
        self._step = 0
        self.show()
        self._timer.start(350)

    def stop(self):
        self._timer.stop()
        self.hide()

    def _animate(self):
        self._step = (self._step + 1) % len(self._frames)
        self._label.setText(self._frames[self._step])


class ChatWidget(QWidget):
    """Scrollable chat area with message bubbles."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)

        # Scroll area
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setObjectName("chatScroll")

        # Inner container
        self._container = QWidget()
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._container_layout.setSpacing(6)
        self._container_layout.setContentsMargins(8, 8, 8, 8)

        # Typing indicator
        self.typing = TypingIndicator()
        self._container_layout.addWidget(self.typing)

        self._scroll.setWidget(self._container)
        self._layout.addWidget(self._scroll)

    def add_message(self, text: str, is_user: bool, source: str = ""):
        """Add a message bubble and scroll to bottom."""
        # Remove typing indicator temporarily, re-add at end
        self._container_layout.removeWidget(self.typing)

        bubble = MessageBubble(text, is_user, source)
        self._container_layout.addWidget(bubble)
        self._container_layout.addWidget(self.typing)

        bubble.play_fade_in()

        # Smooth scroll to bottom
        QTimer.singleShot(50, self._scroll_to_bottom)

    def _scroll_to_bottom(self):
        vbar = self._scroll.verticalScrollBar()
        vbar.setValue(vbar.maximum())

    def clear_chat(self):
        """Remove all messages."""
        while self._container_layout.count() > 1:  # keep typing indicator
            item = self._container_layout.takeAt(0)
            w = item.widget()
            if w and w is not self.typing:
                w.deleteLater()
