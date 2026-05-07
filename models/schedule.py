import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class ScheduledGame:
    game_id: int
    date: datetime.date
    home_abbr: str
    away_abbr: str
    status: str = "scheduled"   # "scheduled" | "final"
    home_score: int = 0
    away_score: int = 0
    # {abbr: [{"name","pos","min","pts","reb","ast","stl","blk","to","fg_made","fg_att",
    #           "three_made","three_att","ft_made","ft_att","pf"}, ...]}
    player_stats: Dict[str, list] = field(default_factory=dict)

    def winner_abbr(self) -> Optional[str]:
        if self.status != "final":
            return None
        return self.home_abbr if self.home_score > self.away_score else self.away_abbr

    def result_for(self, team_abbr: str) -> Optional[str]:
        """Returns 'W' or 'L' for the given team, or None if not final."""
        if self.status != "final":
            return None
        if team_abbr == self.home_abbr:
            return "W" if self.home_score > self.away_score else "L"
        if team_abbr == self.away_abbr:
            return "W" if self.away_score > self.home_score else "L"
        return None

    def score_display(self) -> str:
        return f"{self.away_score}-{self.home_score}"

    def opponent_abbr(self, team_abbr: str) -> str:
        return self.away_abbr if team_abbr == self.home_abbr else self.home_abbr

    def is_home(self, team_abbr: str) -> bool:
        return team_abbr == self.home_abbr


@dataclass
class LeagueState:
    season_year: int
    teams: Dict[str, object]    # abbr -> Team
    schedule: List[ScheduledGame]
    current_date: datetime.date

    def team_games(self, abbr: str) -> List[ScheduledGame]:
        return [g for g in self.schedule if abbr in (g.home_abbr, g.away_abbr)]

    def games_on_date(self, date: datetime.date) -> List[ScheduledGame]:
        return [g for g in self.schedule if g.date == date]

    def record(self, abbr: str):
        wins = losses = 0
        for g in self.schedule:
            if g.status != "final":
                continue
            r = g.result_for(abbr)
            if r == "W":
                wins += 1
            elif r == "L":
                losses += 1
        return wins, losses
