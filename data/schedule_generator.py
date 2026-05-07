"""
NBA-style 82-game schedule generator.

Game count rules per team:
  - Own division (4 others):              4 games each = 16
  - Same conference, other 2 divisions:   3×4 + 2×3 per division pairing = 18+18 = 36
  - Other conference (15 teams):          2 games each = 30
  Total: 82

Cross-division assignment uses a cyclic 5x5 matrix (row+col mod 5 < 3 → 4 games, else 3)
so every team has exactly 3 four-game and 2 three-game opponents per other-division pairing,
giving 18 games per pairing × 2 pairings = 36 conference non-division games.

Season window: Oct 22 – Apr 13 (inclusive).
"""
import datetime
import random
from collections import defaultdict
from typing import Dict, List, Tuple

from models.schedule import ScheduledGame


# ---------------------------------------------------------------------------
# NBA structure
# ---------------------------------------------------------------------------

_SEASON_START = datetime.date(2024, 10, 22)
_SEASON_END = datetime.date(2025, 4, 13)

_CONFERENCES: Dict[str, Dict[str, List[str]]] = {
    "East": {
        "Atlantic":  ["BOB", "NYK", "PHI", "BRK", "TOR"],
        "Central":   ["CHI", "MIL", "CLE", "IND", "DET"],
        "Southeast": ["MIA", "ATL", "CHA", "ORL", "WAS"],
    },
    "West": {
        "Northwest": ["DEN", "OKC", "UTA", "POR", "MIN"],
        "Pacific":   ["LAL", "LAC", "GSW", "PHX", "SAC"],
        "Southwest": ["SAS", "HOU", "DAL", "MEM", "NOP"],
    },
}


# ---------------------------------------------------------------------------
# Build undirected matchup totals — each pair processed exactly once
# ---------------------------------------------------------------------------

def _build_matchup_totals() -> Dict[Tuple[str, str], int]:
    totals: Dict[Tuple[str, str], int] = {}

    for conf, divs in _CONFERENCES.items():
        div_names = list(divs.keys())

        # Own-division pairs: 4 games
        for div in div_names:
            teams = divs[div]
            for i, t1 in enumerate(teams):
                for t2 in teams[i + 1:]:
                    totals[tuple(sorted([t1, t2]))] = 4  # type: ignore[assignment]

        # Cross-division pairs within conference
        # Use cyclic 5×5 matrix: (row+col) % 5 < 3 → 4 games, else 3
        # This guarantees every team has 3 four-game and 2 three-game opponents
        # per cross-division pairing, giving exactly 18 games per pairing.
        for i, div1 in enumerate(div_names):
            for div2 in div_names[i + 1:]:
                teams1 = divs[div1]
                teams2 = divs[div2]
                for row, t1 in enumerate(teams1):
                    for col, t2 in enumerate(teams2):
                        games = 4 if (row + col) % 5 < 3 else 3
                        totals[tuple(sorted([t1, t2]))] = games  # type: ignore[assignment]

    # Other-conference pairs: 2 games
    east_teams = [t for teams in _CONFERENCES["East"].values() for t in teams]
    west_teams = [t for teams in _CONFERENCES["West"].values() for t in teams]
    for t1 in east_teams:
        for t2 in west_teams:
            totals[tuple(sorted([t1, t2]))] = 2  # type: ignore[assignment]

    return totals


# ---------------------------------------------------------------------------
# Convert undirected totals → directed (home, away) game list
# ---------------------------------------------------------------------------

def _expand_to_directed(
    totals: Dict[Tuple[str, str], int],
    rng: random.Random,
) -> List[Tuple[str, str]]:
    """
    For each undirected pair with total N games, split into home/away games.
    Even N: N/2 home for each side.
    Odd N: one side gets ceil(N/2) home games; chosen randomly.
    """
    directed: List[Tuple[str, str]] = []
    for (t1, t2), total in totals.items():
        home_t1 = total // 2
        home_t2 = total - home_t1
        # Randomly decide which team gets the extra home game on odd totals
        if rng.random() < 0.5:
            t1, t2 = t2, t1
        for _ in range(home_t1):
            directed.append((t1, t2))
        for _ in range(home_t2):
            directed.append((t2, t1))
    return directed


# ---------------------------------------------------------------------------
# Date assignment
# ---------------------------------------------------------------------------

def _all_season_dates() -> List[datetime.date]:
    dates: List[datetime.date] = []
    d = _SEASON_START
    while d <= _SEASON_END:
        dates.append(d)
        d += datetime.timedelta(days=1)
    return dates


def _assign_dates(
    matchups: List[Tuple[str, str]],
    rng: random.Random,
) -> List[Tuple[str, str, datetime.date]]:
    """
    Greedy date assignment.
    Hard constraint: no team plays twice on the same date.
    Soft target: ≤15 games league-wide per day.
    """
    dates = _all_season_dates()
    total_days = len(dates)

    games = list(matchups)
    rng.shuffle(games)

    date_game_count: Dict[datetime.date, int] = defaultdict(int)
    date_teams: Dict[datetime.date, set] = defaultdict(set)

    assigned: List[Tuple[str, str, datetime.date]] = []
    max_per_day = 15

    for home, away in games:
        placed = False
        candidate_indices = list(range(total_days))
        rng.shuffle(candidate_indices)

        for idx in candidate_indices:
            d = dates[idx]
            if date_game_count[d] >= max_per_day:
                continue
            if home in date_teams[d] or away in date_teams[d]:
                continue
            date_teams[d].add(home)
            date_teams[d].add(away)
            date_game_count[d] += 1
            assigned.append((home, away, d))
            placed = True
            break

        if not placed:
            # Relax cap as a fallback
            for d in dates:
                if home in date_teams[d] or away in date_teams[d]:
                    continue
                date_teams[d].add(home)
                date_teams[d].add(away)
                date_game_count[d] += 1
                assigned.append((home, away, d))
                placed = True
                break

        if not placed:
            raise RuntimeError(f"Could not place game {home} vs {away}")

    return assigned


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_schedule(season_year: int = 2024) -> List[ScheduledGame]:
    """Return a full 82-game-per-team schedule sorted by date."""
    rng = random.Random(season_year)
    totals = _build_matchup_totals()
    directed = _expand_to_directed(totals, rng)
    assigned = _assign_dates(directed, rng)
    assigned.sort(key=lambda x: x[2])

    return [
        ScheduledGame(game_id=gid, date=date, home_abbr=home, away_abbr=away)
        for gid, (home, away, date) in enumerate(assigned, start=1)
    ]
