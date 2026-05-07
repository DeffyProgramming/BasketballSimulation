from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, QSpacerItem, QSizePolicy, QFrame,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


class SidebarWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(160)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 16, 8, 16)
        layout.setSpacing(4)

        nav_label = QLabel("NAVIGATION")
        nav_label.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        nav_label.setStyleSheet("color: #585B70; letter-spacing: 1px;")
        nav_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(nav_label)
        layout.addSpacing(6)

        active_btn = QPushButton("Game Sim")
        active_btn.setCheckable(True)
        active_btn.setChecked(True)
        active_btn.setEnabled(False)
        layout.addWidget(active_btn)

        for label in ("Team Roster", "Standings", "Settings"):
            btn = QPushButton(label)
            btn.setEnabled(False)
            btn.setToolTip("Coming soon")
            layout.addWidget(btn)

        layout.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
