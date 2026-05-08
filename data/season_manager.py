"""
Season persistence and headless game simulation.

save_league  / load_league  — JSON round-trip for LeagueState
new_season                  — create a fresh 2024-25 season
simulate_game_headless      — run a game without UI, write results into ScheduledGame
"""
import datetime
import json
import os
import queue
from typing import Optional

from models.player import Player, PlayerGameStats, Position
from models.team import Team
from models.schedule import LeagueState, ScheduledGame
from data.all_teams import get_teams_dict
from data.schedule_generator import generate_schedule


_SAVE_DIR = os.path.join(os.path.dirname(__file__), "save")
_POS_STR = {Position.PG: "PG", Position.SG: "SG", Position.SF: "SF",
            Position.PF: "PF", Position.C: "C"}
_POS_FROM_STR = {v: k for k, v in _POS_STR.items()}

# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------

def _player_to_dict(p: Player) -> dict:
    return {
        "name": p.name,
        "position": _POS_STR[p.position],
        "jersey_number": p.jersey_number,
        "is_starter": p.is_starter,
        "two_pt_tendency": p.two_pt_tendency,
        "three_pt_tendency": p.three_pt_tendency,
        "two_pt_accuracy": p.two_pt_accuracy,
        "three_pt_accuracy": p.three_pt_accuracy,
        "ft_accuracy": p.ft_accuracy,
        "rebound_rating": p.rebound_rating,
        "assist_rating": p.assist_rating,
        "steal_rating": p.steal_rating,
        "block_rating": p.block_rating,
        "turnover_rating": p.turnover_rating,
    }


def _player_from_dict(d: dict) -> Player:
    return Player(
        name=d["name"],
        position=_POS_FROM_STR[d["position"]],
        jersey_number=d["jersey_number"],
        is_starter=d["is_starter"],
        two_pt_tendency=d["two_pt_tendency"],
        three_pt_tendency=d["three_pt_tendency"],
        two_pt_accuracy=d["two_pt_accuracy"],
        three_pt_accuracy=d["three_pt_accuracy"],
        ft_accuracy=d["ft_accuracy"],
        rebound_rating=d["rebound_rating"],
        assist_rating=d["assist_rating"],
        steal_rating=d["steal_rating"],
        block_rating=d["block_rating"],
        turnover_rating=d["turnover_rating"],
    )


def _team_to_dict(t: Team) -> dict:
    return {
        "name": t.name,
        "abbreviation": t.abbreviation,
        "primary_color": t.primary_color,
        "secondary_color": t.secondary_color,
        "wins": t.wins,
        "losses": t.losses,
        "conference": t.conference,
        "division": t.division,
        "roster": [_player_to_dict(p) for p in t.roster],
    }


def _team_from_dict(d: dict) -> Team:
    return Team(
        name=d["name"],
        abbreviation=d["abbreviation"],
        primary_color=d["primary_color"],
        secondary_color=d["secondary_color"],
        wins=d["wins"],
        losses=d["losses"],
        conference=d["conference"],
        division=d["division"],
        roster=[_player_from_dict(p) for p in d["roster"]],
    )


def _game_to_dict(g: ScheduledGame) -> dict:
    return {
        "game_id": g.game_id,
        "date": g.date.isoformat(),
        "home_abbr": g.home_abbr,
        "away_abbr": g.away_abbr,
        "status": g.status,
        "home_score": g.home_score,
        "away_score": g.away_score,
        "player_stats": g.player_stats,
    }


def _game_from_dict(d: dict) -> ScheduledGame:
    return ScheduledGame(
        game_id=d["game_id"],
        date=datetime.date.fromisoformat(d["date"]),
        home_abbr=d["home_abbr"],
        away_abbr=d["away_abbr"],
        status=d["status"],
        home_score=d["home_score"],
        away_score=d["away_score"],
        player_stats=d.get("player_stats", {}),
    )


# ---------------------------------------------------------------------------
# Public save/load
# ---------------------------------------------------------------------------

