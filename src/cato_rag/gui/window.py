"""The main window: connects the widgets to the code that makes vectors."""

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow

from cato_rag.document import embed_file
from cato_rag.files import READERS
from cato_rag.gui.layout import Layout
from cato_rag.sql import format_vector, table_name


class Worker(QThread):
    """Embeds a file in the background, so the window stays responsive."""

    done = Signal(object)
    failed = Signal(str)

    def __init__(self, path, algorithm, options):
        super().__init__()
        self.path = path
        self.algorithm = algorithm
        self.options = options

    def run(self):
        try:
            self.done.emit(embed_file(self.path, self.algorithm, **self.options))
        except Exception as error:  # any problem must reach the user, not close the app
            self.failed.emit(str(error))


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.path = None
        self.pretrained = None
        self.document = None

        self.ui = Layout()
        self.setCentralWidget(self.ui)
        self.setWindowTitle("Cato RAG")
        self.resize(1100, 720)
        self.setAcceptDrops(True)

        self.ui.file_button.clicked.connect(self.choose_file)
        self.ui.pretrained_button.clicked.connect(self.choose_pretrained)
        self.ui.embed_button.clicked.connect(self.embed)
        self.ui.chunk_list.currentRowChanged.connect(self.show_chunk)
        self.ui.copy_button.clicked.connect(self.copy_vectors)
        self.ui.sql_button.clicked.connect(self.save_sql)
        self.ui.model_button.clicked.connect(self.save_model)
        for button in self.ui.algorithm_buttons.values():
            button.toggled.connect(self.show_options)
        self.show_options()

    # Settings

    def algorithm(self):
        buttons = self.ui.algorithm_buttons
        return next(name for name, button in buttons.items() if button.isChecked())

    def show_options(self):
        """Show only the options that the algorithm uses."""
        word2vec = self.algorithm() == "Word2Vec"
        self.ui.pretrained_button.setVisible(word2vec)
        fixed = self.algorithm() == "BERT" or (word2vec and self.pretrained)
        self.ui.dimensions_field.setVisible(not fixed)

    def choose_file(self):
        types = " ".join(f"*{extension}" for extension in READERS)
        path, _ = QFileDialog.getOpenFileName(self, "Choose a file", "", f"Documents ({types})")
        if path:
            self.set_file(path)

    def set_file(self, path):
        self.path = path
        self.ui.file_button.setText(shorten(Path(path).name, self.ui.file_button))
        self.ui.embed_button.setEnabled(True)
        self.show_status("Ready.")

    def choose_pretrained(self):
        """Choose a vectors file. Cancelling goes back to training on the document."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose word2vec vectors", "", "Word2Vec vectors (*.bin *.txt)"
        )
        self.pretrained = path or None
        text = Path(path).name if path else "Use pretrained vectors (optional)"
        self.ui.pretrained_button.setText(shorten(text, self.ui.pretrained_button))
        self.show_options()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.set_file(event.mimeData().urls()[0].toLocalFile())

    # Creating vectors

    def embed(self):
        options = {"size": self.ui.size.value(), "overlap": self.ui.overlap.value()}
        options["dimensions"] = self.ui.dimensions.value()
        if self.algorithm() == "Word2Vec":
            options["pretrained"] = self.pretrained

        self.set_busy(True)
        first_time = " The first time, BERT is downloaded." if self.algorithm() == "BERT" else ""
        self.show_status(f"Creating vectors…{first_time}")

        self.worker = Worker(self.path, self.algorithm(), options)
        self.worker.done.connect(self.show_document)
        self.worker.failed.connect(lambda message: self.show_status(message, error=True))
        self.worker.finished.connect(lambda: self.set_busy(False))
        self.worker.start()

    def set_busy(self, busy):
        self.ui.progress.setVisible(busy)
        self.ui.embed_button.setEnabled(not busy)

    def show_status(self, message, error=False):
        self.ui.status.setText(message)
        self.ui.status.setProperty("error", error)
        self.ui.status.style().polish(self.ui.status)  # applies the error colour

    def closeEvent(self, event):
        """Wait for the running work: Qt cannot close while a thread runs."""
        if hasattr(self, "worker"):
            self.worker.wait()
        super().closeEvent(event)

    # Results

    def show_document(self, document):
        self.document = document
        chunks, dimensions = document.vectors.shape
        self.ui.summary.setText(f"{chunks} chunks · {dimensions} dimensions · {document.algorithm}")
        self.ui.chunk_list.clear()
        self.ui.chunk_list.addItems(document.chunks)
        self.ui.chunk_list.setCurrentRow(0)
        self.ui.results.setCurrentIndex(1)
        self.show_status("Done.")

    def show_chunk(self, row):
        if row < 0:  # the list is being refilled
            return
        vector = self.document.vectors[row]
        self.ui.chunk_text.setPlainText(self.document.chunks[row])
        self.ui.vector_strip.set_vector(vector.tolist())
        self.ui.vector_text.setPlainText(format_vector(vector))

    def copy_vectors(self):
        QApplication.clipboard().setText(self.document.to_text())
        self.show_status("Vectors copied.")

    def save_sql(self):
        path = self.ask_where_to_save("SQL file (*.sql)", ".sql")
        if path:
            Path(path).write_text(self.document.to_sql(), encoding="utf-8")
            self.show_status(f"Saved {Path(path).name}")

    def save_model(self):
        path = self.ask_where_to_save("Cato RAG model (*.model)", ".model")
        if path:
            self.document.save_model(path)
            self.show_status(f"Saved {Path(path).name}")

    def ask_where_to_save(self, file_type, extension):
        name = table_name(self.document.source, self.document.algorithm) + extension
        return QFileDialog.getSaveFileName(self, "Save", name, file_type)[0]


def shorten(text, button):
    """Cut a long text in the middle, so it fits in the button."""
    width = button.width() - 32
    return button.fontMetrics().elidedText(text, Qt.TextElideMode.ElideMiddle, width)
