"""
30 fictional teams for season mode.
Player stats are generated deterministically per team using a seeded RNG
so each new season always produces the same rosters.
"""
import random
from models.player import Player, Position
from models.team import Team


# ---------------------------------------------------------------------------
# Position stat templates  (lo, hi) per attribute
# ---------------------------------------------------------------------------
_T = {
    "PG": dict(
        three_frac=(0.38, 0.65),
        two_acc=(0.37, 0.56),   three_acc=(0.28, 0.50),
        ft_acc=(0.65, 0.94),
        reb=(0.12, 0.38),  ast=(0.28, 0.72),
        stl=(0.08, 0.28),  blk=(0.01, 0.09),  to=(0.07, 0.18),
    ),
    "SG": dict(
        three_frac=(0.42, 0.70),
        two_acc=(0.37, 0.55),   three_acc=(0.29, 0.52),
        ft_acc=(0.66, 0.94),
        reb=(0.10, 0.36),  ast=(0.14, 0.48),
        stl=(0.07, 0.25),  blk=(0.01, 0.08),  to=(0.07, 0.17),
    ),
    "SF": dict(
        three_frac=(0.28, 0.58),
        two_acc=(0.41, 0.63),   three_acc=(0.26, 0.49),
        ft_acc=(0.55, 0.88),
        reb=(0.20, 0.58),  ast=(0.12, 0.46),
        stl=(0.05, 0.22),  blk=(0.02, 0.16),  to=(0.07, 0.19),
    ),
    "PF": dict(
        three_frac=(0.12, 0.42),
        two_acc=(0.42, 0.67),   three_acc=(0.19, 0.46),
        ft_acc=(0.45, 0.82),
        reb=(0.30, 0.68),  ast=(0.07, 0.32),
        stl=(0.03, 0.20),  blk=(0.04, 0.28),  to=(0.08, 0.19),
    ),
    "C": dict(
        three_frac=(0.02, 0.14),
        two_acc=(0.46, 0.72),   three_acc=(0.16, 0.36),
        ft_acc=(0.42, 0.80),
        reb=(0.42, 0.82),  ast=(0.03, 0.22),
        stl=(0.02, 0.16),  blk=(0.10, 0.50),  to=(0.09, 0.21),
    ),
}

_POS_MAP = {
    "PG": Position.PG, "SG": Position.SG, "SF": Position.SF,
    "PF": Position.PF, "C": Position.C,
}


def _stat(rng, lo, hi, star):
    """Return a stat value within [lo, hi] biased toward hi by star (0–1)."""
    center = lo + (hi - lo) * (star ** 2)
    noise  = (hi - lo) * 0.08
    val = center + rng.uniform(-noise, noise)
    return round(max(lo * 0.85, min(hi * 1.05, val)), 2)


def _make_player(rng, name, pos_str, num, is_starter, star):
    t = _T[pos_str]
    pos = _POS_MAP[pos_str]
    # Bench players are penalised ~15%
    s = star * (1.0 if is_starter else 0.85)
    three_frac = _stat(rng, *t["three_frac"], s)
    two_frac = round(1.0 - three_frac, 2)
    scoring_usage = round(max(0.08, s ** 4.0), 2)
    return Player(
        name=name,
        position=pos,
        jersey_number=num,
        is_starter=is_starter,
        two_pt_tendency=two_frac,
        three_pt_tendency=three_frac,
        two_pt_accuracy=_stat(rng, *t["two_acc"], s),
        three_pt_accuracy=_stat(rng, *t["three_acc"], s),
        ft_accuracy=_stat(rng, *t["ft_acc"], s),
        rebound_rating=_stat(rng, *t["reb"], s),
        assist_rating=_stat(rng, *t["ast"], s),
        steal_rating=_stat(rng, *t["stl"], s),
        block_rating=_stat(rng, *t["blk"], s),
        turnover_rating=_stat(rng, *t["to"], 1.0 - s * 0.5),  # low star = higher TO
        scoring_usage=scoring_usage,
    )


def _build(name, abbr, primary, secondary, conf, div, wins, losses, roster_def):
    rng = random.Random(abs(hash(abbr)) & 0xFFFFFF)
    roster = [_make_player(rng, n, pos, num, start, star)
              for n, pos, num, start, star in roster_def]
    return Team(
        name=name, abbreviation=abbr,
        primary_color=primary, secondary_color=secondary,
        wins=wins, losses=losses, roster=roster,
        conference=conf, division=div,
    )


