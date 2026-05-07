from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from simulation.game_state import GameState

COLUMNS = ["Player", "Pos", "Min", "Pts", "Reb", "Ast", "Stl", "Blk", "TO", "FG", "3P", "FT"]

BENCH_BG = QColor("#14141F")
STARTER_BG = QColor("#1E1E2E")
LEAD_SCORER_BG = QColor("#2D2A1A")
TOTALS_BG = QColor("#2A2A3E")

BOLD = QFont("Segoe UI", 9, QFont.Weight.Bold)
TOTALS_ROW = 12


class BoxScoreWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_team_idx: int = 0
        self._game_state: GameState = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.table = QTableWidget(TOTALS_ROW + 1, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setAlternatingRowColors(False)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(True)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, len(COLUMNS)):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

        self.table.verticalHeader().setDefaultSectionSize(24)
        layout.addWidget(self.table)

    def initialize(self, game_state: GameState) -> None:
        self._game_state = game_state
        self._populate_names(self.current_team_idx)

    def _populate_names(self, team_idx: int) -> None:
        stats = self._game_state.away_stats if team_idx == 0 else self._game_state.home_stats
        self.table.setUpdatesEnabled(False)

        for row, stat in enumerate(stats):
            p = stat.player
            self.table.setItem(row, 0, self._make_cell(p.name))
            self.table.setItem(row, 1, self._make_cell(p.position.value))
            for col in range(2, len(COLUMNS)):
                self.table.setItem(row, col, self._make_cell("0"))
            bg = STARTER_BG if p.is_starter else BENCH_BG
            for col in range(len(COLUMNS)):
                item = self.table.item(row, col)
                if item:
                    item.setBackground(bg)

        # Totals row
        totals_label = self._make_cell("TOTALS")
        totals_label.setFont(BOLD)
        self.table.setItem(TOTALS_ROW, 0, totals_label)
        self.table.setItem(TOTALS_ROW, 1, self._make_cell(""))
        for col in range(2, len(COLUMNS)):
            item = self._make_cell("0")
            item.setFont(BOLD)
            self.table.setItem(TOTALS_ROW, col, item)
        for col in range(len(COLUMNS)):
            item = self.table.item(TOTALS_ROW, col)
            if item:
                item.setBackground(TOTALS_BG)

        self.table.setUpdatesEnabled(True)

    def refresh(self, game_state: GameState) -> None:
        stats = game_state.away_stats if self.current_team_idx == 0 else game_state.home_stats
        lead_pts = max((s.points for s in stats), default=0)

        self.table.setUpdatesEnabled(False)

        # Player rows
        for row, stat in enumerate(stats):
            p = stat.player
            is_lead = stat.points == lead_pts and lead_pts > 0
            bg = LEAD_SCORER_BG if is_lead else (STARTER_BG if p.is_starter else BENCH_BG)

            values = [
                stat.minutes_display(),
                str(stat.points),
                str(stat.rebounds),
                str(stat.assists),
                str(stat.steals),
                str(stat.blocks),
                str(stat.turnovers),
                stat.fg_display(),
                stat.three_display(),
                stat.ft_display(),
            ]
            for col_offset, val in enumerate(values):
                col = col_offset + 2
                item = self.table.item(row, col)
                if item is None:
                    item = self._make_cell(val)
                    self.table.setItem(row, col, item)
                else:
                    item.setText(val)
                item.setBackground(bg)

            for col in range(2):
                item = self.table.item(row, col)
                if item:
                    item.setBackground(bg)

        # Totals row
        total_min = sum(s.minutes for s in stats)
        total_min_secs = round(total_min * 60)
        totals_values = [
            f"{total_min_secs // 60}:{total_min_secs % 60:02d}",
            str(sum(s.points for s in stats)),
            str(sum(s.rebounds for s in stats)),
            str(sum(s.assists for s in stats)),
            str(sum(s.steals for s in stats)),
            str(sum(s.blocks for s in stats)),
            str(sum(s.turnovers for s in stats)),
            f"{sum(s.fg_made for s in stats)}-{sum(s.fg_att for s in stats)}",
            f"{sum(s.three_made for s in stats)}-{sum(s.three_att for s in stats)}",
            f"{sum(s.ft_made for s in stats)}-{sum(s.ft_att for s in stats)}",
        ]
        for col_offset, val in enumerate(totals_values):
            col = col_offset + 2
            item = self.table.item(TOTALS_ROW, col)
            if item is None:
                item = self._make_cell(val)
                self.table.setItem(TOTALS_ROW, col, item)
            else:
                item.setText(val)
            item.setBackground(TOTALS_BG)
            item.setFont(BOLD)

        self.table.setUpdatesEnabled(True)

    def switch_team(self, team_idx: int, game_state: GameState) -> None:
        self.current_team_idx = team_idx
        self._game_state = game_state
        self.table.clearContents()
        self._populate_names(team_idx)
        self.refresh(game_state)

    def _make_cell(self, text: str) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        return item
