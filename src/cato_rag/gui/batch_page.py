"""The Batch page: turn a folder into vectors, and save them in a database."""

from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cato_rag import settings
from cato_rag.batch import CollectionExists, export_folder
from cato_rag.gui.connection_window import ConnectionWindow
from cato_rag.gui.page import Page
from cato_rag.gui.widgets import ComboBox, make_heading
from cato_rag.sql import table_name


class BatchPage(Page):
    def __init__(self):
        super().__init__("folder", "Export to database")
        self.batch = None
        self.options.algorithm_changed.connect(self.suggest_name)
        self.database.currentTextChanged.connect(self.show_connection)
        self.configure_button.clicked.connect(self.configure)
        self.model_button.clicked.connect(self.save_model)
        self.show_connection()

    def make_results(self):
        panel = QWidget()
        column = QVBoxLayout(panel)
        column.setContentsMargins(26, 18, 26, 22)
        column.setSpacing(9)

        column.addWidget(make_heading("4. Database"))
        self.database = ComboBox()
        self.database.addItems(settings.FIELDS)
        self.configure_button = QPushButton("Configure…")
        row = QHBoxLayout()
        row.addWidget(self.database, 1)
        row.addWidget(self.configure_button)
        column.addLayout(row)
        self.connection = QLabel(objectName="muted")
        column.addWidget(self.connection)

        column.addWidget(make_heading("5. Collection name (a table, in Postgres)"))
        self.name = QLineEdit(placeholderText="Choose a folder first")
        column.addWidget(self.name)

        column.addWidget(make_heading("Progress"))
        self.log = QListWidget()
        column.addWidget(self.log, 1)

        self.model_button = QPushButton("Save model")
        self.model_button.setToolTip("You need the model to search with a question later.")
        self.model_button.setEnabled(False)
        row = QHBoxLayout()
        row.addWidget(self.model_button)
        row.addStretch()
        column.addLayout(row)
        return panel

    # Settings

    def choose_source(self):
        path = QFileDialog.getExistingDirectory(self, "Choose a folder")
        if path:
            self.set_source(path)

    def set_source(self, path):
        if not Path(path).is_dir():
            self.status.show_message("Choose a folder, not a file.", error=True)
            return
        super().set_source(path)
        self.suggest_name()

    def suggest_name(self):
        """Name the collection after the folder, unless the user typed a name."""
        if self.source and not self.name.isModified():
            self.name.setText(table_name(Path(self.source).name, self.options.algorithm()))

    def show_connection(self):
        fields = settings.load(self.database.currentText())
        if fields is None:
            self.connection.setText("Not configured yet. Click Configure to connect it.")
        else:
            public = [value for name, value in fields.items() if name not in settings.SECRETS]
            self.connection.setText("Configured: " + " · ".join(public))

    def configure(self):
        """Open the connection window. Return True if the user saved."""
        window = ConnectionWindow(self.database.currentText(), self)
        saved = bool(window.exec())
        self.show_connection()
        if saved and not window.secrets_kept:
            self.status.show_message("No keyring found: the password is kept until you close.")
        return saved

    # Exporting

    def start(self):
        self.export()

    def export(self, replace=False):
        database = self.database.currentText()
        fields = settings.load(database)
        if fields is None or None in fields.values():
            self.status.show_message(f"Configure {database} first, then export.", error=True)
            if not self.configure():
                return
            fields = settings.load(database)

        folder, algorithm, name = self.source, self.options.algorithm(), self.name.text()
        values = self.options.values()
        self.exported_name = name
        self.log.clear()
        self.run(
            lambda report: export_folder(
                folder, algorithm, database, fields, name, replace, report, **values
            )
        )

    def show_progress(self, message):
        self.status.show_message(message)
        self.log.addItem(message)
        self.log.scrollToBottom()

    def show_result(self, batch):
        self.batch = batch
        self.model_button.setEnabled(True)
        for source, problem in batch.failures.items():
            self.log.addItem(f"Skipped {source}: {problem}")
        done = f"Saved {len(batch.chunks)} chunks in {self.exported_name}."
        skipped = f" {len(batch.failures)} files skipped." if batch.failures else ""
        self.show_progress(done + skipped)

    def show_error(self, error):
        super().show_error(error)
        if isinstance(error, CollectionExists):
            question = f"{error}\n\nReplace it? Its current content will be deleted."
            answer = QMessageBox.question(self, "Replace the collection?", question)
            if answer == QMessageBox.StandardButton.Yes:
                self.export(replace=True)

    def save_model(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save", f"{self.exported_name}.model", "Cato RAG model (*.model)"
        )
        if path:
            self.batch.save_model(path, self.exported_name)
            self.status.show_message(f"Saved {Path(path).name}")
