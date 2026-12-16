"""The graphical interface."""

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from cato_rag.gui.layout import ICON
from cato_rag.gui.window import Window

THEME = Path(__file__).with_name("theme.qss")


def run():
    """Open the window and wait until it is closed."""
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("cato-rag")
    app.setWindowIcon(QIcon(str(ICON)))
    app.setStyleSheet(THEME.read_text(encoding="utf-8"))
    window = Window()
    window.show()
    sys.exit(app.exec())
