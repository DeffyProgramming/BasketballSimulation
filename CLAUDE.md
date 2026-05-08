# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the app

```
python main.py
```

No build step. Requires PyQt6 (`pip install PyQt6`). No test suite exists.

## Persistence (currently disabled for testing)

Save/load is implemented but commented out in two places. To re-enable:
- `main.py`: swap `league = new_season(2024)` back to `league = load_league(save_path) or new_season(2024)`
- `ui/calendar_window.py`: uncomment the two `save_league(...)` calls in `_on_batch_done` and `_on_game_finished`

Save files live in `data/save/season_{year}.json`.

---

## Architecture

### Entry point and top-level window

`main.py` launches `CalendarWindow` (season mode) fullscreen with no OS title bar (`FramelessWindowHint` + `showFullScreen()`). `MainWindow` still exists as a standalone wrapper for direct game sim testing but is not used by default.

### UI layout

```
CalendarWindow  (QMainWindow — frameless fullscreen)
├── Header bar  (title + season label + team QComboBox + ✕ exit button)
├── SidebarWidget  (160px — "Calendar" / "Game Sim" / "Standings" nav buttons)
└── QStackedWidget
    ├── Page 0: CalendarWidget        (month-grid calendar with opponent logos)
    ├── Page 1: GameSimWidget
    │   ├── ScoreboardWidget          (logos, big scores, clock, quarter grid)
    │   ├── Team toggle bar           (Away / Home switches box score)
    │   ├── BoxScoreWidget            (QTableWidget, 12 rows + TOTALS)
    │   └── PlayByPlayWidget          (290px, scrolling event log + controls)
    ├── Page 2: GameDetailWidget      (pre/post game detail, simulate/watch buttons)
    └── Page 3: StandingsWidget       (East/West toggle, 16-column stats table)
```

`GameSimWidget` (`ui/game_sim_widget.py`) holds all game sim logic. Call `load_game(away, home)` to start a new game.

`SidebarWidget` emits `nav_requested(str)` — `"calendar"`, `"game_sim"`, or `"standings"`. The "Game Sim" button is disabled until a game is loaded; it stays enabled if the user navigates away mid-game, and is disabled when the user returns to the calendar after a game ends.

`CalendarWidget` cells use `_MiniLogo` (a `QPainter`-based `QWidget`) to render a circle with the opponent's team color and abbreviation. Size is responsive: `d = min(w,h) * 4 // 5`.

Dark theme (Catppuccin Mocha) applied via `CalendarWindow._apply_stylesheet()`. Colors: background `#1E1E2E`, text `#CDD6F4`, accent `#89B4FA`.

### Threading model

`GameEngine` (a `QThread`) pre-generates **all** game events before the UI processes any. It pushes `GameEvent` objects into a `queue.Queue`. A `QTimer` in `GameSimWidget` drains one event per tick via `_on_timer_tick()`.

`game_state.game_clock` reflects 0 by the time the UI starts (engine finished already). Always use `event.game_clock` in `_route_event`, not `game_state.game_clock`.

`game_state.is_final` must only be set on the UI thread (inside `_route_event` when `EVENT_GAME_END` fires). Setting it in the engine thread causes the scoreboard clock to freeze at 12:00 because `ScoreboardWidget.update_score` guards on `is_final`.

### Event flow

```
GameEngine._post(event)
  → event_queue.put(event)
  → GameSimWidget._on_timer_tick()
  → _route_event(event)
      applies event.stat_deltas     # (team_idx, player_idx, field, delta)
      syncs game_state.game_clock = event.game_clock
      updates scoreboard, box score, play-by-play
      on EVENT_GAME_END: sets game_state.is_final, emits game_finished signal
```

Stat deltas are applied on the main thread only — the engine never mutates `PlayerGameStats`.

### Headless simulation

`data/season_manager.simulate_game_headless(game, league)` runs a full game synchronously: starts a `GameEngine` QThread, blocks with `eng.wait()`, drains the queue, writes scores + player stats into the `ScheduledGame`, and updates team W/L. Safe to call from any context.