# ---------------------------------------------------------------------------
# Team definitions
# (name, abbr, primary, secondary, conf, div, wins, losses, roster_def)
# roster_def row: (player_name, pos, jersey, is_starter, star_level 0–1)
# ---------------------------------------------------------------------------

def _all_teams():
    teams = []

    # ── EASTERN CONFERENCE ──────────────────────────────────────────────────

    # Atlantic
    teams.append(_build("Boston Bobcats", "BOB", "#007A33", "#BA9A00", "East", "Atlantic", 31, 14, [
        ("Calvin Harper",  "PG",  1, True,  0.91),
        ("Devon Ellis",    "SG",  3, True,  0.85),
        ("Marcus Reeves",  "SF", 11, True,  0.88),
        ("Terrence Boyd",  "PF", 42, True,  0.80),
        ("Antoine Shaw",   "C",  50, True,  0.86),
        ("Leon Price",     "PG",  7, False, 0.65),
        ("Ray Hollis",     "SG", 23, False, 0.60),
        ("Chris Norris",   "SF", 15, False, 0.62),
        ("Devon Banks",    "PF", 34, False, 0.58),
        ("Kirk Owens",     "C",  55, False, 0.55),
        ("Nate Vance",     "PG",  6, False, 0.50),
        ("Troy Watts",     "SF", 18, False, 0.47),
    ]))

    teams.append(_build("New York Knights", "NYK", "#003FA5", "#F58426", "East", "Atlantic", 24, 21, [
        ("Isaiah Grant",   "PG",  4, True,  0.83),
        ("Jordan Cole",    "SG", 14, True,  0.79),
        ("Malik Stone",    "SF", 22, True,  0.82),
        ("Darius Bell",    "PF", 31, True,  0.75),
        ("Earl Foster",    "C",  00, True,  0.77),
        ("Quincy Holt",    "PG",  8, False, 0.62),
        ("Brendan Cross",  "SG", 24, False, 0.58),
        ("Victor Page",    "SF", 16, False, 0.60),
        ("James Sims",     "PF", 35, False, 0.55),
        ("Marcus Dean",    "C",  44, False, 0.52),
        ("Corey Nash",     "PG",  2, False, 0.48),
        ("Andre Webb",     "PF", 33, False, 0.45),
    ]))

    teams.append(_build("Philadelphia Phantoms", "PHI", "#C4122F", "#1C4DA0", "East", "Atlantic", 27, 18, [
        ("DeShawn Ford",   "PG",  3, True,  0.87),
        ("Marcus Hill",    "SG", 13, True,  0.84),
        ("Devon Cross",    "SF", 24, True,  0.80),
        ("Ray Simmons",    "PF", 33, True,  0.76),
        ("Earl Dean",      "C",  45, True,  0.82),
        ("Dante Nash",     "PG",  5, False, 0.64),
        ("Aaron King",     "SG", 22, False, 0.61),
        ("Quincy Marsh",   "SF", 10, False, 0.59),
        ("Luke Riley",     "PF", 41, False, 0.55),
        ("Sam Owens",      "C",  50, False, 0.53),
        ("Nate Coleman",   "PG",  6, False, 0.49),
        ("Victor Hunt",    "SF", 20, False, 0.44),
    ]))

    teams.append(_build("Brooklyn Bridges", "BRK", "#1D1D1D", "#F0F0F0", "East", "Atlantic", 20, 25, [
        ("Terrell Fox",    "PG", 11, True,  0.80),
        ("Jamal Knox",     "SG",  5, True,  0.76),
        ("Rico Ward",      "SF", 21, True,  0.73),
        ("Cedric Holmes",  "PF", 34, True,  0.70),
        ("Deon Carter",    "C",  00, True,  0.74),
        ("Leon Fields",    "PG",  7, False, 0.59),
        ("Marcus Dunn",    "SG", 25, False, 0.56),
        ("Tyrone Blake",   "SF", 17, False, 0.54),
        ("Craig Payne",    "PF", 43, False, 0.51),
        ("Eric Wells",     "C",  55, False, 0.48),
        ("Shane Murray",   "PG",  2, False, 0.44),
        ("Drew Gibson",    "SG", 30, False, 0.41),
    ]))

    teams.append(_build("Toronto Thunder", "TOR", "#6B3FA0", "#C4A003", "East", "Atlantic", 22, 23, [
        ("Amir Hassan",    "PG",  1, True,  0.84),
        ("Jaylen Cross",   "SG", 14, True,  0.80),
        ("Curtis Webb",    "SF", 23, True,  0.77),
        ("Bryan Shaw",     "PF", 32, True,  0.72),
        ("Rodney Kim",     "C",  44, True,  0.78),
        ("Preston Carr",   "PG",  8, False, 0.62),
        ("Dwight Moss",    "SG", 26, False, 0.59),
        ("Felix Grant",    "SF", 15, False, 0.57),
        ("Alvin Pope",     "PF", 35, False, 0.53),
        ("Wesley Stone",   "C",  50, False, 0.50),
        ("Harold Fox",     "PG",  4, False, 0.45),
        ("Omar Reed",      "SF", 19, False, 0.42),
    ]))

    # Central
    teams.append(_build("Chicago Cobras", "CHI", "#9B1B30", "#C4A003", "East", "Central", 34, 11, [
        ("Damian Wells",   "PG",  3, True,  0.94),
        ("Brandon Hicks",  "SG", 23, True,  0.90),
        ("Shaun Powell",   "SF", 12, True,  0.87),
        ("Elijah Turner",  "PF", 41, True,  0.83),
        ("Marcus King",    "C",  00, True,  0.89),
        ("Corey Dunn",     "PG",  8, False, 0.68),
        ("Andre Lane",     "SG", 24, False, 0.64),
        ("Devon Marsh",    "SF", 16, False, 0.62),
        ("Jordan Webb",    "PF", 33, False, 0.58),
        ("Reggie Fox",     "C",  55, False, 0.55),
        ("Trey Nash",      "PG",  5, False, 0.52),
        ("Cam Boyd",       "SF", 19, False, 0.48),
    ]))

    teams.append(_build("Milwaukee Monarchs", "MIL", "#00491A", "#EEE1C6", "East", "Central", 29, 16, [
        ("Kendall Ross",   "PG",  6, True,  0.88),
        ("Travis Miles",   "SG", 13, True,  0.85),
        ("Sheldon Park",   "SF", 22, True,  0.92),
        ("Willis Grant",   "PF", 34, True,  0.82),
        ("Gus Hamilton",   "C",  43, True,  0.84),
        ("Percy Cole",     "PG",  2, False, 0.66),
        ("Nathan Carr",    "SG", 25, False, 0.62),
        ("Calvin Dunn",    "SF", 17, False, 0.60),
        ("Darrell King",   "PF", 35, False, 0.56),
        ("Floyd West",     "C",  50, False, 0.53),
        ("Jasper Lane",    "PG",  9, False, 0.49),
        ("Rod Hicks",      "PF", 40, False, 0.45),
    ]))

    teams.append(_build("Cleveland Clippers", "CLE", "#6F2633", "#FFB81C", "East", "Central", 25, 20, [
        ("Lamar Quinn",    "PG",  4, True,  0.85),
        ("Spencer Diaz",   "SG", 14, True,  0.81),
        ("Justin Reid",    "SF", 23, True,  0.79),
        ("Floyd Burgess",  "PF", 31, True,  0.74),
        ("Clyde Owens",    "C",  00, True,  0.80),
        ("Morgan Todd",    "PG",  7, False, 0.63),
        ("Blake Sims",     "SG", 26, False, 0.59),
        ("Omar Payne",     "SF", 15, False, 0.57),
        ("Vince Walsh",    "PF", 44, False, 0.54),
        ("Chester Clark",  "C",  55, False, 0.51),
        ("Leon Dean",      "PG",  3, False, 0.46),
        ("Sidney Parks",   "SF", 18, False, 0.43),
    ]))

    teams.append(_build("Indiana Iron", "IND", "#1A2D59", "#FDBB30", "East", "Central", 21, 24, [
        ("Freddie Burns",  "PG",  1, True,  0.81),
        ("Tyrese Clark",   "SG", 11, True,  0.78),
        ("Marlon West",    "SF", 24, True,  0.75),
        ("Glen Morris",    "PF", 33, True,  0.70),
        ("Horace Stone",   "C",  44, True,  0.76),
        ("Dale Hopkins",   "PG",  5, False, 0.60),
        ("Casey Ford",     "SG", 22, False, 0.57),
        ("Reggie Mayo",    "SF", 16, False, 0.55),
        ("Pete Hollis",    "PF", 34, False, 0.51),
        ("Clifton Dean",   "C",  50, False, 0.49),
        ("Russ Bowen",     "PG",  8, False, 0.44),
        ("Floyd Walsh",    "SF", 20, False, 0.41),
    ]))

    teams.append(_build("Detroit Dynamos", "DET", "#C8102E", "#1D428A", "East", "Central", 18, 27, [
        ("Sammy Rhodes",   "PG",  3, True,  0.78),
        ("Greg Norris",    "SG", 15, True,  0.75),
        ("Perry Holt",     "SF", 22, True,  0.72),
        ("Bart Jenkins",   "PF", 30, True,  0.68),
        ("Miles Conrad",   "C",  00, True,  0.72),
        ("Kurt Preston",   "PG",  7, False, 0.57),
        ("Glenn Owens",    "SG", 24, False, 0.54),
        ("Monty Craig",    "SF", 17, False, 0.52),
        ("Rufus Bell",     "PF", 40, False, 0.48),
        ("Wendell Dunn",   "C",  55, False, 0.46),
        ("Earl Vance",     "PG",  2, False, 0.41),
        ("Wade Carr",      "PF", 35, False, 0.38),
    ]))

    # Southeast
    teams.append(_build("Miami Marlins", "MIA", "#98002E", "#000000", "East", "Southeast", 32, 13, [
        ("Darius Webb",    "PG",  5, True,  0.92),
        ("Kevin Stout",    "SG", 21, True,  0.88),
        ("Joel Carr",      "SF", 11, True,  0.85),
        ("Bruno Costa",    "PF", 33, True,  0.81),
        ("Henri Blanc",    "C",  13, True,  0.87),
        ("Leon Marsh",     "PG",  6, False, 0.67),
        ("Kevin Rice",     "SG", 25, False, 0.63),
        ("Chris Payne",    "SF", 16, False, 0.61),
        ("Todd Dean",      "PF", 44, False, 0.57),
        ("Ben Odom",       "C",  50, False, 0.54),
        ("Jared Fox",      "PG",  2, False, 0.50),
        ("Seth Lane",      "SF", 19, False, 0.46),
    ]))

    teams.append(_build("Atlanta Aviators", "ATL", "#E03A3E", "#C1C6C8", "East", "Southeast", 23, 22, [
        ("Trey Hammond",   "PG",  3, True,  0.84),
        ("Ivan Drake",     "SG", 14, True,  0.80),
        ("Cedric Mills",   "SF", 23, True,  0.78),
        ("Wendell Hall",   "PF", 34, True,  0.73),
        ("Boris Crane",    "C",  00, True,  0.79),
        ("Kobe Finch",     "PG",  7, False, 0.63),
        ("Stan Cross",     "SG", 26, False, 0.59),
        ("Phil Ward",      "SF", 15, False, 0.57),
        ("Artis Powell",   "PF", 40, False, 0.53),
        ("Herb Sutton",    "C",  55, False, 0.50),
        ("Mitch Vance",    "PG",  4, False, 0.45),
        ("Glen Simmons",   "SF", 18, False, 0.42),
    ]))

    teams.append(_build("Charlotte Cougars", "CHA", "#1D1160", "#00788C", "East", "Southeast", 19, 26, [
        ("Byron Reed",     "PG",  1, True,  0.80),
        ("Clyde Marsh",    "SG", 14, True,  0.77),
        ("Alton Hayes",    "SF", 22, True,  0.74),
        ("Vince Booker",   "PF", 31, True,  0.69),
        ("Harvey Odom",    "C",  44, True,  0.75),
        ("Stanley Cross",  "PG",  6, False, 0.59),
        ("Larry Mills",    "SG", 25, False, 0.56),
        ("Roger Webb",     "SF", 16, False, 0.54),
        ("Frank Dean",     "PF", 33, False, 0.50),
        ("Otto Walsh",     "C",  50, False, 0.47),
        ("Bud Norris",     "PG",  3, False, 0.43),
        ("Gary Sims",      "SF", 20, False, 0.39),
    ]))

    teams.append(_build("Orlando Owls", "ORL", "#0077C0", "#000000", "East", "Southeast", 16, 29, [
        ("Daryl Pope",     "PG",  4, True,  0.77),
        ("Oscar Dunn",     "SG", 13, True,  0.73),
        ("Milton Grant",   "SF", 21, True,  0.70),
        ("Leroy Nash",     "PF", 30, True,  0.65),
        ("Vernon Ross",    "C",  00, True,  0.70),
        ("Hal Preston",    "PG",  7, False, 0.56),
        ("Ted Morris",     "SG", 24, False, 0.53),
        ("Nelson Ward",    "SF", 15, False, 0.51),
        ("Irving Holt",    "PF", 40, False, 0.47),
        ("Luther Powell",  "C",  55, False, 0.44),
        ("Wilbur Dean",    "PG",  2, False, 0.40),
        ("Floyd Carr",     "PF", 35, False, 0.36),
    ]))

    teams.append(_build("Washington Wolves", "WAS", "#E31837", "#002B5C", "East", "Southeast", 26, 19, [
        ("Gerald Pierce",  "PG",  3, True,  0.86),
        ("Warren Dukes",   "SG", 14, True,  0.82),
        ("Owen Frazier",   "SF", 23, True,  0.80),
        ("Clayton Fox",    "PF", 32, True,  0.75),
        ("Sherman Burns",  "C",  45, True,  0.81),
        ("Roy Nash",       "PG",  8, False, 0.64),
        ("Chet Norris",    "SG", 25, False, 0.61),
        ("Leon Grant",     "SF", 16, False, 0.59),
        ("Dwight Mills",   "PF", 34, False, 0.55),
        ("Bart Stone",     "C",  50, False, 0.52),
        ("Elton Webb",     "PG",  5, False, 0.47),
        ("Mack Hayes",     "SF", 19, False, 0.44),
    ]))

    # ── WESTERN CONFERENCE ──────────────────────────────────────────────────

    # Northwest
    teams.append(_build("Denver Dust", "DEN", "#4FA3E0", "#F0A500", "West", "Northwest", 30, 15, [
        ("Nikola Vance",   "PG",  7, True,  0.89),
        ("Ray Holden",     "SG", 14, True,  0.86),
        ("Ben Torres",     "SF", 22, True,  0.83),
        ("Will Porter",    "PF", 41, True,  0.79),
        ("Evan Hooper",    "C",  00, True,  0.85),
        ("Cole Jennings",  "PG",  3, False, 0.66),
        ("Dean Floyd",     "SG", 26, False, 0.62),
        ("Nick Warren",    "SF", 16, False, 0.60),
        ("Luke Briggs",    "PF", 35, False, 0.56),
        ("Tad Fletcher",   "C",  55, False, 0.53),
        ("Hal Barker",     "PG",  5, False, 0.49),
        ("Guy Foster",     "PF", 33, False, 0.45),
    ]))

    teams.append(_build("Oklahoma Outlaws", "OKC", "#EF3B24", "#007AC1", "West", "Northwest", 28, 17, [
        ("Shai Peters",    "PG",  2, True,  0.91),
        ("Josh Manning",   "SG", 14, True,  0.88),
        ("Cade Harmon",    "SF", 22, True,  0.85),
        ("Jaylen Doyle",   "PF", 35, True,  0.79),
        ("Mark Ingram",    "C",  00, True,  0.83),
        ("Flynn Garner",   "PG",  8, False, 0.67),
        ("Kurt Cannon",    "SG", 23, False, 0.63),
        ("Wade Sherman",   "SF", 16, False, 0.61),
        ("Brett Dalton",   "PF", 40, False, 0.57),
        ("Jed Fulton",     "C",  50, False, 0.54),
        ("Seth Warner",    "PG",  5, False, 0.50),
        ("Ross Maddox",    "SF", 19, False, 0.46),
    ]))

    teams.append(_build("Utah Urchins", "UTA", "#5C2D91", "#00B04B", "West", "Northwest", 26, 19, [
        ("Colby Walsh",    "PG",  3, True,  0.86),
        ("Trent Lawson",   "SG", 11, True,  0.83),
        ("Bowen Craig",    "SF", 21, True,  0.80),
        ("Reed Hawkins",   "PF", 30, True,  0.75),
        ("Clay Norris",    "C",  44, True,  0.81),
        ("Brent Olsen",    "PG",  7, False, 0.64),
        ("Scott Larsen",   "SG", 25, False, 0.61),
        ("Todd Fleming",   "SF", 15, False, 0.59),
        ("Miles Hanson",   "PF", 34, False, 0.55),
        ("Curt Jensen",    "C",  55, False, 0.52),
        ("Hal Carlson",    "PG",  4, False, 0.47),
        ("Roy Nielsen",    "SF", 18, False, 0.44),
    ]))

    teams.append(_build("Portland Pines", "POR", "#0F4C3A", "#B0B7BC", "West", "Northwest", 17, 28, [
        ("Troy Daniels",   "PG",  1, True,  0.79),
        ("Kyle Jackson",   "SG", 13, True,  0.75),
        ("Brett Hughes",   "SF", 23, True,  0.72),
        ("Ken Garrett",    "PF", 32, True,  0.67),
        ("Doug Sherman",   "C",  00, True,  0.73),
        ("Pat Curtis",     "PG",  8, False, 0.58),
        ("Chad Duncan",    "SG", 24, False, 0.55),
        ("Neil Murray",    "SF", 16, False, 0.53),
        ("Jeb Stone",      "PF", 35, False, 0.49),
        ("Clem Porter",    "C",  50, False, 0.46),
        ("Grant Adams",    "PG",  4, False, 0.42),
        ("Len Warren",     "PF", 40, False, 0.38),
    ]))

    teams.append(_build("Minnesota Mustangs", "MIN", "#003DA5", "#236192", "West", "Northwest", 22, 23, [
        ("Anthony Price",  "PG",  5, True,  0.83),
        ("Riley Owens",    "SG", 14, True,  0.79),
        ("Jordan Burke",   "SF", 23, True,  0.76),
        ("Shane Powell",   "PF", 31, True,  0.71),
        ("Marcus Crane",   "C",  00, True,  0.78),
        ("Drew Olsen",     "PG",  9, False, 0.62),
        ("Eric Garrett",   "SG", 25, False, 0.59),
        ("Lane Nash",      "SF", 15, False, 0.57),
        ("Keith Murray",   "PF", 33, False, 0.53),
        ("Walt Norris",    "C",  55, False, 0.50),
        ("Cliff Weber",    "PG",  3, False, 0.45),
        ("Ross Dunn",      "SF", 18, False, 0.42),
    ]))

    # Pacific
    teams.append(_build("Los Angeles Lightning", "LAL", "#FDB927", "#552583", "West", "Pacific", 33, 12, [
        ("Zion Harris",    "PG",  2, True,  0.93),
        ("Russ Hayward",   "SG", 14, True,  0.90),
        ("Cole Bryant",    "SF", 24, True,  0.88),
        ("Alonzo Parks",   "PF", 42, True,  0.84),
        ("Van Okafor",     "C",  00, True,  0.90),
        ("Mitch Pierce",   "PG",  7, False, 0.68),
        ("Trey Lawson",    "SG", 25, False, 0.64),
        ("Kyle Marsh",     "SF", 16, False, 0.62),
        ("Deon Franklin",  "PF", 34, False, 0.58),
        ("Len Combs",      "C",  55, False, 0.55),
        ("Nolan Craig",    "PG",  4, False, 0.51),
        ("Sean Hollis",    "SF", 19, False, 0.47),
    ]))

    teams.append(_build("Los Angeles Legends", "LAC", "#1D428A", "#C8102E", "West", "Pacific", 25, 20, [
        ("Paul George",    "PG",  4, True,  0.86),
        ("Ivan Moss",      "SG", 13, True,  0.82),
        ("Lamar Burke",    "SF", 22, True,  0.79),
        ("Artis Dean",     "PF", 32, True,  0.74),
        ("Mel Ingram",     "C",  44, True,  0.80),
        ("Craig Webb",     "PG",  8, False, 0.64),
        ("Benny Ross",     "SG", 24, False, 0.60),
        ("Don Sullivan",   "SF", 15, False, 0.58),
        ("Herb Boyd",      "PF", 35, False, 0.54),
        ("Clint Stone",    "C",  50, False, 0.51),
        ("Marc Olsen",     "PG",  3, False, 0.47),
        ("Gil Warren",     "SF", 19, False, 0.43),
    ]))

    teams.append(_build("Golden State Gulls", "GSW", "#1D428A", "#FFC72C", "West", "Pacific", 36, 9, [
        ("Steph Carter",   "PG", 30, True,  0.96),
        ("Klay Jackson",   "SG", 11, True,  0.93),
        ("Dray Monroe",    "SF", 23, True,  0.91),
        ("Jordan Bell",    "PF", 41, True,  0.85),
        ("Kevon Walsh",    "C",  00, True,  0.87),
        ("Iguey Nash",     "SF", 9,  False, 0.70),
        ("Moses Moody",    "SG", 4,  False, 0.66),
        ("JaMychal Ford",  "PF", 32, False, 0.63),
        ("Lester Odom",    "C",  55, False, 0.59),
        ("Patrick Mills",  "PG",  8, False, 0.57),
        ("Kyle Looney",    "C",  5,  False, 0.53),
        ("Otto Wiggins",   "SF", 18, False, 0.50),
    ]))

    teams.append(_build("Phoenix Falcons", "PHX", "#E56020", "#1D1160", "West", "Pacific", 29, 16, [
        ("Devin Booker",   "PG",  1, True,  0.90),
        ("Bradley Webb",   "SG", 14, True,  0.87),
        ("Mikal Price",    "SF", 25, True,  0.84),
        ("Kevin Durant",   "PF", 35, True,  0.88),
        ("Deandre Fox",    "C",  22, True,  0.83),
        ("Cameron Payne",  "PG",  15, False, 0.66),
        ("Landry Shamet",  "SG", 14, False, 0.62),  # dup num handled fine
        ("Jock Landale",   "C",  11, False, 0.59),
        ("Damion Lee",     "SG", 8,  False, 0.56),
        ("Ish Wainright",  "PF", 12, False, 0.52),
        ("Terrence Ross",  "SF", 31, False, 0.48),
        ("Elfrid Payton",  "PG",  2, False, 0.45),
    ]))

    teams.append(_build("Sacramento Storm", "SAC", "#5A2D82", "#808080", "West", "Pacific", 21, 24, [
        ("De Aaron Fox",   "PG",  5, True,  0.88),
        ("Malik Monk",     "SG", 11, True,  0.84),
        ("Harrison Barnes","SF", 40, True,  0.80),
        ("Domantas Stone", "PF", 11, True,  0.82),  # dup num fine
        ("Alex Len",       "C",  25, True,  0.77),
        ("Terence Davis",  "SG", 14, False, 0.63),
        ("Chimezie Metu",  "PF", 9,  False, 0.59),
        ("Louis King",     "SF", 2,  False, 0.56),
        ("Jordan Nwora",   "SF", 13, False, 0.53),
        ("Neemias Queta",  "C",  88, False, 0.50),
        ("Trey Lyles",     "PF", 41, False, 0.47),
        ("Kessler Edwards","SF", 14, False, 0.43),  # dup num fine
    ]))

    # Southwest
    teams.append(_build("San Antonio Spurs", "SAS", "#1D1D1D", "#999999", "West", "Southwest", 14, 31, [
        ("Victor Wembama", "C",   1, True,  0.85),
        ("Devin Vassell",  "SG", 24, True,  0.80),
        ("Tre Jones",      "PG",  33, True,  0.76),
        ("Keldon Johnson", "SF", 3,  True,  0.78),
        ("Zach Collins",   "PF", 23, True,  0.74),
        ("Malaki Branham", "SG", 5,  False, 0.60),
        ("Blake Wesley",   "SG", 14, False, 0.57),
        ("Romeo Langford", "SF", 45, False, 0.54),
        ("Charles Bassey", "C",  28, False, 0.51),
        ("Julian Champagnie","SF",4, False, 0.47),
        ("Sandro Mamukelashvili","PF",54,False,0.44),
        ("Cedi Osman",     "SF", 16, False, 0.40),
    ]))

    teams.append(_build("Houston Hornets", "HOU", "#CE1141", "#3E3E3E", "West", "Southwest", 20, 25, [
        ("Fred VanVleet",  "PG",  5, True,  0.85),
        ("Jalen Green",    "SG",  4, True,  0.87),
        ("Jabari Smith",   "PF",  1, True,  0.83),
        ("Alperen Sengun", "C",  28, True,  0.86),
        ("Tari Eason",     "SF", 17, True,  0.79),
        ("Aaron Holiday",  "PG", 0,  False, 0.62),
        ("Dillon Brooks",  "SF", 9,  False, 0.67),
        ("Jeff Green",     "PF", 32, False, 0.58),
        ("Boban Marjanovic","C", 51, False, 0.54),
        ("Cam Whitmore",   "SG", 8,  False, 0.60),
        ("Jock Landale",   "C",  3,  False, 0.50),
        ("Thompson Wade",  "PG", 12, False, 0.47),
    ]))

    teams.append(_build("Dallas Defenders", "DAL", "#007DC5", "#B8C4CA", "West", "Southwest", 27, 18, [
        ("Luka Novak",     "PG", 77, True,  0.93),
        ("Kyrie Stone",    "PG",  11, True,  0.91),
        ("Tim Hardaway",   "SG", 10, True,  0.82),
        ("Derrick Jones",  "SF", 55, True,  0.78),
        ("Dwight Powell",  "C",   7, True,  0.79),
        ("Seth Curry",     "SG",  30, False, 0.67),
        ("Davis Bertans",  "PF", 44, False, 0.63),
        ("Naji Marshall",  "SF", 13, False, 0.60),
        ("JaVale McGee",   "C",  00, False, 0.56),
        ("Dante Exum",     "PG", 0,  False, 0.53),
        ("Markieff Morris","PF", 88, False, 0.49),
        ("Theo Pinson",    "SF", 1,  False, 0.45),
    ]))

    teams.append(_build("Memphis Mystics", "MEM", "#5D76A9", "#F5B912", "West", "Southwest", 23, 22, [
        ("Ja Morant",      "PG", 12, True,  0.92),
        ("Desmond Bane",   "SG", 22, True,  0.88),
        ("Jaren Jackson",  "C",   13, True,  0.87),
        ("Brandon Clarke", "PF", 15, True,  0.80),
        ("Ziaire Williams","SF", 8,  True,  0.76),
        ("Luke Kennard",   "SG",  3, False, 0.64),
        ("John Konchar",   "SF", 46, False, 0.60),
        ("Steven Adams",   "C",   4, False, 0.67),
        ("David Roddy",    "SF", 27, False, 0.57),
        ("Santi Aldama",   "PF", 7,  False, 0.54),
        ("Derrick Rose",   "PG",  1, False, 0.58),
        ("KJ Martin",      "PF", 6,  False, 0.50),
    ]))

    teams.append(_build("New Orleans Navigators", "NOP", "#B4975A", "#002B5C", "West", "Southwest", 24, 21, [
        ("Zion Williamson","PF",  1, True,  0.90),
        ("Brandon Ingram", "SF", 14, True,  0.87),
        ("CJ McCollum",    "SG",  3, True,  0.85),
        ("Jonas Valenciunas","C", 17, True,  0.82),
        ("Herb Jones",     "SF", 5,  True,  0.80),
        ("Jose Alvarado",  "PG",  15, False, 0.67),
        ("Larry Nance",    "PF", 22, False, 0.63),
        ("Naji Marshall",  "SF", 8,  False, 0.60),
        ("Garrett Temple", "SG", 17, False, 0.56),
        ("Dyson Daniels",  "PG",  11, False, 0.62),
        ("Jaxson Hayes",   "C",  10, False, 0.55),
        ("Jordan Hawkins", "SG", 6,  False, 0.52),
    ]))

    return teams


def get_all_teams():
    """Returns list of all 30 Team objects."""
    return _all_teams()


def get_teams_dict():
    """Returns {abbreviation: Team} dict."""
    return {t.abbreviation: t for t in _all_teams()}
