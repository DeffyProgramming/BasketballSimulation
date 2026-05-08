import queue
import random
from typing import List, Optional

from PyQt6.QtCore import QThread, pyqtSignal

from models.player import PlayerGameStats
from simulation.game_state import (
    GameState, GameEvent,
    EVENT_TWO_MADE, EVENT_TWO_MISS, EVENT_THREE_MADE, EVENT_THREE_MISS,
    EVENT_FT_MADE, EVENT_FT_MISS, EVENT_REBOUND_OFF, EVENT_REBOUND_DEF,
    EVENT_TURNOVER, EVENT_STEAL, EVENT_BLOCK, EVENT_QUARTER_END, EVENT_GAME_END,
    EVENT_FOUL_SHOOTING, EVENT_FOUL_CHARGE, EVENT_FOUL_NON_SHOOTING, EVENT_FOUL_LOOSE_BALL,
)


def _abbr(name: str) -> str:
    parts = name.split()
    return f"{parts[0][0]}. {parts[-1]}" if len(parts) > 1 else name


# Possession target fractions per roster slot (indices 0-11)
_POSS_FRACS = [0.70, 0.68, 0.65, 0.63, 0.60,  # starters
               0.38, 0.35,                       # primary bench
               0.20, 0.17,                       # secondary bench
               0.08, 0.05,                       # tertiary bench
               0.02]                             # deep bench


