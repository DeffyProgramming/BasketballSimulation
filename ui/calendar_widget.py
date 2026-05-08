"""
Month-grid calendar widget.

7 columns (Sun–Sat). Each cell shows a day number and, if the selected team
has a game that day, the opponent abbreviation + home/away colour coding.
Completed games show the result (W/L) and score.
Clicking a game cell emits game_clicked(ScheduledGame).
"""
import calendar
import datetime
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget, QGridLayout, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSizePolicy, QFrame,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QPainter, QBrush, QPen

from models.schedule import ScheduledGame, LeagueState

# Catppuccin palette shortcuts
_BG        = "#1E1E2E"
_SURFACE   = "#181825"
_OVERLAY   = "#313244"
_MUTED     = "#6C7086"
_TEXT      = "#CDD6F4"
_ACCENT    = "#89B4FA"

# Cell background colours
_HOME_FUT  = "#1A2B4A"   # blue tint — future home game
_AWAY_FUT  = "#2E1A1A"   # red tint  — future away game
_WIN_BG    = "#1A3A2A"   # green tint — won
_LOSS_BG   = "#3A1A1A"   # red tint  — lost
_TODAY_BOR = "#89B4FA"   # accent border for today

_DAY_HEADERS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


class _MiniLogo(QWidget):
    def __init__(self, abbreviation: str, primary_color: str, secondary_color: str, parent=None):
        super().__init__(parent)
        self._abbr = abbreviation
        self._primary = QColor(primary_color)
        self._secondary = QColor(secondary_color)
        self.setMinimumSize(40, 40)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event) -> None:
        w, h = self.width(), self.height()
        d = min(w, h) * 4 // 5
        x = (w - d) // 2
        y = (h - d) // 2
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QBrush(self._primary))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(x, y, d, d)
        painter.setPen(QPen(self._secondary))
        painter.setFont(QFont("Segoe UI", max(9, d // 5), QFont.Weight.Bold))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._abbr)
        painter.end()


class _GameCell(QFrame):
    clicked = pyqtSignal(object)  # ScheduledGame or None

    def __init__(self, day: int, game: Optional[ScheduledGame],
                 team_abbr: str, is_today: bool, opp_team=None, parent=None):
        super().__init__(parent)
        self._game = game
        self._clickable = game is not None
        self.setMinimumSize(80, 70)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # Choose background
        if game is None:
            bg = _SURFACE
        elif game.status == "final":
            result = game.result_for(team_abbr)
            bg = _WIN_BG if result == "W" else _LOSS_BG
        else:
            bg = _HOME_FUT if game.is_home(team_abbr) else _AWAY_FUT

        border = f"2px solid {_TODAY_BOR}" if is_today else f"1px solid {_OVERLAY}"
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: {border};
                border-radius: 4px;
            }}
            QFrame:hover {{ border-color: {_ACCENT}; }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(2)

        # Day number
        day_lbl = QLabel(str(day))
        day_lbl.setFont(QFont("Segoe UI", 9))
        day_lbl.setStyleSheet(f"color: {'#89B4FA' if is_today else _MUTED}; background: transparent; border: none;")
        layout.addWidget(day_lbl, alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        if game is not None:
            if game.status == "final":
                result = game.result_for(team_abbr)
                if game.is_home(team_abbr):
                    score = f"{game.home_score}-{game.away_score}"
                else:
                    score = f"{game.away_score}-{game.home_score}"
                result_color = "#A6E3A1" if result == "W" else "#F38BA8"
                res_lbl = QLabel(f"{result}  {score}")
                res_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                res_lbl.setStyleSheet(f"color: {result_color}; background: transparent; border: none;")
                layout.addWidget(res_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

            if opp_team is not None:
                layout.addWidget(
                    _MiniLogo(opp_team.abbreviation, opp_team.primary_color, opp_team.secondary_color),
                    stretch=1,
                )
            else:
                layout.addStretch()
        else:
            layout.addStretch()

    def mousePressEvent(self, event) -> None:
        if self._clickable:
            self.clicked.emit(self._game)

    def enterEvent(self, event) -> None:
        if self._clickable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def leaveEvent(self, event) -> None:
        self.unsetCursor()


class CalendarWidget(QWidget):
    game_clicked = pyqtSignal(object)   # ScheduledGame

    def __init__(self, parent=None):
        super().__init__(parent)
        self._league: Optional[LeagueState] = None
        self._team_abbr: str = ""
        self._year: int = 0
        self._month: int = 0

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 8, 12, 8)
        outer.setSpacing(8)

        # Month navigation bar
        nav = QHBoxLayout()
        self._prev_btn = QPushButton("◀")
        self._prev_btn.setFixedWidth(32)
        self._prev_btn.clicked.connect(self._go_prev)
        self._month_lbl = QLabel()
        self._month_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self._month_lbl.setStyleSheet(f"color: {_ACCENT};")
        self._month_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._next_btn = QPushButton("▶")
        self._next_btn.setFixedWidth(32)
        self._next_btn.clicked.connect(self._go_next)
        nav.addWidget(self._prev_btn)
        nav.addWidget(self._month_lbl, stretch=1)
        nav.addWidget(self._next_btn)
        outer.addLayout(nav)

        # Day-of-week headers
        header_row = QHBoxLayout()
        header_row.setSpacing(4)
        for h in _DAY_HEADERS:
            lbl = QLabel(h)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFixedHeight(20)
            lbl.setStyleSheet(f"color: {_MUTED}; font-size: 11px; font-weight: bold;")
            header_row.addWidget(lbl, stretch=1)
        outer.addLayout(header_row)

        # Grid placeholder (rebuilt each navigation)
        self._grid_widget = QWidget()
        self._grid_layout = QGridLayout(self._grid_widget)
        self._grid_layout.setSpacing(4)
        outer.addWidget(self._grid_widget, stretch=1)

    def load(self, league: LeagueState, team_abbr: str) -> None:
        self._league = league
        self._team_abbr = team_abbr
        self._year = league.current_date.year
        self._month = league.current_date.month
        self._refresh()

    def switch_team(self, team_abbr: str) -> None:
        self._team_abbr = team_abbr
        self._refresh()

    def refresh_from_league(self) -> None:
        """Re-render after game results have been written to the league."""
        self._refresh()

    # ------------------------------------------------------------------

    def _go_prev(self) -> None:
        if self._month == 1:
            self._month = 12
            self._year -= 1
        else:
            self._month -= 1
        self._refresh()

    def _go_next(self) -> None:
        if self._month == 12:
            self._month = 1
            self._year += 1
        else:
            self._month += 1
        self._refresh()

    def _refresh(self) -> None:
        if not self._league:
            return

        self._month_lbl.setText(
            datetime.date(self._year, self._month, 1).strftime("%B %Y")
        )

        # Clear grid
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        today = self._league.current_date

        # Build a date→game lookup for this team this month
        game_on: dict[datetime.date, ScheduledGame] = {}
        for g in self._league.schedule:
            if self._team_abbr in (g.home_abbr, g.away_abbr):
                if g.date.year == self._year and g.date.month == self._month:
                    game_on[g.date] = g

        # calendar.monthcalendar: list of weeks, each a list of 7 ints (0 = no day)
        # calendar starts weeks on Monday by default; we want Sunday first
        cal = calendar.Calendar(firstweekday=6)  # 6 = Sunday
        weeks = cal.monthdayscalendar(self._year, self._month)

        for row, week in enumerate(weeks):
            for col, day in enumerate(week):
                if day == 0:
                    # Empty cell outside this month
                    spacer = QFrame()
                    spacer.setStyleSheet(f"background: {_BG}; border: none;")
                    spacer.setMinimumSize(80, 70)
                    spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
                    self._grid_layout.addWidget(spacer, row, col)
                else:
                    d = datetime.date(self._year, self._month, day)
                    game = game_on.get(d)
                    opp_team = None
                    if game is not None:
                        opp_abbr = game.opponent_abbr(self._team_abbr)
                        opp_team = self._league.teams.get(opp_abbr)
                    cell = _GameCell(
                        day=day,
                        game=game,
                        team_abbr=self._team_abbr,
                        is_today=(d == today),
                        opp_team=opp_team,
                    )
                    cell.clicked.connect(self.game_clicked)
                    self._grid_layout.addWidget(cell, row, col)
