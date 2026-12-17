"""The main window: one tab per page."""

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QTabBar,
    QVBoxLayout,
    QWidget,
)

from cato_rag.gui.batch_page import BatchPage
from cato_rag.gui.document_page import DocumentPage
from cato_rag.gui.widgets import make_icon


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Cato RAG")
        self.setMinimumSize(900, 640)
        self.resize(1100, 760)
        self.setAcceptDrops(True)

        self.document_page = DocumentPage()
        self.batch_page = BatchPage()
        self.pages = QStackedWidget()
        self.pages.addWidget(self.document_page)
        self.pages.addWidget(self.batch_page)

        content = QWidget()
        column = QVBoxLayout(content)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self.make_header())
        column.addWidget(self.pages, 1)
        self.setCentralWidget(content)

    def make_header(self):
        self.tabs = QTabBar(expanding=False, drawBase=False)
        self.tabs.addTab("Document")
        self.tabs.addTab("Batch")
        self.tabs.currentChanged.connect(self.pages.setCurrentIndex)

        header = QFrame(objectName="header")
        row = QHBoxLayout(header)
        row.setContentsMargins(22, 0, 22, 0)
        row.setSpacing(10)
        row.addWidget(make_icon(32))
        row.addWidget(QLabel("cato", objectName="brand"))
        row.addWidget(QLabel("RAG", objectName="tag"), alignment=Qt.AlignmentFlag.AlignVCenter)
        row.addSpacing(24)
        row.addWidget(self.tabs)
        row.addStretch()
        return header

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.pages.currentWidget().set_source(event.mimeData().urls()[0].toLocalFile())

    def closeEvent(self, event):
        if self.document_page.is_busy() or self.batch_page.is_busy():
            answer = QMessageBox.question(
                self, "Close Cato RAG?", "Work is still running. Stop it and close?"
            )
            if answer == QMessageBox.StandardButton.Yes:
                os._exit(0)  # a running calculation cannot be stopped in another way
            event.ignore()
