"""Start the NEXUS Windows desktop application."""
from __future__ import annotations
import sys


def main() -> int:
    try:
        from PySide6.QtGui import QFont
        from PySide6.QtWidgets import QApplication, QMessageBox
    except ImportError as exc:
        raise SystemExit("PySide6 is not installed. Run: python -m pip install -r requirements.txt") from exc
    from nexus.config import Settings
    from nexus.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("NEXUS")
    app.setOrganizationName("NEXUS")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyle("Fusion")
    try:
        window = MainWindow(Settings.load())
        window.show()
    except Exception as exc:
        QMessageBox.critical(None, "NEXUS could not start", str(exc))
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