class GameEngine(QThread):
    events_ready = pyqtSignal()

    def __init__(self, game_state: GameState, parent=None):
        super().__init__(parent)
        self.game_state = game_state
        self.event_queue: queue.Queue = queue.Queue()
        self._stop_requested = False
        self._possession_team = 0

        # Internal score tracking (not stored in game_state until main thread applies)
        self._away_score = 0
        self._home_score = 0

        # Lineup / substitution state
        self._lineups: list = [[], []]
        self._poss_played: list = [{}, {}]
        self._poss_targets: list = [{}, {}]
        self._available_subs: list = [[], []]
        self._minutes_this_q: list = [{}, {}]

        # Team foul counts per quarter [team][quarter_idx 0-4]
        self._team_fouls: list = [[0] * 5, [0] * 5]

    # ------------------------------------------------------------------ helpers

    def _in_penalty(self, team_idx: int) -> bool:
        q_idx = min(self.game_state.quarter - 1, 4)
        return self._team_fouls[team_idx][q_idx] >= 5

    def _increment_foul(self, team_idx: int) -> None:
        q_idx = min(self.game_state.quarter - 1, 4)
        self._team_fouls[team_idx][q_idx] += 1

    # ------------------------------------------------------------------ run

    def _defense_factor(self, team_stats: list) -> float:
        avg_blk = sum(s.player.block_rating for s in team_stats) / len(team_stats)
        avg_stl = sum(s.player.steal_rating for s in team_stats) / len(team_stats)
        return avg_blk * 0.5 + avg_stl * 0.5

    def run(self) -> None:
        est_total = 200  # rough total possessions for a full game
        self._init_lineups(est_total)
        self._def_factors = [
            self._defense_factor(self._lineups[0]),
            self._defense_factor(self._lineups[1]),
        ]

        for quarter in range(1, 5):
            if self._stop_requested:
                return
            self._simulate_quarter(quarter, clock=720.0)

        ot = 1
        while self._away_score == self._home_score and ot <= 3:
            if self._stop_requested:
                return
            self._simulate_quarter(4 + ot, clock=300.0)
            ot += 1

        if self._away_score == self._home_score:
            self._away_score += 1

        gs = self.game_state
        winner = gs.away_team if self._away_score > self._home_score else gs.home_team
        self._post(GameEvent(
            event_type=EVENT_GAME_END,
            description=(f"FINAL: {gs.away_team.abbreviation} {self._away_score} - "
                         f"{self._home_score} {gs.home_team.abbreviation}. {winner.name} win!"),
            team_idx=-1, player_idx=-1, points_scored=0,
            game_clock=0.0, quarter=gs.quarter,
            away_score_after=self._away_score,
            home_score_after=self._home_score,
        ))
        self.events_ready.emit()

    # ------------------------------------------------------------------ lineup management

    def _init_lineups(self, total_poss_est: int) -> None:
        for t in range(2):
            stats = self.game_state.away_stats if t == 0 else self.game_state.home_stats
            self._lineups[t] = list(stats[:5])
            self._available_subs[t] = list(stats[5:])
            for i, stat in enumerate(stats):
                noise = random.uniform(-0.04, 0.04)
                frac = _POSS_FRACS[i] if i < len(_POSS_FRACS) else 0.01
                self._poss_targets[t][id(stat)] = max(0, int((frac + noise) * total_poss_est))
                self._poss_played[t][id(stat)] = 0
            for stat in self._lineups[t]:
                self._minutes_this_q[t][id(stat)] = 0.0

    def _update_lineup(self, team_idx: int) -> None:
        lineup = self._lineups[team_idx]
        subs = self._available_subs[team_idx]
        if not subs:
            return
        for slot, stat in enumerate(lineup):
            played = self._poss_played[team_idx].get(id(stat), 0)
            target = self._poss_targets[team_idx].get(id(stat), 9999)
            if played >= target:
                sub = subs.pop(0)
                lineup[slot] = sub
                self._minutes_this_q[team_idx][id(sub)] = 0.0
                break

    # ------------------------------------------------------------------ quarter simulation

    def _simulate_quarter(self, quarter: int, clock: float) -> None:
        gs = self.game_state
        gs.quarter = quarter
        gs.game_clock = clock
        possessions = random.randint(42, 62)
        clock_per = clock / possessions

        # Reset per-quarter minute tracking and foul counts
        q_idx = min(quarter - 1, 4)
        self._team_fouls[0][q_idx] = 0
        self._team_fouls[1][q_idx] = 0
        for t in range(2):
            self._minutes_this_q[t] = {}
            for stat in self._lineups[t]:
                self._minutes_this_q[t][id(stat)] = 0.0

        for _ in range(possessions):
            if self._stop_requested:
                return
            self._update_lineup(0)
            self._update_lineup(1)

            offense = self._possession_team
            self._simulate_possession(offense, clock_per, allow_oreb=True)

            # Accrue minutes and possession counts for both teams' active players
            for t in range(2):
                for stat in self._lineups[t]:
                    sid = id(stat)
                    self._poss_played[t][sid] = self._poss_played[t].get(sid, 0) + 1
                    self._minutes_this_q[t][sid] = self._minutes_this_q[t].get(sid, 0.0) + (clock_per / 60.0)

            gs.game_clock = max(0.0, gs.game_clock - clock_per)
            self._possession_team = 1 - self._possession_team

        # Build minute deltas for QUARTER_END
        minute_deltas = []
        for t in range(2):
            stats = gs.away_stats if t == 0 else gs.home_stats
            for stat in stats:
                mins = self._minutes_this_q[t].get(id(stat), 0.0)
                if mins > 0.001:
                    idx = self._team_stat_idx(t, stat)
                    minute_deltas.append((t, idx, 'minutes', mins))

        self._post(GameEvent(
            event_type=EVENT_QUARTER_END,
            description=(f"--- End of {'Q' + str(quarter) if quarter <= 4 else 'OT' + str(quarter - 4)}"
                         f" | {gs.away_team.abbreviation} {self._away_score}"
                         f" - {self._home_score} {gs.home_team.abbreviation} ---"),
            team_idx=-1, player_idx=-1, points_scored=0,
            game_clock=0.0, quarter=quarter,
            stat_deltas=minute_deltas,
            away_score_after=self._away_score,
            home_score_after=self._home_score,
        ))
        self.events_ready.emit()

    # ------------------------------------------------------------------ free throws

    def _simulate_free_throws(self, offense_idx: int, shooter: PlayerGameStats,
                              num_fts: int) -> None:
        gs = self.game_state
        sh_idx = self._team_stat_idx(offense_idx, shooter)
        for i in range(num_fts):
            made = random.random() < shooter.player.ft_accuracy
            if made:
                if offense_idx == 0:
                    self._away_score += 1
                else:
                    self._home_score += 1
            deltas = [(offense_idx, sh_idx, 'ft_att', 1)]
            if made:
                deltas += [(offense_idx, sh_idx, 'ft_made', 1),
                           (offense_idx, sh_idx, 'points', 1)]
            self._post(GameEvent(
                event_type=EVENT_FT_MADE if made else EVENT_FT_MISS,
                description=(f"{_abbr(shooter.player.name)} "
                             f"{'makes' if made else 'misses'} "
                             f"free throw {i + 1} of {num_fts}."),
                team_idx=offense_idx, player_idx=sh_idx,
                points_scored=1 if made else 0,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=deltas,
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))

    # ------------------------------------------------------------------ possession simulation

    def _simulate_possession(self, offense_idx: int, clock_per: float, allow_oreb: bool) -> None:
        gs = self.game_state
        defense_idx = 1 - offense_idx
        offense_stats = self._lineups[offense_idx]
        defense_stats = self._lineups[defense_idx]
        off_team = gs.away_team if offense_idx == 0 else gs.home_team

        # --- Turnover check ---
        avg_to = sum(s.player.turnover_rating for s in offense_stats) / len(offense_stats)
        if random.random() < avg_to * 1.00:
            ball_handler = random.choice(offense_stats)
            bh_idx = self._team_stat_idx(offense_idx, ball_handler)
            avg_steal = sum(s.player.steal_rating for s in defense_stats) / len(defense_stats)
            if random.random() < avg_steal:
                stealer = self._weighted_choice(defense_stats, lambda s: s.player.steal_rating)
                st_idx = self._team_stat_idx(defense_idx, stealer)
                self._post(GameEvent(
                    event_type=EVENT_STEAL,
                    description=f"{_abbr(stealer.player.name)} steals from {_abbr(ball_handler.player.name)}!",
                    team_idx=defense_idx, player_idx=st_idx, points_scored=0,
                    game_clock=gs.game_clock, quarter=gs.quarter,
                    stat_deltas=[
                        (defense_idx, st_idx, 'steals', 1),
                        (offense_idx, bh_idx, 'turnovers', 1),
                    ],
                    away_score_after=self._away_score,
                    home_score_after=self._home_score,
                ))
            else:
                self._post(GameEvent(
                    event_type=EVENT_TURNOVER,
                    description=f"{_abbr(ball_handler.player.name)} turns it over.",
                    team_idx=offense_idx, player_idx=bh_idx, points_scored=0,
                    game_clock=gs.game_clock, quarter=gs.quarter,
                    stat_deltas=[(offense_idx, bh_idx, 'turnovers', 1)],
                    away_score_after=self._away_score,
                    home_score_after=self._home_score,
                ))
            return

        # --- Non-shooting foul (~8% per possession) ---
        if random.random() < 0.06:
            fouler = self._weighted_choice(defense_stats, lambda s: s.player.block_rating)
            foulee = random.choice(offense_stats)
            f_idx = self._team_stat_idx(defense_idx, fouler)
            fl_idx = self._team_stat_idx(offense_idx, foulee)
            self._increment_foul(defense_idx)
            in_penalty = self._in_penalty(defense_idx)
            penalty_text = " (Penalty)" if in_penalty else ""
            self._post(GameEvent(
                event_type=EVENT_FOUL_NON_SHOOTING,
                description=f"Foul on {_abbr(fouler.player.name)}{penalty_text}.",
                team_idx=defense_idx, player_idx=f_idx, points_scored=0,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=[(defense_idx, f_idx, 'personal_fouls', 1)],
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))
            if in_penalty:
                self._simulate_free_throws(offense_idx, foulee, 2)
            return

        # --- Charge / offensive foul (~1.5% per possession) ---
        if random.random() < 0.015:
            charger = self._select_shooter(offense_stats)
            ch_idx = self._team_stat_idx(offense_idx, charger)
            self._post(GameEvent(
                event_type=EVENT_FOUL_CHARGE,
                description=f"Charge! {_abbr(charger.player.name)} called for an offensive foul.",
                team_idx=offense_idx, player_idx=ch_idx, points_scored=0,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=[(offense_idx, ch_idx, 'turnovers', 1)],
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))
            return

        # --- Select shooter & shot type ---
        shooter = self._select_shooter(offense_stats)
        sh_idx = self._team_stat_idx(offense_idx, shooter)
        shot_type = ("THREE"
                     if random.random() < (shooter.player.three_pt_tendency /
                                           (shooter.player.two_pt_tendency + shooter.player.three_pt_tendency + 1e-9))
                     else "TWO")

        # --- Block check ---
        avg_block = sum(s.player.block_rating for s in defense_stats) / len(defense_stats)
        if random.random() < avg_block * 0.55:
            blocker = self._weighted_choice(defense_stats, lambda s: s.player.block_rating)
            bl_idx = self._team_stat_idx(defense_idx, blocker)

            # 30% of blocks are actually block fouls
            if random.random() < 0.30:
                self._increment_foul(defense_idx)
                ft_count = 3 if shot_type == "THREE" else 2
                self._post(GameEvent(
                    event_type=EVENT_FOUL_SHOOTING,
                    description=(f"Blocking foul on {_abbr(blocker.player.name)}. "
                                 f"{_abbr(shooter.player.name)} shoots {ft_count} free throws."),
                    team_idx=defense_idx, player_idx=bl_idx, points_scored=0,
                    game_clock=gs.game_clock, quarter=gs.quarter,
                    stat_deltas=[
                        (defense_idx, bl_idx, 'personal_fouls', 1),
                        (offense_idx, sh_idx, 'fg_att', 1),
                    ],
                    away_score_after=self._away_score,
                    home_score_after=self._home_score,
                ))
                self._simulate_free_throws(offense_idx, shooter, ft_count)
                return

            # Clean block
            self._post(GameEvent(
                event_type=EVENT_BLOCK,
                description=f"{_abbr(blocker.player.name)} blocks {_abbr(shooter.player.name)}'s shot!",
                team_idx=defense_idx, player_idx=bl_idx, points_scored=0,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=[
                    (defense_idx, bl_idx, 'blocks', 1),
                    (offense_idx, sh_idx, 'fg_att', 1),
                ],
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))
            self._award_rebound(offense_idx, offense_stats, defense_stats, clock_per, allow_oreb)
            return

        # --- Shot accuracy roll ---
        accuracy = (shooter.player.three_pt_accuracy if shot_type == "THREE"
                    else shooter.player.two_pt_accuracy)
        _LEAGUE_AVG_DEF = 0.144
        def_adv = self._def_factors[defense_idx] - _LEAGUE_AVG_DEF
        effective_accuracy = accuracy * max(0.60, min(1.40, 1.0 - def_adv * 4.0))
        made = random.random() < effective_accuracy
        pts = (3 if shot_type == "THREE" else 2) if made else 0

        if made:
            if offense_idx == 0:
                self._away_score += pts
            else:
                self._home_score += pts

            assister = self._select_assister(offense_stats, shooter)
            assist_text = ""
            deltas = []
            if shot_type == "THREE":
                deltas = [(offense_idx, sh_idx, 'fg_att', 1),
                          (offense_idx, sh_idx, 'fg_made', 1),
                          (offense_idx, sh_idx, 'three_att', 1),
                          (offense_idx, sh_idx, 'three_made', 1),
                          (offense_idx, sh_idx, 'points', pts)]
            else:
                deltas = [(offense_idx, sh_idx, 'fg_att', 1),
                          (offense_idx, sh_idx, 'fg_made', 1),
                          (offense_idx, sh_idx, 'points', pts)]
            if assister:
                ast_idx = self._team_stat_idx(offense_idx, assister)
                deltas.append((offense_idx, ast_idx, 'assists', 1))
                assist_text = f" (Ast: {_abbr(assister.player.name)})"

            verb = "hits a 3-pointer" if shot_type == "THREE" else "scores"
            self._post(GameEvent(
                event_type=EVENT_THREE_MADE if shot_type == "THREE" else EVENT_TWO_MADE,
                description=(f"{_abbr(shooter.player.name)} {verb}!{assist_text}"
                             f" | {gs.away_team.abbreviation} {self._away_score}"
                             f"-{self._home_score} {gs.home_team.abbreviation}"),
                team_idx=offense_idx, player_idx=sh_idx, points_scored=pts,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=deltas,
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))

            # And-one (~5% of makes)
            if random.random() < 0.05:
                self._increment_foul(defense_idx)
                self._post(GameEvent(
                    event_type=EVENT_FOUL_SHOOTING,
                    description=f"And-one! {_abbr(shooter.player.name)} is fouled on the make.",
                    team_idx=defense_idx, player_idx=-1, points_scored=0,
                    game_clock=gs.game_clock, quarter=gs.quarter,
                    stat_deltas=[],
                    away_score_after=self._away_score,
                    home_score_after=self._home_score,
                ))
                self._simulate_free_throws(offense_idx, shooter, 1)

        else:
            miss_type = "three-pointer" if shot_type == "THREE" else "shot"
            if shot_type == "THREE":
                miss_deltas = [(offense_idx, sh_idx, 'fg_att', 1),
                               (offense_idx, sh_idx, 'three_att', 1)]
            else:
                miss_deltas = [(offense_idx, sh_idx, 'fg_att', 1)]

            # Shooting foul on miss (~10% of misses)
            if random.random() < 0.10:
                self._increment_foul(defense_idx)
                ft_count = 3 if shot_type == "THREE" else 2
                self._post(GameEvent(
                    event_type=EVENT_FOUL_SHOOTING,
                    description=(f"Shooting foul on {_abbr(shooter.player.name)}'s "
                                 f"{miss_type}. Shoots {ft_count} free throws."),
                    team_idx=defense_idx, player_idx=-1, points_scored=0,
                    game_clock=gs.game_clock, quarter=gs.quarter,
                    stat_deltas=miss_deltas,
                    away_score_after=self._away_score,
                    home_score_after=self._home_score,
                ))
                self._simulate_free_throws(offense_idx, shooter, ft_count)
                return

            # Normal miss
            self._post(GameEvent(
                event_type=EVENT_THREE_MISS if shot_type == "THREE" else EVENT_TWO_MISS,
                description=f"{_abbr(shooter.player.name)} misses the {miss_type}.",
                team_idx=offense_idx, player_idx=sh_idx, points_scored=0,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=miss_deltas,
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))
            self._award_rebound(offense_idx, offense_stats, defense_stats, clock_per, allow_oreb)

    # ------------------------------------------------------------------ rebound

    def _award_rebound(self, offense_idx: int, offense_stats, defense_stats,
                       clock_per: float, allow_oreb: bool) -> None:
        gs = self.game_state
        defense_idx = 1 - offense_idx

        # Loose ball foul (~4% of rebound situations)
        if allow_oreb and random.random() < 0.04:
            foul_team_idx = random.choice([offense_idx, defense_idx])
            victim_idx = 1 - foul_team_idx
            fouler = self._weighted_choice(
                self._lineups[foul_team_idx], lambda s: s.player.rebound_rating
            )
            f_idx = self._team_stat_idx(foul_team_idx, fouler)
            self._increment_foul(foul_team_idx)
            in_penalty = self._in_penalty(foul_team_idx)
            penalty_text = " (Penalty)" if in_penalty else ""
            self._post(GameEvent(
                event_type=EVENT_FOUL_LOOSE_BALL,
                description=f"Loose ball foul on {_abbr(fouler.player.name)}{penalty_text}.",
                team_idx=foul_team_idx, player_idx=f_idx, points_scored=0,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=[(foul_team_idx, f_idx, 'personal_fouls', 1)],
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))
            if in_penalty:
                victim_stats = self._lineups[victim_idx]
                ft_shooter = max(victim_stats, key=lambda s: s.player.ft_accuracy)
                self._simulate_free_throws(victim_idx, ft_shooter, 2)
            return

        if allow_oreb and random.random() < 0.27:
            rebounder = self._weighted_choice(offense_stats, lambda s: s.player.rebound_rating)
            rb_idx = self._team_stat_idx(offense_idx, rebounder)
            self._post(GameEvent(
                event_type=EVENT_REBOUND_OFF,
                description=f"{_abbr(rebounder.player.name)} grabs the offensive rebound.",
                team_idx=offense_idx, player_idx=rb_idx, points_scored=0,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=[(offense_idx, rb_idx, 'rebounds', 1)],
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))
            self._simulate_possession(offense_idx, clock_per, allow_oreb=False)
        else:
            rebounder = self._weighted_choice(defense_stats, lambda s: s.player.rebound_rating)
            rb_idx = self._team_stat_idx(defense_idx, rebounder)
            self._post(GameEvent(
                event_type=EVENT_REBOUND_DEF,
                description=f"{_abbr(rebounder.player.name)} pulls down the defensive rebound.",
                team_idx=defense_idx, player_idx=rb_idx, points_scored=0,
                game_clock=gs.game_clock, quarter=gs.quarter,
                stat_deltas=[(defense_idx, rb_idx, 'rebounds', 1)],
                away_score_after=self._away_score,
                home_score_after=self._home_score,
            ))

    # ------------------------------------------------------------------ selection helpers

    def _select_shooter(self, team_stats: List[PlayerGameStats]) -> PlayerGameStats:
        weights = [s.player.scoring_usage for s in team_stats]
        return random.choices(team_stats, weights=weights, k=1)[0]

    def _select_assister(self, team_stats: List[PlayerGameStats],
                         shooter: PlayerGameStats) -> Optional[PlayerGameStats]:
        candidates = [s for s in team_stats if s is not shooter]
        if not candidates:
            return None
        if random.random() < 0.62:  # NBA teams assist on ~60-65% of made baskets
            return self._weighted_choice(candidates, lambda s: s.player.assist_rating)
        return None

    def _weighted_choice(self, items: list, key_fn) -> object:
        weights = [key_fn(item) for item in items]
        total = sum(weights)
        if total == 0:
            return random.choice(items)
        return random.choices(items, weights=weights, k=1)[0]

    def _team_stat_idx(self, team_idx: int, stat: PlayerGameStats) -> int:
        roster = self.game_state.away_stats if team_idx == 0 else self.game_state.home_stats
        for i, s in enumerate(roster):
            if s is stat:
                return i
        return -1

    def _post(self, event: GameEvent) -> None:
        self.game_state.events.append(event)
        self.event_queue.put(event)

    def stop(self) -> None:
        self._stop_requested = True
