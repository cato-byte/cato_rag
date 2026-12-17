"""Small pieces shared by the pages."""

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon, QPainter
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QSpinBox,
    QStyle,
    QStyleOptionSpinBox,
    QWidget,
)

ICON = Path(__file__).with_name("icon.svg")


class Worker(QThread):
    """Runs `work(report)` in the background, so the window stays responsive."""

    progress = Signal(str)

    def __init__(self, work):
        super().__init__()
        self.work = work
        self.result = None
        self.error = None

    def run(self):
        try:
            self.result = self.work(self.progress.emit)
        except Exception as error:  # any problem must reach the user, not close the app
            self.error = error


class SpinBox(QSpinBox):
    """A number field that draws its own arrows: Qt hides them when the field has a style."""

    def __init__(self, minimum, maximum, value):
        super().__init__(minimum=minimum, maximum=maximum, value=value)
        self.setFixedWidth(104)

    def paintEvent(self, event):
        super().paintEvent(event)
        option = QStyleOptionSpinBox()
        self.initStyleOption(option)
        painter = QPainter(self)
        arrows = {QStyle.SubControl.SC_SpinBoxUp: "▴", QStyle.SubControl.SC_SpinBoxDown: "▾"}
        for button, arrow in arrows.items():
            area = self.style().subControlRect(
                QStyle.ComplexControl.CC_SpinBox, option, button, self
            )
            painter.drawText(area, Qt.AlignmentFlag.AlignCenter, arrow)


class ComboBox(QComboBox):
    """A list that draws its own arrow, for the same reason."""

    def paintEvent(self, event):
        super().paintEvent(event)
        area = self.rect().adjusted(0, 0, -12, 0)
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        QPainter(self).drawText(area, right, "▾")


class Status(QLabel):
    """One or two lines that tell the user what is happening."""

    def __init__(self, text=""):
        super().__init__(text, objectName="status", wordWrap=True)
        self.setMinimumHeight(34)
        self.setAlignment(Qt.AlignmentFlag.AlignTop)

    def show_message(self, message, error=False):
        self.setText(message)
        self.setProperty("error", error)
        self.style().polish(self)  # applies the error colour


def make_icon(size):
    label = QLabel()
    label.setPixmap(QIcon(str(ICON)).pixmap(size, size))
    return label


def make_heading(text):
    return QLabel(text, objectName="heading")


def make_field(text, spin_box):
    """Put a label and its number field on one line."""
    field = QWidget()
    row = QHBoxLayout(field)
    row.setContentsMargins(0, 0, 0, 0)
    label = QLabel(text)
    label.setBuddy(spin_box)
    row.addWidget(label)
    row.addWidget(spin_box)
    return field


def shorten(text, button):
    """Cut a long text in the middle, so it fits in the button."""
    width = button.width() - 32
    return button.fontMetrics().elidedText(text, Qt.TextElideMode.ElideMiddle, width)
