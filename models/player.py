from dataclasses import dataclass, field
from enum import Enum


class Position(Enum):
    PG = "PG"
    SG = "SG"
    SF = "SF"
    PF = "PF"
    C = "C"


@dataclass
class Player:
    name: str
    position: Position
    jersey_number: int
    is_starter: bool
    two_pt_tendency: float
    three_pt_tendency: float
    two_pt_accuracy: float
    three_pt_accuracy: float
    ft_accuracy: float
    rebound_rating: float
    assist_rating: float
    steal_rating: float
    block_rating: float
    turnover_rating: float
    scoring_usage: float = 1.0


@dataclass
class PlayerGameStats:
    player: Player
    minutes: float = 0.0
    points: int = 0
    rebounds: int = 0
    assists: int = 0
    steals: int = 0
    blocks: int = 0
    turnovers: int = 0
    fg_made: int = 0
    fg_att: int = 0
    three_made: int = 0
    three_att: int = 0
    ft_made: int = 0
    ft_att: int = 0
    personal_fouls: int = 0

    def fg_display(self) -> str:
        return f"{self.fg_made}-{self.fg_att}"

    def three_display(self) -> str:
        return f"{self.three_made}-{self.three_att}"

    def ft_display(self) -> str:
        return f"{self.ft_made}-{self.ft_att}"

    def minutes_display(self) -> str:
        total_seconds = int(self.minutes * 60)
        return f"{total_seconds // 60}:{total_seconds % 60:02d}"