def save_league(league: LeagueState, path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = {
        "season_year": league.season_year,
        "current_date": league.current_date.isoformat(),
        "teams": {abbr: _team_to_dict(t) for abbr, t in league.teams.items()},
        "schedule": [_game_to_dict(g) for g in league.schedule],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_league(path: str) -> Optional[LeagueState]:
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return LeagueState(
        season_year=data["season_year"],
        current_date=datetime.date.fromisoformat(data["current_date"]),
        teams={abbr: _team_from_dict(td) for abbr, td in data["teams"].items()},
        schedule=[_game_from_dict(g) for g in data["schedule"]],
    )


def new_season(year: int = 2024) -> LeagueState:
    teams = get_teams_dict()
    for team in teams.values():
        team.wins = 0
        team.losses = 0
    schedule = generate_schedule(year)
    return LeagueState(
        season_year=year,
        teams=teams,
        schedule=schedule,
        current_date=schedule[0].date,  # Oct 22
    )


def default_save_path(year: int = 2024) -> str:
    return os.path.join(_SAVE_DIR, f"season_{year}.json")


# ---------------------------------------------------------------------------
# Headless simulation
# ---------------------------------------------------------------------------

def simulate_game_headless(game: ScheduledGame, league: LeagueState) -> None:
    """
    Run a full game synchronously (no UI).  Mutates *game* in-place:
    sets status="final", home_score, away_score, and player_stats.
    Also increments win/loss counts on the Team objects in league.teams.
    """
    # Import here to avoid circular import at module load
    from simulation.game_state import GameState, EVENT_GAME_END
    from simulation.game_engine import GameEngine

    away_team = league.teams[game.away_abbr]
    home_team = league.teams[game.home_abbr]

    away_stats = [PlayerGameStats(player=p) for p in away_team.roster]
    home_stats = [PlayerGameStats(player=p) for p in home_team.roster]

    gs = GameState(
        away_team=away_team,
        home_team=home_team,
        away_stats=away_stats,
        home_stats=home_stats,
    )

    # Run engine in a thread and block until it finishes
    eng = GameEngine(gs)
    eng.start()
    eng.wait()  # blocks until QThread.run() returns

    # Drain all events; the GAME_END event carries final scores
    final_away = 0
    final_home = 0
    while True:
        try:
            ev = eng.event_queue.get_nowait()
            if ev.event_type == EVENT_GAME_END:
                final_away = ev.away_score_after
                final_home = ev.home_score_after
                # Apply all stat deltas accumulated in events
            # Apply stat deltas for this event
            for t_idx, p_idx, field, delta in ev.stat_deltas:
                stats = away_stats if t_idx == 0 else home_stats
                stat = stats[p_idx]
                setattr(stat, field, getattr(stat, field) + delta)
        except queue.Empty:
            break

    game.away_score = final_away
    game.home_score = final_home
    game.status = "final"

    # Store player stats in the game record
    def _stat_row(stat: PlayerGameStats) -> dict:
        p = stat.player
        return {
            "name": p.name,
            "pos": _POS_STR[p.position],
            "min": round(stat.minutes, 1),
            "pts": stat.points,
            "reb": stat.rebounds,
            "ast": stat.assists,
            "stl": stat.steals,
            "blk": stat.blocks,
            "to":  stat.turnovers,
            "fg_made": stat.fg_made,
            "fg_att":  stat.fg_att,
            "three_made": stat.three_made,
            "three_att":  stat.three_att,
            "ft_made": stat.ft_made,
            "ft_att":  stat.ft_att,
            "pf": stat.personal_fouls,
        }

    game.player_stats = {
        game.away_abbr: [_stat_row(s) for s in away_stats],
        game.home_abbr: [_stat_row(s) for s in home_stats],
    }

    # Update team win/loss record
    if final_away > final_home:
        away_team.wins += 1
        home_team.losses += 1
    else:
        home_team.wins += 1
        away_team.losses += 1
