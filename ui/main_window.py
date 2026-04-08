"""
Main Window — assembles the full UI:
  - Top bar (title + theme toggle)
  - Chat area
  - Bottom input bar (text input + send + short/detailed toggle)
"""

import threading
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QApplication,
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QIcon

from ui.chat_widget import ChatWidget
from ui.toggle_switch import ToggleBar
from backend.controller import Controller
from config.settings import DEFAULT_THEME


class _WorkerSignals(QObject):
    """Signals to pass data from worker thread back to UI."""
    result = pyqtSignal(dict)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CS-AI Assistant")
        self.setMinimumSize(700, 550)
        self.resize(800, 620)

        self._is_dark = DEFAULT_THEME == "dark"
        self._controller = Controller()
        self._worker_signals = _WorkerSignals()
        self._worker_signals.result.connect(self._on_answer_received)

        self._build_ui()
        self._apply_theme()

        # Load model in background
        self._set_loading(True)
        threading.Thread(target=self._init_backend, daemon=True).start()

    # ── Build UI ──────────────────────────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ─ Top Bar ─
        top_bar = QWidget()
        top_bar.setObjectName("topBar")
        top_bar.setFixedHeight(52)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(16, 0, 16, 0)

        title = QLabel("🧠 CS-AI Assistant")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setObjectName("appTitle")

        self._theme_btn = QPushButton("🌙")
        self._theme_btn.setObjectName("themeBtn")
        self._theme_btn.setFixedSize(36, 36)
        self._theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._theme_btn.clicked.connect(self._toggle_theme)

        top_layout.addWidget(title)
        top_layout.addStretch()
        top_layout.addWidget(self._theme_btn)

        # ─ Chat Area ─
        self._chat = ChatWidget()

        # ─ Bottom Bar ─
        bottom = QWidget()
        bottom.setObjectName("bottomBar")
        bottom.setFixedHeight(64)
        bottom_layout = QHBoxLayout(bottom)
        bottom_layout.setContentsMargins(12, 8, 12, 8)
        bottom_layout.setSpacing(8)

        self._toggle_bar = ToggleBar()
        self._toggle_bar.mode_changed.connect(self._on_mode_changed)

        self._input = QLineEdit()
        self._input.setObjectName("chatInput")
        self._input.setPlaceholderText("Ask a CS question…")
        self._input.setFont(QFont("Segoe UI", 12))
        self._input.returnPressed.connect(self._send)

        self._send_btn = QPushButton("▶")
        self._send_btn.setObjectName("sendBtn")
        self._send_btn.setFixedSize(42, 42)
        self._send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._send_btn.clicked.connect(self._send)

        bottom_layout.addWidget(self._toggle_bar)
        bottom_layout.addWidget(self._input, 1)
        bottom_layout.addWidget(self._send_btn)

        # ─ Assemble ─
        root.addWidget(top_bar)
        root.addWidget(self._chat, 1)
        root.addWidget(bottom)

    # ── Backend ───────────────────────────────────────────────────────────

    def _init_backend(self):
        self._controller.initialize()
        # Signal UI that loading is done
        self._worker_signals.result.emit({"_init": True})

    def _set_loading(self, loading: bool):
        self._input.setEnabled(not loading)
        self._send_btn.setEnabled(not loading)
        if loading:
            self._input.setPlaceholderText("Loading model… please wait")
        else:
            self._input.setPlaceholderText("Ask a CS question…")

    def _send(self):
        text = self._input.text().strip()
        if not text:
            return

        self._chat.add_message(text, is_user=True)
        self._input.clear()
        self._input.setEnabled(False)
        self._send_btn.setEnabled(False)
        self._chat.typing.start()

        # Run query in background thread
        threading.Thread(
            target=self._query_worker, args=(text,), daemon=True
        ).start()

    def _query_worker(self, question: str):
        result = self._controller.ask(question)
        self._worker_signals.result.emit(result)

    def _on_answer_received(self, result: dict):
        # Handle init signal
        if result.get("_init"):
            self._set_loading(False)
            self._chat.add_message(
                "Hello! I'm your CS-AI Assistant. Ask me anything about "
                "OS, DBMS, DSA, CN, or OOP concepts. 🚀",
                is_user=False,
                source="local",
            )
            return

        self._chat.typing.stop()
        self._chat.add_message(
            result["answer"],
            is_user=False,
            source=result.get("source", ""),
        )
        self._input.setEnabled(True)
        self._send_btn.setEnabled(True)
        self._input.setFocus()

    def _on_mode_changed(self, mode: str):
        self._controller.answer_mode = mode

    # ── Theming ───────────────────────────────────────────────────────────

    def _toggle_theme(self):
        self._is_dark = not self._is_dark
        self._apply_theme()

    def _apply_theme(self):
        self._theme_btn.setText("☀️" if self._is_dark else "🌙")

        if self._is_dark:
            self._set_dark_theme()
        else:
            self._set_light_theme()

    def _set_dark_theme(self):
        self.setStyleSheet("""
            QMainWindow { background: #1a1a2e; }
            #topBar { background: #16213e; border-bottom: 1px solid #0f3460; }
            #appTitle { color: #e0e0e0; }
            #themeBtn { background: transparent; border: none; font-size: 18px; }
            #chatScroll { background: #1a1a2e; border: none; }
            #chatScroll QWidget { background: transparent; }
            #userBubble {
                background: #6C63FF; color: #fff; border-radius: 16px;
                padding: 10px 16px; margin: 2px;
            }
            #aiBubble {
                background: #23234a; color: #e0e0e0; border-radius: 16px;
                padding: 10px 16px; margin: 2px; border: 1px solid #333366;
            }
            #sourceBadge { color: #888; background: transparent; }
            #typingIndicator { color: #6C63FF; background: transparent; }
            #bottomBar { background: #16213e; border-top: 1px solid #0f3460; }
            #chatInput {
                background: #1a1a2e; color: #e0e0e0; border: 1px solid #333366;
                border-radius: 20px; padding: 8px 16px;
            }
            #chatInput:focus { border-color: #6C63FF; }
            #sendBtn {
                background: #6C63FF; color: white; border: none;
                border-radius: 21px; font-size: 16px; font-weight: bold;
            }
            #sendBtn:hover { background: #5A52D5; }
            #sendBtn:disabled { background: #444; }
            #toggleLabel { font-size: 11px; }
            QScrollBar:vertical {
                width: 6px; background: transparent;
            }
            QScrollBar::handle:vertical {
                background: #333366; border-radius: 3px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)

    def _set_light_theme(self):
        self.setStyleSheet("""
            QMainWindow { background: #f5f5fa; }
            #topBar { background: #ffffff; border-bottom: 1px solid #e0e0e0; }
            #appTitle { color: #222; }
            #themeBtn { background: transparent; border: none; font-size: 18px; }
            #chatScroll { background: #f5f5fa; border: none; }
            #chatScroll QWidget { background: transparent; }
            #userBubble {
                background: #6C63FF; color: #fff; border-radius: 16px;
                padding: 10px 16px; margin: 2px;
            }
            #aiBubble {
                background: #ffffff; color: #333; border-radius: 16px;
                padding: 10px 16px; margin: 2px; border: 1px solid #ddd;
            }
            #sourceBadge { color: #999; background: transparent; }
            #typingIndicator { color: #6C63FF; background: transparent; }
            #bottomBar { background: #ffffff; border-top: 1px solid #e0e0e0; }
            #chatInput {
                background: #f0f0f5; color: #333; border: 1px solid #ddd;
                border-radius: 20px; padding: 8px 16px;
            }
            #chatInput:focus { border-color: #6C63FF; }
            #sendBtn {
                background: #6C63FF; color: white; border: none;
                border-radius: 21px; font-size: 16px; font-weight: bold;
            }
            #sendBtn:hover { background: #5A52D5; }
            #sendBtn:disabled { background: #ccc; }
            #toggleLabel { font-size: 11px; color: #555; }
            QScrollBar:vertical {
                width: 6px; background: transparent;
            }
            QScrollBar::handle:vertical {
                background: #ccc; border-radius: 3px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
