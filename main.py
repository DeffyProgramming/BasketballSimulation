import sys

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from data.season_manager import load_league, new_season, default_save_path
from ui.calendar_window import CalendarWindow


def main() -> None:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Basketball Simulation")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))

    save_path = default_save_path(2024)
    # league = load_league(save_path) or new_season(2024)  # persistence disabled
    league = new_season(2024)

    window = CalendarWindow(league, save_path)
    window.resize(1100, 720)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
