from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QBrush

from simulation.game_state import GameState


class TeamLogoWidget(QWidget):
    def __init__(self, abbreviation: str, primary_color: str, secondary_color: str, parent=None):
        super().__init__(parent)
        self.abbreviation = abbreviation
        self.primary = QColor(primary_color)
        self.secondary = QColor(secondary_color)
        self.setFixedSize(QSize(64, 64))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QBrush(self.primary))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(2, 2, 60, 60)
        painter.setPen(QPen(self.secondary))
        font = QFont("Segoe UI", 14, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.abbreviation)
        painter.end()


class QuarterScoreGrid(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._labels: dict = {}
        self._build_grid()

    def _build_grid(self) -> None:
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        headers = ["", "Q1", "Q2", "Q3", "Q4", "OT", "T"]
        for col, text in enumerate(headers):
            lbl = QLabel(text)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            lbl.setStyleSheet("color: #89B4FA;" if text else "")
            lbl.setMinimumWidth(32)
            layout.addWidget(lbl, 0, col)
            self._labels[(0, col)] = lbl

        for row in range(1, 3):
            for col in range(7):
                lbl = QLabel("-" if col == 5 else "0" if col > 0 else "")
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lbl.setFont(QFont("Segoe UI", 9))
                lbl.setMinimumWidth(32)
                layout.addWidget(lbl, row, col)
                self._labels[(row, col)] = lbl

    def set_teams(self, away_abbr: str, home_abbr: str) -> None:
        self._labels[(1, 0)].setText(away_abbr)
        self._labels[(2, 0)].setText(home_abbr)

    def update_scores(self, game_state: GameState) -> None:
        qs = game_state.quarter_scores
        for team_row, team_idx in [(1, 0), (2, 1)]:
            for q in range(4):
                self._labels[(team_row, q + 1)].setText(str(qs[team_idx][q]))
            ot_val = qs[team_idx][4]
            self._labels[(team_row, 5)].setText(str(ot_val) if ot_val > 0 else "-")

        self._labels[(1, 6)].setText(str(game_state.away_score))
        self._labels[(2, 6)].setText(str(game_state.home_score))


class ScoreboardWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.away_logo: TeamLogoWidget = None
        self.home_logo: TeamLogoWidget = None
        self.away_score_label: QLabel = None
        self.home_score_label: QLabel = None
        self.away_record_label: QLabel = None
        self.home_record_label: QLabel = None
        self.away_name_label: QLabel = None
        self.home_name_label: QLabel = None
        self.quarter_grid: QuarterScoreGrid = None
        self.quarter_label: QLabel = None
        self.clock_label: QLabel = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 8)
        root.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        # Away side
        away_side = QVBoxLayout()
        away_side.setSpacing(2)
        self.away_logo = TeamLogoWidget("---", "#555", "#FFF")
        away_logo_row = QHBoxLayout()
        away_logo_row.addWidget(self.away_logo)
        away_info = QVBoxLayout()
        away_info.setSpacing(0)
        self.away_name_label = QLabel("Away Team")
        self.away_name_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.away_record_label = QLabel("0-0")
        self.away_record_label.setStyleSheet("color: #585B70;")
        self.away_record_label.setFont(QFont("Segoe UI", 9))
        away_info.addWidget(self.away_name_label)
        away_info.addWidget(self.away_record_label)
        away_logo_row.addLayout(away_info)
        away_logo_row.addStretch()
        away_side.addLayout(away_logo_row)
        self.away_score_label = QLabel("0")
        self.away_score_label.setFont(QFont("Segoe UI", 48, QFont.Weight.Bold))
        self.away_score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        away_side.addWidget(self.away_score_label)
        top_row.addLayout(away_side, stretch=2)

        # Center
        center = QVBoxLayout()
        center.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.quarter_label = QLabel("Q1")
        self.quarter_label.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self.quarter_label.setStyleSheet("color: #89B4FA;")
        self.quarter_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vs_label = QLabel("vs")
        vs_label.setFont(QFont("Segoe UI", 11))
        vs_label.setStyleSheet("color: #585B70;")
        vs_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.addWidget(self.quarter_label)
        self.clock_label = QLabel("12:00")
        self.clock_label.setFont(QFont("Segoe UI", 11))
        self.clock_label.setStyleSheet("color: #585B70;")
        self.clock_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.addWidget(self.clock_label)
        center.addWidget(vs_label)
        top_row.addLayout(center, stretch=1)

        # Home side
        home_side = QVBoxLayout()
        home_side.setSpacing(2)
        self.home_logo = TeamLogoWidget("---", "#555", "#FFF")
        home_logo_row = QHBoxLayout()
        home_logo_row.addStretch()
        home_info = QVBoxLayout()
        home_info.setSpacing(0)
        self.home_name_label = QLabel("Home Team")
        self.home_name_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.home_name_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.home_record_label = QLabel("0-0")
        self.home_record_label.setStyleSheet("color: #585B70;")
        self.home_record_label.setFont(QFont("Segoe UI", 9))
        self.home_record_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        home_info.addWidget(self.home_name_label)
        home_info.addWidget(self.home_record_label)
        home_logo_row.addLayout(home_info)
        home_logo_row.addWidget(self.home_logo)
        home_side.addLayout(home_logo_row)
        self.home_score_label = QLabel("0")
        self.home_score_label.setFont(QFont("Segoe UI", 48, QFont.Weight.Bold))
        self.home_score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        home_side.addWidget(self.home_score_label)
        top_row.addLayout(home_side, stretch=2)

        root.addLayout(top_row)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #313244;")
        root.addWidget(sep)

        self.quarter_grid = QuarterScoreGrid()
        root.addWidget(self.quarter_grid)

    def initialize(self, game_state: GameState) -> None:
        at = game_state.away_team
        ht = game_state.home_team

        self.away_logo.abbreviation = at.abbreviation
        self.away_logo.primary = QColor(at.primary_color)
        self.away_logo.secondary = QColor(at.secondary_color)
        self.away_logo.update()

        self.home_logo.abbreviation = ht.abbreviation
        self.home_logo.primary = QColor(ht.primary_color)
        self.home_logo.secondary = QColor(ht.secondary_color)
        self.home_logo.update()

        self.away_name_label.setText(at.name)
        self.away_record_label.setText(at.record_display)
        self.home_name_label.setText(ht.name)
        self.home_record_label.setText(ht.record_display)
        self.quarter_grid.set_teams(at.abbreviation, ht.abbreviation)
        self.update_score(game_state)

    def update_score(self, game_state: GameState) -> None:
        self.away_score_label.setText(str(game_state.away_score))
        self.home_score_label.setText(str(game_state.home_score))
        self.quarter_grid.update_scores(game_state)
        if not game_state.is_final:
            total = max(0, int(game_state.game_clock))
            self.clock_label.setText(f"{total // 60}:{total % 60:02d}")

    def set_quarter(self, quarter: int, is_final: bool = False) -> None:
        if is_final:
            self.quarter_label.setText("FINAL")
            self.quarter_label.setStyleSheet("color: #F38BA8;")
            self.clock_label.setText("")
        elif quarter <= 4:
            self.quarter_label.setText(f"Q{quarter}")
            self.quarter_label.setStyleSheet("color: #89B4FA;")
        else:
            self.quarter_label.setText(f"OT{quarter - 4}")
            self.quarter_label.setStyleSheet("color: #A6E3A1;")
