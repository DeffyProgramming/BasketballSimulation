from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTextEdit, QLabel,
    QPushButton, QHBoxLayout, QFrame,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QTextCursor, QTextCharFormat, QTextBlockFormat

from simulation.game_state import GameEvent

EVENT_COLORS = {
    "TWO_MADE":          "#A6E3A1",
    "THREE_MADE":        "#40B97A",
    "TURNOVER":          "#F38BA8",
    "STEAL":             "#F38BA8",
    "BLOCK":             "#FAB387",
    "QUARTER_END":       "#89B4FA",
    "GAME_END":          "#CBA6F7",
    "FOUL_SHOOTING":     "#FAB387",
    "FOUL_CHARGE":       "#F38BA8",
    "FOUL_NON_SHOOTING": "#F9E2AF",
    "FOUL_LOOSE_BALL":   "#F9E2AF",
    "FT_MADE":           "#A6E3A1",
    "FT_MISS":           "#6C7086",
}


class PlayByPlayWidget(QWidget):
    pause_resume_requested = pyqtSignal()
    slower_requested = pyqtSignal()
    faster_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(290)
        self.log_view: QTextEdit = None
        self.pause_btn: QPushButton = None
        self.slower_btn: QPushButton = None
        self.faster_btn: QPushButton = None
        self.speed_label: QLabel = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 12, 8, 12)
        layout.setSpacing(6)

        title = QLabel("Play-by-Play")
        title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #313244;")
        layout.addWidget(sep)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(QFont("Segoe UI", 9))
        self.log_view.document().setDocumentMargin(4)
        self.log_view.setStyleSheet("""
            QTextEdit {
                background-color: #1E1E2E;
                border: none;
                color: #CDD6F4;
            }
            QScrollBar:vertical {
                background: #181825; width: 8px; border-radius: 4px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #45475A; border-radius: 4px; min-height: 20px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
        layout.addWidget(self.log_view, stretch=1)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("color: #313244;")
        layout.addWidget(sep2)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(4)
        self.pause_btn = QPushButton("Start")
        self.pause_btn.setFixedHeight(28)
        self.pause_btn.clicked.connect(self.pause_resume_requested)
        self.slower_btn = QPushButton("◀ Slow")
        self.slower_btn.setFixedHeight(28)
        self.slower_btn.clicked.connect(self.slower_requested)
        self.faster_btn = QPushButton("Fast ▶")
        self.faster_btn.setFixedHeight(28)
        self.faster_btn.clicked.connect(self.faster_requested)
        controls_row.addWidget(self.slower_btn)
        controls_row.addWidget(self.pause_btn)
        controls_row.addWidget(self.faster_btn)
        layout.addLayout(controls_row)

        self.speed_label = QLabel("Speed: 1x")
        self.speed_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.speed_label.setFont(QFont("Segoe UI", 9))
        self.speed_label.setStyleSheet("color: #585B70;")
        layout.addWidget(self.speed_label)

    def add_event(self, event: GameEvent) -> None:
        q = event.quarter
        q_str = f"Q{q}" if q <= 4 else f"OT{q - 4}"
        secs = max(0, int(event.game_clock))
        clock_str = f"{secs // 60}:{secs % 60:02d}"
        text = f"[{q_str} {clock_str}] {event.description}"
        color = EVENT_COLORS.get(event.event_type, "#CDD6F4")

        cursor = self.log_view.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)

        if not self.log_view.document().isEmpty():
            block_fmt = QTextBlockFormat()
            block_fmt.setTopMargin(2)
            block_fmt.setBottomMargin(0)
            cursor.insertBlock(block_fmt)

        char_fmt = QTextCharFormat()
        char_fmt.setForeground(QColor(color))
        char_fmt.setFont(QFont("Segoe UI", 9))
        cursor.setCharFormat(char_fmt)
        cursor.insertText(text)

        self.log_view.setTextCursor(cursor)
        self.log_view.ensureCursorVisible()

    def update_pause_button(self, is_paused: bool, started: bool = True) -> None:
        if not started:
            self.pause_btn.setText("Start")
        elif is_paused:
            self.pause_btn.setText("Resume")
        else:
            self.pause_btn.setText("Pause")

    def update_speed_label(self, speed: float) -> None:
        self.speed_label.setText(f"Speed: {speed}x")

    def reset(self) -> None:
        self.log_view.clear()
        self.update_pause_button(is_paused=True, started=False)
        self.update_speed_label(1.0)
