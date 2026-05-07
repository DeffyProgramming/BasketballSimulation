"""
MainWindow — standalone game sim window (used for direct launch / testing).
Wraps GameSimWidget inside a full QMainWindow with header and sidebar.
For season mode, the game sim is embedded in CalendarWindow instead.
"""
from typing import Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame,
)
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont

from models.team import Team
from ui.game_sim_widget import GameSimWidget
from ui.sidebar_widget import SidebarWidget
from data.teams_data import get_default_matchup


class MainWindow(QMainWindow):
    game_finished = pyqtSignal(int, int, dict)

    def __init__(
        self,
        away_team: Optional[Team] = None,
        home_team: Optional[Team] = None,
        parent=None,
    ):
        super().__init__(parent)
        self._away_team = away_team
        self._home_team = home_team

        self._apply_stylesheet()
        self._build_ui()

        if away_team and home_team:
            self._game_sim.load_game(away_team, home_team)
        else:
            away, home = get_default_matchup()
            self._game_sim.load_game(away, home)

    def _apply_stylesheet(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget { background-color: #1E1E2E; color: #CDD6F4; }
            QFrame[frameShape="4"] { color: #45475A; }
            QPushButton {
                background-color: #313244; color: #CDD6F4;
                border: 1px solid #45475A; border-radius: 4px; padding: 5px 10px;
            }
            QPushButton:hover { background-color: #45475A; }
            QPushButton:checked { background-color: #89B4FA; color: #1E1E2E; }
            QPushButton:disabled { color: #45475A; border-color: #313244; }
            QTableWidget {
                background-color: #181825; gridline-color: #313244;
                border: none; color: #CDD6F4;
            }
            QTableWidget::item:alternate { background-color: #1E1E2E; }
            QHeaderView::section {
                background-color: #313244; color: #89B4FA;
                padding: 4px; border: none; font-weight: bold;
            }
            QScrollArea { border: none; background-color: #1E1E2E; }
            QScrollBar:vertical {
                background: #181825; width: 8px; border-radius: 4px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #45475A; border-radius: 4px; min-height: 20px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)

    def _build_ui(self) -> None:
        self.setWindowTitle("Basketball Simulation")

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #313244; max-height: 1px;")
        root.addWidget(sep)

        content = QHBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)

        sidebar = SidebarWidget()
        sidebar_sep = QFrame()
        sidebar_sep.setFrameShape(QFrame.Shape.VLine)
        sidebar_sep.setStyleSheet("background-color: #313244; max-width: 1px;")
        content.addWidget(sidebar)
        content.addWidget(sidebar_sep)

        self._game_sim = GameSimWidget()
        self._game_sim.game_finished.connect(self.game_finished)
        content.addWidget(self._game_sim, stretch=1)

        root.addLayout(content, stretch=1)

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setFixedHeight(50)
        header.setStyleSheet("background-color: #181825;")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(16, 0, 16, 0)

        title = QLabel("Basketball Simulation")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #89B4FA;")
        layout.addWidget(title)
        layout.addStretch()

        subtitle = QLabel("Game View")
        subtitle.setFont(QFont("Segoe UI", 10))
        subtitle.setStyleSheet("color: #585B70;")
        layout.addWidget(subtitle)
        return header

    def closeEvent(self, event) -> None:
        self._game_sim.stop_engine()
        super().closeEvent(event)
