"""What the pages have in common: settings on the left, results on the right."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from cato_rag.gui.options import Options
from cato_rag.gui.widgets import Status, Worker, make_heading, shorten


class Page(QWidget):
    """Each page defines `choose_source`, `start`, `show_result` and `make_results`."""

    def __init__(self, source_name, action):
        super().__init__()
        self.source = None
        self.worker = None

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.make_settings(source_name, action))
        row.addWidget(self.make_results(), 1)

        self.source_button.clicked.connect(self.choose_source)
        self.start_button.clicked.connect(self.start)

    def make_settings(self, source_name, action):
        panel = QFrame(objectName="settings")
        panel.setFixedWidth(302)
        column = QVBoxLayout(panel)
        column.setContentsMargins(22, 14, 22, 16)
        column.setSpacing(12)
        column.addWidget(self.make_options(source_name), 1)

        self.start_button = QPushButton(action, objectName="primary")
        self.start_button.setEnabled(False)
        column.addWidget(self.start_button)

        self.progress = QProgressBar(textVisible=False)
        self.progress.setRange(0, 0)  # moves without showing a percentage
        self.progress.setFixedHeight(4)
        keep_space = self.progress.sizePolicy()
        keep_space.setRetainSizeWhenHidden(True)
        self.progress.setSizePolicy(keep_space)
        self.progress.hide()
        column.addWidget(self.progress)

        self.status = Status(f"Choose a {source_name} to get started.")
        column.addWidget(self.status)
        return panel

    def make_options(self, source_name):
        """Everything above the main button. It scrolls when the window is small."""
        content = QWidget(objectName="options")
        column = QVBoxLayout(content)
        column.setContentsMargins(0, 4, 0, 0)
        column.setSpacing(9)

        column.addWidget(make_heading(f"1. {source_name.capitalize()}"))
        text = f"Drop a {source_name} here\nor click to choose"
        self.source_button = QPushButton(text, objectName="file")
        self.source_button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        column.addWidget(self.source_button)
        self.options = Options()
        column.addWidget(self.options)
        column.addStretch()

        scroll = QScrollArea(widgetResizable=True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(content)
        return scroll

    def set_source(self, path):
        self.source = path
        self.source_button.setText(shorten(Path(path).name, self.source_button))
        self.start_button.setEnabled(not self.is_busy())
        self.status.show_message("Ready.")

    # Work in the background

    def run(self, work):
        """Run `work(report)`, then call `show_result` or `show_error`."""
        self.start_button.setEnabled(False)
        self.progress.show()
        self.worker = Worker(work)
        self.worker.progress.connect(self.show_progress)
        self.worker.finished.connect(self.finish)
        self.worker.start()

    def finish(self):
        self.worker.wait()
        self.start_button.setEnabled(True)
        self.progress.hide()
        if self.worker.error:
            self.show_error(self.worker.error)
        else:
            self.show_result(self.worker.result)

    def is_busy(self):
        return self.worker is not None and self.worker.isRunning()

    def show_progress(self, message):
        self.status.show_message(message)

    def show_error(self, error):
        self.status.show_message(str(error), error=True)
