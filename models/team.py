from dataclasses import dataclass, field
from typing import List

from models.player import Player


@dataclass
class Team:
    name: str
    abbreviation: str
    primary_color: str
    secondary_color: str
    wins: int
    losses: int
    roster: List[Player] = field(default_factory=list)
    conference: str = "East"   # "East" | "West"
    division: str = "Atlantic"

    @property
    def record_display(self) -> str:
        return f"{self.wins}-{self.losses}"

    @property
    def starters(self) -> List[Player]:
        return [p for p in self.roster if p.is_starter]

    @property
    def bench(self) -> List[Player]:
        return [p for p in self.roster if not p.is_starter]
