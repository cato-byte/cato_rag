"""A picture of a vector: one stripe per dimension."""

from math import sqrt

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

POSITIVE = "#087f70"
NEGATIVE = "#364b42"


class VectorStrip(QWidget):
    """The colour shows the sign of each number, and the intensity its size."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(72)
        self.values = []

    def set_vector(self, values):
        self.values = values
        self.update()

    def paintEvent(self, event):
        if not self.values:
            return

        painter = QPainter(self)
        largest = max(abs(value) for value in self.values) or 1
        width = self.width() / len(self.values)
        for index, value in enumerate(self.values):
            color = QColor(POSITIVE if value > 0 else NEGATIVE)
            color.setAlphaF(0.07 + 0.93 * sqrt(abs(value) / largest))
            painter.fillRect(QRectF(index * width, 0, width, self.height()), color)
