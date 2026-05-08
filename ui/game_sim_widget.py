"""
GameSimWidget — self-contained game simulation panel (no window chrome, no sidebar).

Embed this in any QMainWindow or QWidget.  Call load_game(away, home) to start a
new game; the game_finished signal fires when the game ends.
"""
import queue

from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QFrame, QPushButton,
)
from PyQt6.QtCore import QTimer, pyqtSignal

from models.player import PlayerGameStats
from models.team import Team
from simulation.game_engine import GameEngine
from simulation.game_state import (
    GameState, GameEvent,
    EVENT_QUARTER_END, EVENT_GAME_END,
)
from ui.scoreboard_widget import ScoreboardWidget
from ui.box_score_widget import BoxScoreWidget
from ui.play_by_play_widget import PlayByPlayWidget

BASE_TIMER_MS = 800
SPEED_STEPS = [0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0]


class GameSimWidget(QWidget):
    game_finished = pyqtSignal(int, int, dict)   # (away_score, home_score, player_stats)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.game_state: GameState = None
        self.engine: GameEngine = None
        self.timer = QTimer(self)
        self.speed_idx: int = 2
        self.is_paused: bool = True
        self._game_started: bool = False
        self._away_btn: QPushButton = None
        self._home_btn: QPushButton = None

        self._build_ui()
        self._connect_signals()

    # ------------------------------------------------------------------ build

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Center: scoreboard + team toggle + box score
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)

        self.scoreboard = ScoreboardWidget()
        center_layout.addWidget(self.scoreboard)

        toggle_sep = QFrame()
        toggle_sep.setFrameShape(QFrame.Shape.HLine)
        toggle_sep.setStyleSheet("background-color: #313244; max-height: 1px;")
        center_layout.addWidget(toggle_sep)

        # Team toggle bar (buttons created with placeholder text; updated in load_game)
        self._toggle_bar = QWidget()
        self._toggle_bar.setFixedHeight(38)
        self._toggle_bar.setStyleSheet("background-color: #181825;")
        from PyQt6.QtWidgets import QHBoxLayout as _HL
        tbar_layout = _HL(self._toggle_bar)
        tbar_layout.setContentsMargins(12, 4, 12, 4)
        tbar_layout.setSpacing(8)
        self._away_btn = QPushButton("Away Team")
        self._away_btn.setCheckable(True)
        self._away_btn.setChecked(True)
        self._away_btn.clicked.connect(lambda: self._on_team_toggle(0))
        self._home_btn = QPushButton("Home Team")
        self._home_btn.setCheckable(True)
        self._home_btn.setChecked(False)
        self._home_btn.clicked.connect(lambda: self._on_team_toggle(1))
        tbar_layout.addWidget(self._away_btn)
        tbar_layout.addWidget(self._home_btn)
        tbar_layout.addStretch()
        center_layout.addWidget(self._toggle_bar)

        self.box_score = BoxScoreWidget()
        center_layout.addWidget(self.box_score, stretch=1)

        root.addWidget(center, stretch=1)

        pbp_sep = QFrame()
        pbp_sep.setFrameShape(QFrame.Shape.VLine)
        pbp_sep.setStyleSheet("background-color: #313244; max-width: 1px;")
        root.addWidget(pbp_sep)

        self.play_by_play = PlayByPlayWidget()
        root.addWidget(self.play_by_play)

    def _connect_signals(self) -> None:
        self.timer.timeout.connect(self._on_timer_tick)
        self.play_by_play.pause_resume_requested.connect(self._on_pause_resume)
        self.play_by_play.slower_requested.connect(self._on_slower)
        self.play_by_play.faster_requested.connect(self._on_faster)

    # ------------------------------------------------------------------ public API

    def load_game(self, away_team: Team, home_team: Team) -> None:
        """Reset all state and prepare a new game (timer starts paused)."""
        # Stop any running game
        self.timer.stop()
        if self.engine is not None and self.engine.isRunning():
            self.engine.stop()
            self.engine.wait(2000)

        # Reset control state
        self.speed_idx = 2
        self.is_paused = True
        self._game_started = False

        # Build new game state and engine
        away_stats = [PlayerGameStats(player=p) for p in away_team.roster]
        home_stats = [PlayerGameStats(player=p) for p in home_team.roster]
        self.game_state = GameState(
            away_team=away_team,
            home_team=home_team,
            away_stats=away_stats,
            home_stats=home_stats,
        )
        self.engine = GameEngine(self.game_state, parent=self)

        # Reset widgets
        self._away_btn.setText(f"{away_team.name} (Away)")
        self._away_btn.setChecked(True)
        self._home_btn.setText(f"{home_team.name} (Home)")
        self._home_btn.setChecked(False)

        self.scoreboard.initialize(self.game_state)
        self.scoreboard.set_quarter(1)
        self.box_score.initialize(self.game_state)
        self.play_by_play.reset()

        # Pre-generate all events in the background; timer stays off until user clicks Start
        self.engine.start()

    def stop_engine(self) -> None:
        """Stop the engine cleanly (call from parent closeEvent)."""
        self.timer.stop()
        if self.engine is not None:
            self.engine.stop()
            self.engine.wait(2000)

    # ------------------------------------------------------------------ event handling

    def _on_timer_tick(self) -> None:
        try:
            event: GameEvent = self.engine.event_queue.get_nowait()
        except queue.Empty:
            return
        self._route_event(event)

    def _route_event(self, event: GameEvent) -> None:
        for t_idx, p_idx, field, delta in event.stat_deltas:
            stats = self.game_state.away_stats if t_idx == 0 else self.game_state.home_stats
            stat = stats[p_idx]
            setattr(stat, field, getattr(stat, field) + delta)

        self.game_state.game_clock = event.game_clock
        self.game_state.away_score = event.away_score_after
        self.game_state.home_score = event.home_score_after
        if event.points_scored > 0 and event.team_idx >= 0:
            q_idx = min(event.quarter - 1, 4)
            self.game_state.quarter_scores[event.team_idx][q_idx] += event.points_scored
        self.game_state.quarter = event.quarter

        self.play_by_play.add_event(event)
        self.scoreboard.update_score(self.game_state)
        self.box_score.refresh(self.game_state)

        if event.event_type == EVENT_QUARTER_END:
            self.scoreboard.set_quarter(event.quarter + 1)
        elif event.event_type == EVENT_GAME_END:
            self.game_state.is_final = True
            self.scoreboard.set_quarter(event.quarter, is_final=True)
            self.timer.stop()
            self._emit_game_finished()

    # ------------------------------------------------------------------ controls

    def _on_team_toggle(self, team_idx: int) -> None:
        if team_idx == 0:
            self._away_btn.setChecked(True)
            self._home_btn.setChecked(False)
        else:
            self._away_btn.setChecked(False)
            self._home_btn.setChecked(True)
        if self.game_state:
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

    def _emit_game_finished(self) -> None:
        from data.season_manager import _POS_STR
        def _row(stat) -> dict:
            p = stat.player
            return {
                "name": p.name, "pos": _POS_STR[p.position],
                "min": round(stat.minutes, 1), "pts": stat.points,
                "reb": stat.rebounds, "ast": stat.assists,
                "stl": stat.steals, "blk": stat.blocks, "to": stat.turnovers,
                "fg_made": stat.fg_made, "fg_att": stat.fg_att,
                "three_made": stat.three_made, "three_att": stat.three_att,
                "ft_made": stat.ft_made, "ft_att": stat.ft_att,
                "pf": stat.personal_fouls,
            }
        gs = self.game_state
        player_stats = {
            gs.away_team.abbreviation: [_row(s) for s in gs.away_stats],
            gs.home_team.abbreviation: [_row(s) for s in gs.home_stats],
        }
        self.game_finished.emit(gs.away_score, gs.home_score, player_stats)
