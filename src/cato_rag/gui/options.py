"""The algorithm and its options."""

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QGridLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cato_rag.gui.widgets import SpinBox, make_field, make_heading, shorten

HINTS = {
    "BERT": "Meaning",
    "Word2Vec": "Word relationships",
    "SVD": "Shared words",
    "PCA": "Differences",
}
PRETRAINED = "Use pretrained vectors (optional)"


class Options(QWidget):
    algorithm_changed = Signal()

    def __init__(self):
        super().__init__()
        self.pretrained = None

        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(9)

        column.addWidget(make_heading("2. Algorithm"))
        column.addLayout(self.make_algorithms())
        self.pretrained_button = QPushButton(PRETRAINED, objectName="small")
        self.pretrained_button.clicked.connect(self.choose_pretrained)
        column.addWidget(self.pretrained_button)

        column.addWidget(make_heading("3. Options"))
        self.size = SpinBox(10, 2000, 150)
        self.overlap = SpinBox(0, 1000, 30)
        self.dimensions = SpinBox(2, 1000, 100)
        self.dimensions_field = make_field("Vector length", self.dimensions)
        column.addWidget(make_field("Words per chunk", self.size))
        column.addWidget(make_field("Overlap, in words", self.overlap))
        column.addWidget(self.dimensions_field)

        self.show_useful_options()

    def make_algorithms(self):
        grid = QGridLayout()
        grid.setSpacing(8)
        self.group = QButtonGroup(self)  # only one can be checked
        self.buttons = {}
        for index, (name, hint) in enumerate(HINTS.items()):
            button = QPushButton(f"{name}\n{hint}", objectName="algorithm", checkable=True)
            self.group.addButton(button)
            grid.addWidget(button, index // 2, index % 2)
            self.buttons[name] = button
        self.buttons["BERT"].setChecked(True)
        self.group.buttonClicked.connect(self.change_algorithm)
        return grid

    def algorithm(self):
        return next(name for name, button in self.buttons.items() if button.isChecked())

    def values(self):
        """Return the options as `embed_file` and `embed_folder` expect them."""
        values = {
            "size": self.size.value(),
            "overlap": self.overlap.value(),
            "dimensions": self.dimensions.value(),
        }
        if self.algorithm() == "Word2Vec":
            values["pretrained"] = self.pretrained
        return values

    def change_algorithm(self):
        self.show_useful_options()
        self.algorithm_changed.emit()

    def show_useful_options(self):
        """Show only the options that the algorithm uses."""
        word2vec = self.algorithm() == "Word2Vec"
        fixed_length = self.algorithm() == "BERT" or (word2vec and self.pretrained)
        self.pretrained_button.setVisible(word2vec)
        self.dimensions_field.setVisible(not fixed_length)

    def choose_pretrained(self):
        """Choose a vectors file. Cancelling goes back to training on the documents."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose word2vec vectors", "", "Word2Vec vectors (*.bin *.txt)"
        )
        self.pretrained = path or None
        text = Path(path).name if path else PRETRAINED
        self.pretrained_button.setText(shorten(text, self.pretrained_button))
        self.show_useful_options()
