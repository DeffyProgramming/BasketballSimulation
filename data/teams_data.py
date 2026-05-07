from models.player import Player, Position
from models.team import Team


def create_lakeside_lions() -> Team:
    roster = [
        # Starters
        Player("Marcus Webb",    Position.PG, 3,  True,  0.48, 0.52, 0.48, 0.41, 0.83, 0.28, 0.52, 0.18, 0.05, 0.11),
        Player("DeShawn Carter", Position.SG, 14, True,  0.44, 0.56, 0.47, 0.42, 0.86, 0.25, 0.30, 0.14, 0.04, 0.10),
        Player("Jordan Ellis",   Position.SF, 23, True,  0.56, 0.44, 0.52, 0.38, 0.78, 0.38, 0.28, 0.12, 0.08, 0.12),
        Player("Tyrone Banks",   Position.PF, 31, True,  0.72, 0.28, 0.55, 0.32, 0.72, 0.50, 0.18, 0.10, 0.15, 0.13),
        Player("Antoine Williams",Position.C, 00, True,  0.94, 0.06, 0.60, 0.28, 0.70, 0.62, 0.12, 0.08, 0.30, 0.14),
        # Bench
        Player("Darius Moore",   Position.PG, 7,  False, 0.48, 0.52, 0.46, 0.39, 0.77, 0.22, 0.42, 0.13, 0.03, 0.14),
        Player("Kevin Strickland",Position.SG, 21,False, 0.39, 0.61, 0.44, 0.40, 0.80, 0.20, 0.22, 0.11, 0.03, 0.12),
        Player("Malik Pearson",  Position.SF, 11, False, 0.58, 0.42, 0.48, 0.36, 0.72, 0.33, 0.20, 0.09, 0.06, 0.15),
        Player("Chris Hammond",  Position.PF, 42, False, 0.82, 0.18, 0.50, 0.33, 0.64, 0.44, 0.14, 0.08, 0.12, 0.16),
        Player("Reggie Odom",    Position.C,  55, False, 0.95, 0.05, 0.55, 0.25, 0.63, 0.55, 0.08, 0.06, 0.25, 0.17),
        Player("Jalen Cross",    Position.PG, 6,  False, 0.51, 0.49, 0.44, 0.38, 0.74, 0.18, 0.35, 0.10, 0.02, 0.15),
        Player("Terrell Grant",  Position.SF, 18, False, 0.61, 0.39, 0.48, 0.36, 0.68, 0.30, 0.16, 0.07, 0.07, 0.16),
    ]
    return Team(
        name="Lakeside Lions",
        abbreviation="LAL",
        primary_color="#1A56DB",
        secondary_color="#F5A623",
        wins=28,
        losses=15,
        roster=roster,
    )


def create_riverside_ravens() -> Team:
    roster = [
        # Starters
        Player("Isaiah Ford",    Position.PG, 2,  True,  0.45, 0.55, 0.46, 0.40, 0.85, 0.25, 0.55, 0.20, 0.04, 0.10),
        Player("Marcus Hill",    Position.SG, 13, True,  0.42, 0.58, 0.45, 0.43, 0.82, 0.22, 0.28, 0.16, 0.04, 0.11),
        Player("Devon Cross",    Position.SF, 24, True,  0.54, 0.46, 0.50, 0.39, 0.76, 0.36, 0.30, 0.13, 0.07, 0.12),
        Player("Ray Simmons",    Position.PF, 33, True,  0.72, 0.28, 0.53, 0.32, 0.70, 0.48, 0.20, 0.11, 0.14, 0.13),
        Player("Earl Johnson",   Position.C,  45, True,  0.94, 0.06, 0.58, 0.28, 0.67, 0.60, 0.10, 0.09, 0.28, 0.15),
        # Bench
        Player("Dante Rivera",   Position.PG, 5,  False, 0.47, 0.53, 0.45, 0.39, 0.78, 0.20, 0.44, 0.14, 0.03, 0.14),
        Player("Aaron Booker",   Position.SG, 22, False, 0.40, 0.60, 0.44, 0.40, 0.79, 0.18, 0.20, 0.12, 0.03, 0.13),
        Player("Quincy Thomas",  Position.SF, 10, False, 0.56, 0.44, 0.48, 0.36, 0.70, 0.31, 0.18, 0.08, 0.06, 0.15),
        Player("Luke Patterson", Position.PF, 41, False, 0.82, 0.18, 0.49, 0.33, 0.62, 0.42, 0.12, 0.07, 0.11, 0.16),
        Player("Sam Whitfield",  Position.C,  50, False, 0.95, 0.05, 0.54, 0.25, 0.60, 0.52, 0.06, 0.05, 0.22, 0.18),
        Player("Nate Coleman",   Position.PG, 4,  False, 0.49, 0.51, 0.44, 0.38, 0.72, 0.17, 0.36, 0.11, 0.02, 0.15),
        Player("Victor Hayes",   Position.SF, 20, False, 0.59, 0.41, 0.47, 0.35, 0.66, 0.28, 0.14, 0.06, 0.05, 0.17),
    ]
    return Team(
        name="Riverside Ravens",
        abbreviation="RVR",
        primary_color="#C0392B",
        secondary_color="#ECF0F1",
        wins=22,
        losses=21,
        roster=roster,
    )


def get_default_matchup() -> tuple:
    return create_riverside_ravens(), create_lakeside_lions()