`CalendarWindow._BatchSimWorker` (a `QThread`) calls `simulate_game_headless` in a loop with progress signals. Always run batch headless sims on this worker — never on the UI thread.

### Sequential simulation rule

Before launching a live game, `CalendarWindow._on_simulate_requested` finds all unplayed `ScheduledGame`s with `date < target.date` (or same date with lower `game_id`) and passes them to `_BatchSimWorker`. This ensures no games are skipped.

### Season data

| File | Purpose |
|---|---|
| `models/schedule.py` | `ScheduledGame`, `LeagueState` dataclasses |
| `models/team.py` | `Team` — has `conference` ("East"/"West") and `division` fields |
| `data/all_teams.py` | 30 fictional teams; stats generated deterministically via `random.Random(abs(hash(abbr)) & 0xFFFFFF)` |
| `data/schedule_generator.py` | NBA 82-game schedule; cross-division counts use cyclic 5×5 matrix → exactly 82 games/team |
| `data/season_manager.py` | `new_season()`, `save_league()`, `load_league()`, `simulate_game_headless()` |

### Simulation parameters

`GameEngine._simulate_possession()` order of checks:
1. Turnover (`avg_to * 1.00`)
2. Non-shooting foul (6%) — FTs if defense in penalty (≥5 team fouls/quarter)
3. Charge / offensive foul (1.5%) — turnover
4. Shot selection — shooter chosen by **`scoring_usage` weight** (star players get proportionally more attempts)
5. Block check (`avg_block * 0.55`) — 30% of blocks → FTs
6. Shot accuracy → made or miss; and-one 5%; shooting foul on miss 10%; else `_award_rebound`
7. `_award_rebound`: 4% loose-ball foul, 27% OREB (recursive, `allow_oreb=False`), else DREB

Team fouls: `self._team_fouls[team][quarter_idx]`, reset each quarter. Never stored in `GameState`.
Possessions per quarter: `random.randint(42, 62)`. OT: 300s clock.

**Defensive pressure modifier** (applied at shot accuracy roll):
```python
_LEAGUE_AVG_DEF = 0.144   # avg(block_rating, steal_rating) averaged across a 5-man lineup
def_adv = self._def_factors[defense_idx] - _LEAGUE_AVG_DEF
effective_accuracy = accuracy * max(0.60, min(1.40, 1.0 - def_adv * 4.0))
```
Elite defenses suppress shot accuracy by ~18%; weak defenses allow a ~10% boost.

### Player data

`data/teams_data.py` — original two teams (Lakeside Lions / Riverside Ravens) for standalone mode.
`data/all_teams.py` — 30 season-mode teams. Roster order matters: indices 0–4 starters, 5–11 bench.

**`_stat()` formula** (`data/all_teams.py`): `center = lo + (hi - lo) * (star ** 2)`. The quadratic curve creates meaningful accuracy gaps across the 0.65–0.96 star range all 30 teams occupy.

**`scoring_usage`** formula: `max(0.08, s ** 4.0)` where `s = star * (1.0 if starter else 0.85)`. This is the weight used in `_select_shooter()` — elite scorers (s≈0.90) receive ~33% of team shot attempts; 5th starters (s≈0.65) receive ~9%.

`Player` fields that drive simulation:
- `two_pt_tendency` / `three_pt_tendency` — shot-type weight after shooter is selected (2PT vs 3PT split)
- `scoring_usage` — shot-selection weight determining how often a player is the shooter
- `two_pt_accuracy` / `three_pt_accuracy` — direct make probability
- `ft_accuracy`, `rebound_rating`, `assist_rating`, `steal_rating`, `block_rating`, `turnover_rating`

### Event constants

All `EVENT_*` constants defined in `simulation/game_state.py`. `EVENT_COLORS` in `ui/play_by_play_widget.py` maps them to Catppuccin display colors.
