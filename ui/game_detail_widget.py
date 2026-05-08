"""
GameDetailWidget — inline page shown when a calendar game cell is clicked.

Replaces GameActionDialog so nothing opens a separate window.
  - Unplayed game: matchup header + Simulate / Watch Live buttons
  - Completed game: matchup header + final score + single-scroll box score
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QScrollArea, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from models.schedule import ScheduledGame, LeagueState

_COLS = ["Player", "Pos", "Min", "Pts", "Reb", "Ast", "Stl", "Blk", "TO", "FG", "3PT", "FT"]


class GameDetailWidget(QWidget):
    simulate_requested  = pyqtSignal(object)   # ScheduledGame
    watch_live_requested = pyqtSignal(object)  # ScheduledGame
    back_requested      = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._game: ScheduledGame = None
        self._league: LeagueState = None
        self._build_shell()

    # ------------------------------------------------------------------ shell

    def _build_shell(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(0)

        # Back button
        back_btn = QPushButton("← Back to Calendar")
        back_btn.setFixedWidth(160)
        back_btn.clicked.connect(self.back_requested)
        root.addWidget(back_btn)
        root.addSpacing(12)

        # Matchup title (populated in load_game)
        self._matchup_lbl = QLabel()
        self._matchup_lbl.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self._matchup_lbl.setStyleSheet("color: #89B4FA;")
        self._matchup_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._matchup_lbl)

        self._date_lbl = QLabel()
        self._date_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._date_lbl.setStyleSheet("color: #6C7086; font-size: 11px;")
        root.addWidget(self._date_lbl)
        root.addSpacing(12)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #313244; max-height: 1px;")
        root.addWidget(sep)
        root.addSpacing(16)

        self._content_container = QWidget()
        self._content_container.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._content_layout = QVBoxLayout(self._content_container)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(0)
        root.addWidget(self._content_container, stretch=1)
        self._root_layout = root

    # ------------------------------------------------------------------ public

    def load_game(self, game: ScheduledGame, league: LeagueState) -> None:
        self._game = game
        self._league = league

        away = league.teams[game.away_abbr]
        home = league.teams[game.home_abbr]

        self._matchup_lbl.setText(f"{away.name}  @  {home.name}")
        d = game.date
        self._date_lbl.setText(f"{d.strftime('%A, %B')} {d.day}, {d.year}")

        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if game.status == "final":
            content = self._build_result_view(game, league)
        else:
            content = self._build_action_view(game)
        self._content_layout.addWidget(content)

    # ------------------------------------------------------------------ unplayed game view

    def _build_action_view(self, game: ScheduledGame) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addStretch()

        info = QLabel("This game has not been played yet.")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setStyleSheet("color: #6C7086; font-size: 12px;")
        layout.addWidget(info)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        sim_btn = QPushButton("Simulate Headlessly")
        sim_btn.setStyleSheet(
            "QPushButton { background-color: #313244; color: #CDD6F4; "
            "border: 1px solid #45475A; border-radius: 4px; padding: 8px 18px; }"
            "QPushButton:hover { background-color: #45475A; }"
        )
        sim_btn.clicked.connect(lambda: self.simulate_requested.emit(game))
        btn_row.addWidget(sim_btn)
        btn_row.addSpacing(8)

        watch_btn = QPushButton("Watch Live")
        watch_btn.setStyleSheet(
            "QPushButton { background-color: #89B4FA; color: #1E1E2E; "
            "font-weight: bold; border: none; border-radius: 4px; padding: 8px 18px; }"
            "QPushButton:hover { background-color: #74C7EC; }"
        )
        watch_btn.clicked.connect(lambda: self.watch_live_requested.emit(game))
        btn_row.addWidget(watch_btn)
        btn_row.addStretch()

        layout.addLayout(btn_row)
        layout.addStretch()
        return w

    # ------------------------------------------------------------------ completed game view

    def _build_result_view(self, game: ScheduledGame, league: LeagueState) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        score_lbl = QLabel(f"FINAL  {game.away_score} – {game.home_score}")
        score_lbl.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        score_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        score_lbl.setStyleSheet("color: #A6E3A1; margin-bottom: 6px;")
        layout.addWidget(score_lbl)

        # Single scroll area for both box score tables
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background-color: #1E1E2E; }
            QScrollBar:vertical {
                background: #181825; width: 8px; border-radius: 4px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #45475A; border-radius: 4px; min-height: 20px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)

        container = QWidget()
        container.setStyleSheet("background-color: #1E1E2E;")
        vlayout = QVBoxLayout(container)
        vlayout.setContentsMargins(0, 4, 0, 4)
        vlayout.setSpacing(12)

        for abbr in [game.away_abbr, game.home_abbr]:
            team = league.teams[abbr]
            role = "Away" if abbr == game.away_abbr else "Home"

            team_lbl = QLabel(f"{team.name} ({role})")
            team_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            team_lbl.setStyleSheet("color: #CDD6F4; margin-top: 4px;")
            vlayout.addWidget(team_lbl)

            rows = game.player_stats.get(abbr, [])
            tbl = QTableWidget(len(rows), len(_COLS))
            tbl.setHorizontalHeaderLabels(_COLS)
            tbl.setAlternatingRowColors(True)
            tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            tbl.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
            tbl.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            tbl.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            tbl.verticalHeader().setVisible(False)
            tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            for c in range(1, len(_COLS)):
                tbl.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
            tbl.setStyleSheet("""
                QTableWidget {
                    background-color: #181825; gridline-color: #313244;
                    border: none; color: #CDD6F4; font-size: 11px;
                }
                QTableWidget::item:alternate { background-color: #1E1E2E; }
                QHeaderView::section {
                    background-color: #313244; color: #89B4FA;
                    padding: 3px; border: none; font-weight: bold; font-size: 11px;
                }
            """)

            for r, stat in enumerate(rows):
                fg  = f"{stat['fg_made']}/{stat['fg_att']}"
                tpt = f"{stat['three_made']}/{stat['three_att']}"
                ft  = f"{stat['ft_made']}/{stat['ft_att']}"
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

            # Fix height so all rows are visible with no inner scroll
            row_h     = tbl.verticalHeader().defaultSectionSize()
            header_h  = tbl.horizontalHeader().height()
            tbl.setFixedHeight(header_h + row_h * len(rows) + 2)
            vlayout.addWidget(tbl)

        vlayout.addStretch()
        scroll.setWidget(container)
        layout.addWidget(scroll, stretch=1)
        return w
