import queue

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QFrame, QPushButton, QSizePolicy,
)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QFont

from models.player import PlayerGameStats
from simulation.game_engine import GameEngine
from simulation.game_state import (
    GameState, GameEvent,
    EVENT_TWO_MADE, EVENT_TWO_MISS, EVENT_THREE_MADE, EVENT_THREE_MISS,
    EVENT_FT_MADE, EVENT_FT_MISS, EVENT_REBOUND_OFF, EVENT_REBOUND_DEF,
    EVENT_TURNOVER, EVENT_STEAL, EVENT_BLOCK, EVENT_QUARTER_END, EVENT_GAME_END,
    EVENT_FOUL_SHOOTING, EVENT_FOUL_CHARGE, EVENT_FOUL_NON_SHOOTING, EVENT_FOUL_LOOSE_BALL,
)
from ui.scoreboard_widget import ScoreboardWidget
from ui.box_score_widget import BoxScoreWidget
from ui.play_by_play_widget import PlayByPlayWidget
from ui.sidebar_widget import SidebarWidget
from data.teams_data import get_default_matchup

BASE_TIMER_MS = 800
SPEED_STEPS = [0.25, 0.5, 1.0, 2.0, 5.0]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.game_state: GameState = None
        self.engine: GameEngine = None
        self.timer = QTimer(self)
        self.speed_idx: int = 2
        self.is_paused: bool = True
        self._game_started: bool = False
        self._away_btn: QPushButton = None
        self._home_btn: QPushButton = None

        self._apply_stylesheet()
        self._setup_game()
        self._build_ui()
        self._connect_signals()
        self._start_game()

    def _apply_stylesheet(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #1E1E2E;
                color: #CDD6F4;
            }
            QFrame[frameShape="4"] { color: #45475A; }
            QPushButton {
                background-color: #313244;
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QPushButton:hover { background-color: #45475A; }
            QPushButton:checked { background-color: #89B4FA; color: #1E1E2E; }
            QPushButton:disabled { color: #45475A; border-color: #313244; }
            QTableWidget {
                background-color: #181825;
                gridline-color: #313244;
                border: none;
                color: #CDD6F4;
            }
            QTableWidget::item:alternate { background-color: #1E1E2E; }
            QHeaderView::section {
                background-color: #313244;
                color: #89B4FA;
                padding: 4px;
                border: none;
                font-weight: bold;
            }
            QScrollArea { border: none; background-color: #1E1E2E; }
            QScrollBar:vertical {
                background: #181825;
                width: 8px;
                border-radius: 4px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: #45475A;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)

    def _setup_game(self) -> None:
        away, home = get_default_matchup()
        away_stats = [PlayerGameStats(player=p) for p in away.roster]
        home_stats = [PlayerGameStats(player=p) for p in home.roster]
        self.game_state = GameState(
            away_team=away,
            home_team=home,
            away_stats=away_stats,
            home_stats=home_stats,
        )
        self.engine = GameEngine(self.game_state, parent=self)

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

        self.sidebar = SidebarWidget()
        sidebar_sep = QFrame()
        sidebar_sep.setFrameShape(QFrame.Shape.VLine)
        sidebar_sep.setStyleSheet("background-color: #313244; max-width: 1px;")
        content.addWidget(self.sidebar)
        content.addWidget(sidebar_sep)

        center_panel = QWidget()
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)

        self.scoreboard = ScoreboardWidget()
        center_layout.addWidget(self.scoreboard)

        toggle_sep = QFrame()
        toggle_sep.setFrameShape(QFrame.Shape.HLine)
        toggle_sep.setStyleSheet("background-color: #313244; max-height: 1px;")
        center_layout.addWidget(toggle_sep)

        center_layout.addWidget(self._build_team_toggle_bar())

        self.box_score = BoxScoreWidget()
        center_layout.addWidget(self.box_score, stretch=1)

        pbp_sep = QFrame()
        pbp_sep.setFrameShape(QFrame.Shape.VLine)
        pbp_sep.setStyleSheet("background-color: #313244; max-width: 1px;")

        content.addWidget(center_panel, stretch=1)
        content.addWidget(pbp_sep)

        self.play_by_play = PlayByPlayWidget()
        content.addWidget(self.play_by_play)

        root.addLayout(content, stretch=1)

        self.scoreboard.initialize(self.game_state)
        self.box_score.initialize(self.game_state)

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

    def _build_team_toggle_bar(self) -> QWidget:
        bar = QWidget()
        bar.setFixedHeight(38)
        bar.setStyleSheet("background-color: #181825;")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(8)

        away = self.game_state.away_team
        home = self.game_state.home_team

        self._away_btn = QPushButton(f"{away.name} (Away)")
        self._away_btn.setCheckable(True)
        self._away_btn.setChecked(True)
        self._away_btn.clicked.connect(lambda: self._on_team_toggle(0))

        self._home_btn = QPushButton(f"{home.name} (Home)")
        self._home_btn.setCheckable(True)
        self._home_btn.setChecked(False)
        self._home_btn.clicked.connect(lambda: self._on_team_toggle(1))

        layout.addWidget(self._away_btn)
        layout.addWidget(self._home_btn)
        layout.addStretch()
        return bar

    def _connect_signals(self) -> None:
        self.timer.timeout.connect(self._on_timer_tick)
        self.play_by_play.pause_resume_requested.connect(self._on_pause_resume)
        self.play_by_play.slower_requested.connect(self._on_slower)
        self.play_by_play.faster_requested.connect(self._on_faster)

    def _start_game(self) -> None:
        # Start engine so events pre-generate in background; timer stays off until user clicks Start
        self.engine.start()

    def _on_timer_tick(self) -> None:
        try:
            event: GameEvent = self.engine.event_queue.get_nowait()
        except queue.Empty:
            return
        self._route_event(event)

    def _route_event(self, event: GameEvent) -> None:
        # Apply stat deltas to game_state (main thread only — no threading issue)
        for t_idx, p_idx, field, delta in event.stat_deltas:
            stats = self.game_state.away_stats if t_idx == 0 else self.game_state.home_stats
            stat = stats[p_idx]
            setattr(stat, field, getattr(stat, field) + delta)

        # Sync clock and scores from event snapshot (engine runs ahead; use event's values)
        self.game_state.game_clock = event.game_clock
        self.game_state.away_score = event.away_score_after
        self.game_state.home_score = event.home_score_after
        if event.points_scored > 0 and event.team_idx >= 0:
            q_idx = min(event.quarter - 1, 4)
            self.game_state.quarter_scores[event.team_idx][q_idx] += event.points_scored
        self.game_state.quarter = event.quarter

        # Update all displays
        self.play_by_play.add_event(event)
        self.scoreboard.update_score(self.game_state)
        self.box_score.refresh(self.game_state)

        if event.event_type == EVENT_QUARTER_END:
            next_q = event.quarter + 1
            self.scoreboard.set_quarter(next_q)
        elif event.event_type == EVENT_GAME_END:
            self.scoreboard.set_quarter(event.quarter, is_final=True)
            self.timer.stop()

    def _on_team_toggle(self, team_idx: int) -> None:
        if team_idx == 0:
            self._away_btn.setChecked(True)
            self._home_btn.setChecked(False)
        else:
            self._away_btn.setChecked(False)
            self._home_btn.setChecked(True)
        self.box_score.switch_team(team_idx, self.game_state)

    def _on_pause_resume(self) -> None:
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.timer.stop()
        else:
            self._game_started = True
            self.timer.start(self._get_timer_interval())
        self.play_by_play.update_pause_button(self.is_paused, self._game_started)

    def _on_slower(self) -> None:
        self.speed_idx = max(0, self.speed_idx - 1)
        if not self.is_paused:
            self.timer.stop()
            self.timer.start(self._get_timer_interval())
        self.play_by_play.update_speed_label(SPEED_STEPS[self.speed_idx])

    def _on_faster(self) -> None:
        self.speed_idx = min(len(SPEED_STEPS) - 1, self.speed_idx + 1)
        if not self.is_paused:
            self.timer.stop()
            self.timer.start(self._get_timer_interval())
        self.play_by_play.update_speed_label(SPEED_STEPS[self.speed_idx])

    def _get_timer_interval(self) -> int:
        return int(BASE_TIMER_MS / SPEED_STEPS[self.speed_idx])

    def closeEvent(self, event) -> None:
        self.engine.stop()
        self.engine.wait(2000)
        super().closeEvent(event)
