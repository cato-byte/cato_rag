"""The graphical interface."""

import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from cato_rag.gui.widgets import ICON
from cato_rag.gui.window import Window

THEME = Path(__file__).with_name("theme.qss")
CHROMEOS = Path("/dev/.cros_milestone")  # a file that only exists in Linux on ChromeOS


def run():
    """Open the window and wait until it is closed."""
    if CHROMEOS.exists():  # with Wayland, closing a dialog there closes the app
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("cato-rag")
    app.setWindowIcon(QIcon(str(ICON)))
    app.setStyleSheet(THEME.read_text(encoding="utf-8"))
    window = Window()
    window.show()
    sys.exit(app.exec())
