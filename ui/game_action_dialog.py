"""
Dialog shown when the user clicks a game cell on the calendar.

- Future game:  "Simulate" button (opens game sim window)
- Past game:    "View Box Score" button
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QScrollArea, QWidget,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from models.schedule import ScheduledGame, LeagueState


class GameActionDialog(QDialog):
    # Emitted when the user wants to simulate this game
    simulate_requested = pyqtSignal(object)  # ScheduledGame

    def __init__(self, game: ScheduledGame, league: LeagueState, parent=None):
        super().__init__(parent)
        self._game = game
        self._league = league
        self.setWindowTitle("Game Details")
        self.setMinimumWidth(480)
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet("""
            QDialog, QWidget { background-color: #1E1E2E; color: #CDD6F4; }
            QLabel { color: #CDD6F4; }
            QPushButton {
                background-color: #313244; color: #CDD6F4;
                border: 1px solid #45475A; border-radius: 4px; padding: 6px 14px;
            }
            QPushButton:hover { background-color: #45475A; }
            QTableWidget {
                background-color: #181825; gridline-color: #313244;
                border: none; color: #CDD6F4; font-size: 11px;
            }
            QTableWidget::item:alternate { background-color: #1E1E2E; }
            QHeaderView::section {
                background-color: #313244; color: #89B4FA;
                padding: 3px; border: none; font-weight: bold; font-size: 11px;
            }
            QScrollArea { border: none; background-color: #1E1E2E; }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        g = self._game
        away_name = self._league.teams[g.away_abbr].name
        home_name = self._league.teams[g.home_abbr].name

        # Header
        matchup = QLabel(f"{away_name}  @  {home_name}")
        matchup.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        matchup.setStyleSheet("color: #89B4FA;")
        matchup.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(matchup)

        date_lbl = QLabel(f"{g.date.strftime('%A, %B')} {g.date.day}, {g.date.year}")
        date_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        date_lbl.setStyleSheet("color: #6C7086; font-size: 11px;")
        layout.addWidget(date_lbl)

        if g.status == "final":
            score_lbl = QLabel(f"FINAL  {g.away_score} – {g.home_score}")
            score_lbl.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
            score_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            score_lbl.setStyleSheet("color: #A6E3A1; margin-bottom: 4px;")
            layout.addWidget(score_lbl)
            layout.addWidget(self._build_box_score_table())
            btn_row = QHBoxLayout()
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(self.accept)
            btn_row.addStretch()
            btn_row.addWidget(close_btn)
            layout.addLayout(btn_row)
        else:
            sim_btn = QPushButton("Simulate Game")
            sim_btn.setStyleSheet(
                "QPushButton { background-color: #89B4FA; color: #1E1E2E; "
                "font-weight: bold; border: none; border-radius: 4px; padding: 8px 20px; }"
                "QPushButton:hover { background-color: #74C7EC; }"
            )
            sim_btn.clicked.connect(self._on_simulate)
            cancel_btn = QPushButton("Cancel")
            cancel_btn.clicked.connect(self.reject)
            btn_row = QHBoxLayout()
            btn_row.addStretch()
            btn_row.addWidget(cancel_btn)
            btn_row.addWidget(sim_btn)
            layout.addLayout(btn_row)

    def _build_box_score_table(self) -> QWidget:
        g = self._game
        cols = ["Player", "Pos", "Min", "Pts", "Reb", "Ast", "Stl", "Blk", "TO", "FG", "3PT", "FT"]
        container = QWidget()
        vlayout = QVBoxLayout(container)
        vlayout.setSpacing(6)
        vlayout.setContentsMargins(0, 0, 0, 0)

        for abbr in [g.away_abbr, g.home_abbr]:
            team_name = self._league.teams[abbr].name
            lbl = QLabel(team_name)
            lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            lbl.setStyleSheet("color: #CDD6F4; margin-top: 4px;")
            vlayout.addWidget(lbl)

            rows = g.player_stats.get(abbr, [])
            tbl = QTableWidget(len(rows), len(cols))
            tbl.setHorizontalHeaderLabels(cols)
            tbl.setAlternatingRowColors(True)
            tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            tbl.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
            tbl.verticalHeader().setVisible(False)
            tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            for c in range(1, len(cols)):
                tbl.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)

            for r, stat in enumerate(rows):
                fg = f"{stat['fg_made']}/{stat['fg_att']}"
                tpt = f"{stat['three_made']}/{stat['three_att']}"
                ft = f"{stat['ft_made']}/{stat['ft_att']}"
                vals = [
                    stat["name"], stat["pos"], str(stat["min"]),
                    str(stat["pts"]), str(stat["reb"]), str(stat["ast"]),
                    str(stat["stl"]), str(stat["blk"]), str(stat["to"]),
                    fg, tpt, ft,
                ]
                for c, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    tbl.setItem(r, c, item)

            tbl.setFixedHeight(min(len(rows) * 22 + 28, 300))
            vlayout.addWidget(tbl)

        scroll = QScrollArea()
        scroll.setWidget(container)
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(420)
        return scroll

    def _on_simulate(self) -> None:
        self.simulate_requested.emit(self._game)
        self.accept()
