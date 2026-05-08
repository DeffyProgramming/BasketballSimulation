from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QFrame, QLabel,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from models.schedule import LeagueState

_COLS = ["#", "Team", "W", "L", "PCT", "GB",
         "PPG", "OPP", "+/-", "RPG", "APG", "SPG", "BPG", "TOV", "FG%", "3P%"]

_BG      = "#1E1E2E"
_SURFACE = "#181825"
_ACCENT  = "#89B4FA"
_TEXT    = "#CDD6F4"
_MUTED   = "#6C7086"
_OVERLAY = "#313244"
_GREEN   = "#A6E3A1"
_RED     = "#F38BA8"
_GOLD    = "#F9E2AF"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _win_pct(abbr: str, league: LeagueState) -> float:
    w, l = league.record(abbr)
    return w / (w + l) if (w + l) > 0 else 0.0


def _games_back(team_abbr: str, leader_abbr: str, league: LeagueState) -> str:
    if team_abbr == leader_abbr:
        return "—"
    lw, ll = league.record(leader_abbr)
    tw, tl = league.record(team_abbr)
    gb = ((lw - tw) + (tl - ll)) / 2
    return f"{gb:.1f}" if gb != int(gb) else str(int(gb))


def _team_stats(abbr: str, league: LeagueState) -> dict:
    games = [g for g in league.schedule
             if g.status == "final" and abbr in (g.home_abbr, g.away_abbr)]
    n = len(games)
    if n == 0:
        return {"gp": 0, "ppg": 0.0, "opp": 0.0, "diff": 0.0,
                "rpg": 0.0, "apg": 0.0, "spg": 0.0, "bpg": 0.0,
                "topg": 0.0, "fg_pct": 0.0, "3p_pct": 0.0}

    pts_for     = sum(g.home_score if g.home_abbr == abbr else g.away_score for g in games)
    pts_against = sum(g.away_score if g.home_abbr == abbr else g.home_score for g in games)

    reb = ast = stl = blk = tov = 0
    fg_made = fg_att = three_made = three_att = 0
    for g in games:
        for ps in g.player_stats.get(abbr, []):
            reb        += ps["reb"];   ast  += ps["ast"];   stl       += ps["stl"]
            blk        += ps["blk"];   tov  += ps["to"]
            fg_made    += ps["fg_made"];    fg_att    += ps["fg_att"]
            three_made += ps["three_made"]; three_att += ps["three_att"]

    return {
        "gp":    n,
        "ppg":   pts_for / n,
        "opp":   pts_against / n,
        "diff":  (pts_for - pts_against) / n,
        "rpg":   reb / n,
        "apg":   ast / n,
        "spg":   stl / n,
        "bpg":   blk / n,
        "topg":  tov / n,
        "fg_pct":  (fg_made / fg_att)       if fg_att   else 0.0,
        "3p_pct":  (three_made / three_att) if three_att else 0.0,
    }


def _conf_teams_sorted(conf: str, league: LeagueState) -> list:
    abbrs = [a for a, t in league.teams.items() if t.conference == conf]
    abbrs.sort(key=lambda a: (-_win_pct(a, league), -league.record(a)[0], league.teams[a].name))
    return abbrs


# ---------------------------------------------------------------------------
# Widget
# ---------------------------------------------------------------------------

class StandingsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._league: LeagueState = None
        self._conf = "East"
        self._build_ui()

    # ------------------------------------------------------------------ build

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(8)

        # Toggle row
        toggle_row = QHBoxLayout()
        toggle_row.setSpacing(6)

        self._east_btn = QPushButton("Eastern Conference")
        self._east_btn.setCheckable(True)
        self._east_btn.setChecked(True)
        self._east_btn.setFixedHeight(32)
        self._east_btn.clicked.connect(lambda: self._set_conf("East"))

        self._west_btn = QPushButton("Western Conference")
        self._west_btn.setCheckable(True)
        self._west_btn.setChecked(False)
        self._west_btn.setFixedHeight(32)
        self._west_btn.clicked.connect(lambda: self._set_conf("West"))

        toggle_row.addWidget(self._east_btn)
        toggle_row.addWidget(self._west_btn)
        toggle_row.addStretch()
        root.addLayout(toggle_row)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {_OVERLAY}; max-height: 1px;")
        root.addWidget(sep)

        # Table
        self._table = QTableWidget(0, len(_COLS))
        self._table.setHorizontalHeaderLabels(_COLS)
        self._table.setAlternatingRowColors(True)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._table.verticalHeader().setVisible(False)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for c in range(len(_COLS)):
            if c != 1:
                self._table.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self._table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {_SURFACE};
                gridline-color: {_OVERLAY};
                border: none;
                color: {_TEXT};
                font-size: 11px;
            }}
            QTableWidget::item:alternate {{ background-color: {_BG}; }}
            QHeaderView::section {{
                background-color: {_OVERLAY};
                color: {_ACCENT};
                padding: 6px 4px;
                border: none;
                font-weight: bold;
                font-size: 11px;
            }}
            QScrollBar:vertical {{
                background: {_SURFACE}; width: 8px; border-radius: 4px; margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: #45475A; border-radius: 4px; min-height: 20px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        """)
        root.addWidget(self._table, stretch=1)

    # ------------------------------------------------------------------ public

    def load(self, league: LeagueState) -> None:
        self._league = league
        self._refresh()

    # ------------------------------------------------------------------ private

    def _set_conf(self, conf: str) -> None:
        self._conf = conf
        self._east_btn.setChecked(conf == "East")
        self._west_btn.setChecked(conf == "West")
        if self._league:
            self._refresh()

    def _refresh(self) -> None:
        if not self._league:
            return

        teams_sorted = _conf_teams_sorted(self._conf, self._league)
        leader = teams_sorted[0] if teams_sorted else None

        self._table.setRowCount(len(teams_sorted))
        self._table.setRowCount(len(teams_sorted))

        for rank, abbr in enumerate(teams_sorted, start=1):
            team = self._league.teams[abbr]
            w, l = self._league.record(abbr)
            gp = w + l
            pct = f"{w / gp:.3f}".lstrip("0") if gp > 0 else "—"
            gb  = _games_back(abbr, leader, self._league)
            st  = _team_stats(abbr, self._league)

            diff_str = f"+{st['diff']:.1f}" if st["diff"] > 0 else f"{st['diff']:.1f}"
            diff_color = _GREEN if st["diff"] > 0 else (_RED if st["diff"] < 0 else _MUTED)

            vals = [
                str(rank),
                team.name,
                str(w),
                str(l),
                pct,
                gb,
                f"{st['ppg']:.1f}",
                f"{st['opp']:.1f}",
                diff_str if gp > 0 else "—",
                f"{st['rpg']:.1f}",
                f"{st['apg']:.1f}",
                f"{st['spg']:.1f}",
                f"{st['bpg']:.1f}",
                f"{st['topg']:.1f}",
                f"{st['fg_pct']:.1%}" if gp > 0 else "—",
                f"{st['3p_pct']:.1%}" if gp > 0 else "—",
            ]

            for c, val in enumerate(vals):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                if c == 1:  # Team name — left-align, gold for leader
                    item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                    if rank == 1:
                        item.setForeground(QColor(_GOLD))
                elif c == 8 and gp > 0:  # +/- column
                    item.setForeground(QColor(diff_color))

                self._table.setItem(rank - 1, c, item)

        # Row height — let rows be a bit taller for readability
        for r in range(self._table.rowCount()):
            self._table.setRowHeight(r, 36)
