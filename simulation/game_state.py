from dataclasses import dataclass, field
from typing import List

from models.team import Team
from models.player import PlayerGameStats


EVENT_TWO_MADE    = "TWO_MADE"
EVENT_TWO_MISS    = "TWO_MISS"
EVENT_THREE_MADE  = "THREE_MADE"
EVENT_THREE_MISS  = "THREE_MISS"
EVENT_FT_MADE     = "FT_MADE"
EVENT_FT_MISS     = "FT_MISS"
EVENT_REBOUND_OFF = "REBOUND_OFF"
EVENT_REBOUND_DEF = "REBOUND_DEF"
EVENT_TURNOVER    = "TURNOVER"
EVENT_STEAL       = "STEAL"
EVENT_BLOCK             = "BLOCK"
EVENT_QUARTER_END       = "QUARTER_END"
EVENT_GAME_END          = "GAME_END"
EVENT_FOUL_SHOOTING     = "FOUL_SHOOTING"
EVENT_FOUL_CHARGE       = "FOUL_CHARGE"
EVENT_FOUL_NON_SHOOTING = "FOUL_NON_SHOOTING"
EVENT_FOUL_LOOSE_BALL   = "FOUL_LOOSE_BALL"


@dataclass
class GameEvent:
    event_type: str
    description: str
    team_idx: int           # 0=away, 1=home, -1=neutral
    player_idx: int         # index into team roster, -1 if not applicable
    points_scored: int
    game_clock: float       # seconds remaining in current quarter
    quarter: int
    stat_deltas: list = field(default_factory=list)  # (team_idx, player_idx, field, delta)
    away_score_after: int = 0
    home_score_after: int = 0


@dataclass
class GameState:
    away_team: Team
    home_team: Team
    away_stats: List[PlayerGameStats]
    home_stats: List[PlayerGameStats]
    away_score: int = 0
    home_score: int = 0
    quarter: int = 1
    game_clock: float = 720.0
    is_final: bool = False
    quarter_scores: List[List[int]] = field(
        default_factory=lambda: [[0] * 5, [0] * 5]
    )
    events: List[GameEvent] = field(default_factory=list)

    def get_active_stats(self, team_idx: int) -> List[PlayerGameStats]:
        stats = self.away_stats if team_idx == 0 else self.home_stats
        return [s for s in stats if s.player.is_starter]

    def format_clock(self) -> str:
        total = max(0, int(self.game_clock))
        return f"{total // 60}:{total % 60:02d}"

    def add_quarter_score(self, team_idx: int, points: int) -> None:
        q_idx = min(self.quarter - 1, 4)
        self.quarter_scores[team_idx][q_idx] += points
