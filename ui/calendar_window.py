"""
CalendarWindow — single top-level window for season mode.

Contains a QStackedWidget with two pages:
  Page 0: Calendar view  (CalendarWidget + team selector)
  Page 1: Game Sim view  (GameSimWidget)

The sidebar (always visible) provides navigation between pages.
"""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QFrame, QStackedWidget, QPushButton,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

from models.schedule import LeagueState, ScheduledGame
from ui.calendar_widget import CalendarWidget
from ui.game_sim_widget import GameSimWidget
from ui.sidebar_widget import SidebarWidget
from ui.game_detail_widget import GameDetailWidget
from ui.standings_widget import StandingsWidget

# Catppuccin palette
_BG      = "#1E1E2E"
_SURFACE = "#181825"
_ACCENT  = "#89B4FA"
_TEXT    = "#CDD6F4"
_MUTED   = "#6C7086"
_SEP     = "#313244"


# ---------------------------------------------------------------------------
# Background batch-simulation worker
# ---------------------------------------------------------------------------

class _BatchSimWorker(QThread):
    progress = pyqtSignal(int, int)   # (done, total)
    finished = pyqtSignal()

    def __init__(self, games: list, league: LeagueState, parent=None):
        super().__init__(parent)
        self._games = games
        self._league = league

    def run(self) -> None:
        from data.season_manager import simulate_game_headless
        for i, game in enumerate(self._games):
            simulate_game_headless(game, self._league)
            self.progress.emit(i + 1, len(self._games))
        self.finished.emit()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sorted_teams(league: LeagueState) -> list:
    conf_order = {"East": 0, "West": 1}
    div_order  = {"Atlantic": 0, "Central": 1, "Southeast": 2,
                  "Northwest": 0, "Pacific": 1, "Southwest": 2}
    items = [
        (abbr, team.name, team.conference, team.division)
        for abbr, team in league.teams.items()
    ]
    items.sort(key=lambda x: (conf_order.get(x[2], 9), div_order.get(x[3], 9), x[1]))
    return [(abbr, f"{name} ({abbr})") for abbr, name, _, _ in items]


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class CalendarWindow(QMainWindow):
    def __init__(self, league: LeagueState, save_path: str, parent=None):
        super().__init__(parent)
        self._league = league
        self._save_path = save_path
        self._game_active = False
        self._pending_game: ScheduledGame = None
        self._batch_worker: _BatchSimWorker = None

        default_abbr = sorted(league.teams.keys())[0]
        self._team_abbr: str = default_abbr

        self.setWindowTitle("Basketball Simulation — Season Mode")
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint)
        self._apply_stylesheet()
        self._build_ui()
        self._calendar.load(league, self._team_abbr)
        self._update_status()

    # ------------------------------------------------------------------ style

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
            QComboBox {
                background-color: #313244; color: #CDD6F4;
                border: 1px solid #45475A; border-radius: 4px;
                padding: 4px 8px; min-width: 200px;
            }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView {
                background-color: #313244; color: #CDD6F4;
                selection-background-color: #45475A;
            }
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
            QStatusBar { background-color: #181825; color: #6C7086; font-size: 11px; }
        """)

    # ------------------------------------------------------------------ layout

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())
        root.addWidget(self._h_sep())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self._sidebar = SidebarWidget()
        self._sidebar.nav_requested.connect(self._on_nav)
        body.addWidget(self._sidebar)
        body.addWidget(self._v_sep())

        self._stacked = QStackedWidget()

        # Page 0 — calendar view
        self._calendar = CalendarWidget()
        self._calendar.game_clicked.connect(self._on_game_clicked)
        self._stacked.addWidget(self._calendar)

        # Page 1 — game sim view
        self._game_sim = GameSimWidget()
        self._game_sim.game_finished.connect(self._on_game_finished)
        self._stacked.addWidget(self._game_sim)

        # Page 2 — game detail view (replaces GameActionDialog)
        self._game_detail = GameDetailWidget()
        self._game_detail.simulate_requested.connect(self._on_headless_all)
        self._game_detail.watch_live_requested.connect(self._on_simulate_requested)
        self._game_detail.back_requested.connect(self._switch_to_calendar)
        self._stacked.addWidget(self._game_detail)

        # Page 3 — standings view
        self._standings = StandingsWidget()
        self._stacked.addWidget(self._standings)

        body.addWidget(self._stacked, stretch=1)
        root.addLayout(body, stretch=1)

        self.statusBar().setFixedHeight(28)

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setFixedHeight(54)
        header.setStyleSheet(f"background-color: {_SURFACE};")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(16, 0, 16, 0)

        self._title_lbl = QLabel("Basketball Simulation")
        self._title_lbl.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self._title_lbl.setStyleSheet(f"color: {_ACCENT};")
        layout.addWidget(self._title_lbl)

        layout.addStretch()

        self._subtitle_lbl = QLabel("Season 2024-25")
        self._subtitle_lbl.setFont(QFont("Segoe UI", 10))
        self._subtitle_lbl.setStyleSheet(f"color: {_MUTED};")
        layout.addWidget(self._subtitle_lbl)

        layout.addSpacing(16)

        team_lbl = QLabel("Team:")
        team_lbl.setStyleSheet(f"color: {_MUTED}; font-size: 11px;")
        layout.addWidget(team_lbl)

        self._team_combo = QComboBox()
        teams = _sorted_teams(self._league)
        self._combo_abbrs = []
        for abbr, display in teams:
            self._team_combo.addItem(display)
            self._combo_abbrs.append(abbr)
        if self._team_abbr in self._combo_abbrs:
            self._team_combo.setCurrentIndex(self._combo_abbrs.index(self._team_abbr))
        self._team_combo.currentIndexChanged.connect(self._on_team_changed)
        layout.addWidget(self._team_combo)

        layout.addSpacing(16)

        exit_btn = QPushButton("✕")
        exit_btn.setFixedSize(32, 32)
        exit_btn.setToolTip("Exit")
        exit_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #6C7086;
                border: none;
                border-radius: 4px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #F38BA8; color: #1E1E2E; }
            QPushButton:pressed { background-color: #E06C8A; color: #1E1E2E; }
        """)
        exit_btn.clicked.connect(self.close)
        layout.addWidget(exit_btn)

        return header

    def _h_sep(self) -> QFrame:
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {_SEP}; max-height: 1px;")
        return sep

    def _v_sep(self) -> QFrame:
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet(f"background-color: {_SEP}; max-width: 1px;")
        return sep

    # ------------------------------------------------------------------ navigation

    def _on_nav(self, name: str) -> None:
        if name == "calendar":
            # If the game has ended, clear active state (nothing to return to)
            if self._game_active:
                game_done = (
                    self._game_sim.game_state is not None
                    and self._game_sim.game_state.is_final
                )
                if game_done:
                    self._game_active = False
                    self._sidebar.set_game_sim_enabled(False)
            self._stacked.setCurrentIndex(0)
            self._sidebar.set_active("calendar")
            self._subtitle_lbl.setText("Season 2024-25")
            self._team_combo.setVisible(True)
        elif name == "game_sim" and self._game_active:
            self._stacked.setCurrentIndex(1)
            self._sidebar.set_active("game_sim")
        elif name == "standings":
            self._standings.load(self._league)
            self._stacked.setCurrentIndex(3)
            self._sidebar.set_active("standings")
            self._subtitle_lbl.setText("Standings 2024-25")
            self._team_combo.setVisible(False)

    def _switch_to_calendar(self) -> None:
        self._stacked.setCurrentIndex(0)
        self._sidebar.set_active("calendar")
        self._subtitle_lbl.setText("Season 2024-25")
        self._team_combo.setVisible(True)

    def _switch_to_game_sim(self, away_name: str, home_name: str) -> None:
        self._stacked.setCurrentIndex(1)
        self._sidebar.set_active("game_sim")
        self._subtitle_lbl.setText(f"{away_name}  @  {home_name}")
        self._team_combo.setVisible(False)

    # ------------------------------------------------------------------ calendar slots

    def _on_team_changed(self, idx: int) -> None:
        self._team_abbr = self._combo_abbrs[idx]
        self._calendar.switch_team(self._team_abbr)
        self._update_status()

    def _on_game_clicked(self, game: ScheduledGame) -> None:
        away = self._league.teams[game.away_abbr]
        home = self._league.teams[game.home_abbr]
        self._game_detail.load_game(game, self._league)
        self._stacked.setCurrentIndex(2)
        self._sidebar.set_active(None)
        self._subtitle_lbl.setText(f"{away.name}  @  {home.name}")
        self._team_combo.setVisible(False)

    # ------------------------------------------------------------------ simulation

    def _on_simulate_requested(self, game: ScheduledGame) -> None:
        prior_games = [
            g for g in self._league.schedule
            if g.status != "final"
            and (g.date < game.date or (g.date == game.date and g.game_id < game.game_id))
        ]
        if prior_games:
            self._run_batch_headless(prior_games, then_launch=game)
        else:
            self._launch_live_game(game)

    def _on_headless_all(self, game: ScheduledGame) -> None:
        games_to_sim = [
            g for g in self._league.schedule
            if g.status != "final"
            and (g.date < game.date or (g.date == game.date and g.game_id <= game.game_id))
        ]
        self._switch_to_calendar()
        if games_to_sim:
            self._run_batch_headless(games_to_sim, then_launch=None)

    def _run_batch_headless(self, games: list, then_launch) -> None:
        total = len(games)
        self._calendar.setEnabled(False)
        label = "previous " if then_launch is not None else ""
        self.statusBar().showMessage(f"  Simulating {total} {label}game(s)...")

        self._batch_worker = _BatchSimWorker(games, self._league, parent=self)
        self._batch_worker.progress.connect(
            lambda done, t: self.statusBar().showMessage(
                f"  Simulating {label}games... {done}/{t}"
            )
        )
        self._batch_worker.finished.connect(lambda: self._on_batch_done(then_launch))
        self._batch_worker.start()

    def _on_batch_done(self, game_to_launch) -> None:
        self._calendar.setEnabled(True)

        if game_to_launch is not None:
            self._league.current_date = game_to_launch.date
        else:
            remaining = [g for g in self._league.schedule if g.status != "final"]
            if remaining:
                self._league.current_date = remaining[0].date

        # save_league(self._league, self._save_path)  # persistence disabled

        self._calendar.refresh_from_league()
        self._update_status()
        if game_to_launch is not None:
            self._launch_live_game(game_to_launch)

    def _launch_live_game(self, game: ScheduledGame) -> None:
        away = self._league.teams[game.away_abbr]
        home = self._league.teams[game.home_abbr]
        self._pending_game = game

        self._game_sim.load_game(away, home)
        self._game_active = True
        self._sidebar.set_game_sim_enabled(True)
        self._switch_to_game_sim(away.name, home.name)

    def _on_game_finished(
        self, away_score: int, home_score: int, player_stats: dict
    ) -> None:
        game = self._pending_game
        game.away_score = away_score
        game.home_score = home_score
        game.status = "final"
        game.player_stats = player_stats

        away_team = self._league.teams[game.away_abbr]
        home_team = self._league.teams[game.home_abbr]
        if away_score > home_score:
            away_team.wins += 1
            home_team.losses += 1
        else:
            home_team.wins += 1
            away_team.losses += 1

        remaining = [g for g in self._league.schedule if g.status != "final"]
        if remaining:
            self._league.current_date = remaining[0].date

        # save_league(self._league, self._save_path)  # persistence disabled

        # Stay on the game sim view — user navigates back via sidebar "Calendar" button
        self._calendar.refresh_from_league()
        self._update_status()

    # ------------------------------------------------------------------ status

    def _conference_rank(self) -> str:
        team = self._league.teams[self._team_abbr]
        conf = team.conference
        conf_abbrs = [a for a, t in self._league.teams.items() if t.conference == conf]

        def win_pct(abbr):
            w, l = self._league.record(abbr)
            return w / (w + l) if (w + l) > 0 else 0.0

        ranked = sorted(conf_abbrs, key=win_pct, reverse=True)
        rank = ranked.index(self._team_abbr) + 1

        if 11 <= (rank % 100) <= 13:
            suffix = "th"
        else:
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(rank % 10, "th")

        return f"{rank}{suffix} in {conf}"

    def _update_status(self) -> None:
        team = self._league.teams.get(self._team_abbr)
        if not team:
            return
        w, l = self._league.record(self._team_abbr)
        rank_str = self._conference_rank()
        cd = self._league.current_date
        date_str = f"{cd.strftime('%B')} {cd.day}, {cd.year}"
        self.statusBar().showMessage(
            f"  {team.name}  ·  {w}-{l}  ·  {rank_str}  ·  {date_str}"
        )

    # ------------------------------------------------------------------ cleanup

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        self._game_sim.stop_engine()
        if self._batch_worker and self._batch_worker.isRunning():
            self._batch_worker.wait(3000)
        super().closeEvent(event)
