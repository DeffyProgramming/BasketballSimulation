from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, QSpacerItem, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont


class SidebarWidget(QWidget):
    nav_requested = pyqtSignal(str)   # "calendar" | "game_sim" | "standings"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(160)
        self._calendar_btn: QPushButton = None
        self._game_sim_btn: QPushButton = None
        self._standings_btn: QPushButton = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 16, 8, 16)
        layout.setSpacing(4)

        nav_label = QLabel("NAVIGATION")
        nav_label.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        nav_label.setStyleSheet("color: #585B70; letter-spacing: 1px;")
        nav_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(nav_label)
        layout.addSpacing(6)

        self._calendar_btn = QPushButton("Calendar")
        self._calendar_btn.setCheckable(True)
        self._calendar_btn.setChecked(True)
        self._calendar_btn.clicked.connect(lambda: self.nav_requested.emit("calendar"))
        layout.addWidget(self._calendar_btn)

        self._game_sim_btn = QPushButton("Game Sim")
        self._game_sim_btn.setCheckable(True)
        self._game_sim_btn.setChecked(False)
        self._game_sim_btn.setEnabled(False)
        self._game_sim_btn.clicked.connect(lambda: self.nav_requested.emit("game_sim"))
        layout.addWidget(self._game_sim_btn)

        self._standings_btn = QPushButton("Standings")
        self._standings_btn.setCheckable(True)
        self._standings_btn.setChecked(False)
        self._standings_btn.clicked.connect(lambda: self.nav_requested.emit("standings"))
        layout.addWidget(self._standings_btn)

        settings_btn = QPushButton("Settings")
        settings_btn.setEnabled(False)
        settings_btn.setToolTip("Coming soon")
        layout.addWidget(settings_btn)

        layout.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

    def set_active(self, name) -> None:
        self._calendar_btn.setChecked(name == "calendar")
        self._game_sim_btn.setChecked(name == "game_sim")
        self._standings_btn.setChecked(name == "standings")

    def set_game_sim_enabled(self, enabled: bool) -> None:
        self._game_sim_btn.setEnabled(enabled)
