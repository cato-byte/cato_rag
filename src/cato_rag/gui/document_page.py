"""The Document page: turn one file into vectors, and look at them."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from cato_rag.document import embed_file
from cato_rag.files import READERS
from cato_rag.gui.page import Page
from cato_rag.gui.vector_strip import VectorStrip
from cato_rag.gui.widgets import make_heading, make_icon
from cato_rag.sql import format_vector


class DocumentPage(Page):
    def __init__(self):
        super().__init__("document", "Create vectors")
        self.document = None
        self.chunk_list.currentRowChanged.connect(self.show_chunk)
        self.copy_button.clicked.connect(self.copy_vectors)
        self.sql_button.clicked.connect(self.save_sql)
        self.model_button.clicked.connect(self.save_model)

    def make_results(self):
        self.results = QStackedWidget()
        self.results.setContentsMargins(26, 24, 26, 22)
        self.results.addWidget(self.make_empty_page())
        self.results.addWidget(self.make_vectors_page())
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

    def make_vectors_page(self):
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

    # Creating vectors

    def choose_source(self):
        types = " ".join(f"*{extension}" for extension in READERS)
        path, _ = QFileDialog.getOpenFileName(self, "Choose a file", "", f"Documents ({types})")
        if path:
            self.set_source(path)

    def start(self):
        path, algorithm, values = self.source, self.options.algorithm(), self.options.values()
        first_time = " The first time, BERT is downloaded." if algorithm == "BERT" else ""
        self.status.show_message(f"Creating vectors…{first_time}")
        self.run(lambda report: embed_file(path, algorithm, **values))

    def show_result(self, document):
        self.document = document
        chunks, dimensions = document.vectors.shape
        self.summary.setText(f"{chunks} chunks · {dimensions} dimensions · {document.algorithm}")
        self.chunk_list.clear()
        self.chunk_list.addItems(document.chunks)
        self.chunk_list.setCurrentRow(0)
        self.results.setCurrentIndex(1)
        self.status.show_message("Done.")

    # Using the vectors

    def show_chunk(self, row):
        if row < 0:  # the list is being refilled
            return
        vector = self.document.vectors[row]
        self.chunk_text.setPlainText(self.document.chunks[row])
        self.vector_strip.set_vector(vector.tolist())
        self.vector_text.setPlainText(format_vector(vector))

    def copy_vectors(self):
        QApplication.clipboard().setText(self.document.to_text())
        self.status.show_message("Vectors copied.")

    def save_sql(self):
        path = self.ask_where_to_save("SQL file (*.sql)", ".sql")
        if path:
            Path(path).write_text(self.document.to_sql(), encoding="utf-8")
            self.status.show_message(f"Saved {Path(path).name}")

    def save_model(self):
        path = self.ask_where_to_save("Cato RAG model (*.model)", ".model")
        if path:
            self.document.save_model(path)
            self.status.show_message(f"Saved {Path(path).name}")

    def ask_where_to_save(self, file_type, extension):
        name = self.document.table() + extension
        return QFileDialog.getSaveFileName(self, "Save", name, file_type)[0]
