"""The widgets of the main window and where they go. Their style is in theme.qss."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPainter
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QStyle,
    QStyleOptionSpinBox,
    QVBoxLayout,
    QWidget,
)

from cato_rag.gui.vector_strip import VectorStrip

ICON = Path(__file__).with_name("icon.svg")
ALGORITHMS = {
    "BERT": "Meaning",
    "Word2Vec": "Word relationships",
    "SVD": "Shared words",
    "PCA": "Differences",
}


class Layout(QWidget):
    """Settings on the left, results on the right."""

    def __init__(self):
        super().__init__()
        self.setMinimumSize(900, 600)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.make_settings())
        row.addWidget(self.make_results(), 1)

    # Left: the settings

    def make_settings(self):
        panel = QFrame(objectName="settings")
        panel.setFixedWidth(302)
        column = QVBoxLayout(panel)
        column.setContentsMargins(22, 22, 22, 16)
        column.setSpacing(12)
        column.addLayout(self.make_brand())
        column.addWidget(self.make_options(), 1)

        self.embed_button = QPushButton("Create vectors", objectName="primary")
        self.embed_button.setEnabled(False)
        column.addWidget(self.embed_button)

        self.progress = QProgressBar(textVisible=False)
        self.progress.setRange(0, 0)  # moves without showing a percentage
        self.progress.setFixedHeight(4)
        keep_space = self.progress.sizePolicy()
        keep_space.setRetainSizeWhenHidden(True)
        self.progress.setSizePolicy(keep_space)
        self.progress.hide()
        column.addWidget(self.progress)

        self.status = QLabel("Choose a document to get started.", objectName="status")
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(34)
        self.status.setAlignment(Qt.AlignmentFlag.AlignTop)
        column.addWidget(self.status)
        return panel

    def make_brand(self):
        row = QHBoxLayout()
        row.addWidget(make_icon(32))
        row.addWidget(QLabel("cato", objectName="brand"))
        row.addStretch()
        row.addWidget(QLabel("RAG", objectName="tag"))
        return row

    def make_options(self):
        """Everything above the main button. It scrolls when the window is small."""
        options = QWidget(objectName="options")
        column = QVBoxLayout(options)
        column.setContentsMargins(0, 4, 0, 0)
        column.setSpacing(9)

        column.addWidget(make_heading("1. Document"))
        self.file_button = QPushButton("Drop a file here\nor click to choose", objectName="file")
        self.file_button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        column.addWidget(self.file_button)

        column.addWidget(make_heading("2. Algorithm"))
        column.addLayout(self.make_algorithms())
        self.pretrained_button = QPushButton("Use pretrained vectors (optional)")
        self.pretrained_button.setObjectName("small")
        self.pretrained_button.hide()
        column.addWidget(self.pretrained_button)

        column.addWidget(make_heading("3. Options"))
        self.size = SpinBox(10, 2000, 150)
        self.overlap = SpinBox(0, 1000, 30)
        self.dimensions = SpinBox(2, 1000, 100)
        self.dimensions_field = make_field("Vector length", self.dimensions)
        column.addWidget(make_field("Words per chunk", self.size))
        column.addWidget(make_field("Overlap, in words", self.overlap))
        column.addWidget(self.dimensions_field)
        column.addStretch()

        scroll = QScrollArea(widgetResizable=True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(options)
        return scroll

    def make_algorithms(self):
        grid = QGridLayout()
        grid.setSpacing(8)
        group = QButtonGroup(self)  # only one can be checked
        self.algorithm_buttons = {}
        for index, (name, hint) in enumerate(ALGORITHMS.items()):
            button = QPushButton(f"{name}\n{hint}", objectName="algorithm", checkable=True)
            group.addButton(button)
            grid.addWidget(button, index // 2, index % 2)
            self.algorithm_buttons[name] = button
        self.algorithm_buttons["BERT"].setChecked(True)
        return grid

    # Right: the results

    def make_results(self):
        self.results = QStackedWidget()
        self.results.setContentsMargins(26, 24, 26, 22)
        self.results.addWidget(self.make_empty_page())
        self.results.addWidget(self.make_results_page())
        return self.results

    def make_empty_page(self):
        page = QFrame(objectName="empty")
        column = QVBoxLayout(page)
        column.setSpacing(16)
        column.addStretch()
        for widget in (
            make_icon(72),
            QLabel("Give your document\na new dimension.", objectName="title"),
            QLabel("Your chunks and their vectors will appear here.", objectName="muted"),
        ):
            widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
            column.addWidget(widget)
        column.addStretch()
        return page

    def make_results_page(self):
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)

        self.summary = QLabel(objectName="summary")
        column.addWidget(self.summary)

        self.chunk_list = QListWidget()
        self.chunk_list.setUniformItemSizes(True)  # stays fast with many chunks
        self.chunk_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.chunk_text = QPlainTextEdit(readOnly=True)
        chunks = QSplitter(childrenCollapsible=False, handleWidth=12)
        chunks.addWidget(self.chunk_list)
        chunks.addWidget(self.chunk_text)
        chunks.setSizes([260, 480])
        column.addWidget(chunks, 3)

        heading = QHBoxLayout()
        heading.addWidget(make_heading("Vector"))
        heading.addStretch()
        heading.addWidget(QLabel("grey: negative · green: positive", objectName="muted"))
        column.addLayout(heading)
        self.vector_strip = VectorStrip()
        column.addWidget(self.vector_strip)
        self.vector_text = QPlainTextEdit(readOnly=True, objectName="vector")
        column.addWidget(self.vector_text, 1)

        self.copy_button = QPushButton("Copy vectors")
        self.model_button = QPushButton("Save model")
        self.sql_button = QPushButton("Download SQL", objectName="primary")
        buttons = QHBoxLayout()
        buttons.addWidget(self.copy_button)
        buttons.addWidget(self.model_button)
        buttons.addStretch()
        buttons.addWidget(self.sql_button)
        column.addLayout(buttons)
        return page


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
