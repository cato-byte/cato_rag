"""The window where the user enters how to connect to a database."""

from contextlib import closing

from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from cato_rag import settings
from cato_rag.databases import connect
from cato_rag.gui.widgets import Status, Worker


class ConnectionWindow(QDialog):
    def __init__(self, database, parent=None):
        super().__init__(parent)
        self.database = database
        self.secrets_kept = True
        self.worker = None
        self.setWindowTitle(f"Connect to {database}")
        self.setFixedSize(460, 420)

        column = QVBoxLayout(self)
        column.setContentsMargins(24, 22, 24, 18)
        column.setSpacing(14)
        column.addLayout(self.make_form())
        column.addStretch()
        self.status = Status("Test the connection, then save it.")
        column.addWidget(self.status)
        column.addLayout(self.make_buttons())

    def make_form(self):
        form = QFormLayout()
        form.setSpacing(10)
        values = settings.load(self.database) or settings.FIELDS[self.database]
        self.inputs = {}
        for name, value in values.items():
            field = QLineEdit(value or "")
            if name in settings.SECRETS:
                field.setEchoMode(QLineEdit.EchoMode.Password)
            if name == "api_key":
                field.setPlaceholderText("Optional")
            form.addRow(name.replace("_", " ").capitalize(), field)
            self.inputs[name] = field
        return form

    def make_buttons(self):
        self.test_button = QPushButton("Test connection", autoDefault=False)
        self.save_button = QPushButton("Save", objectName="primary", default=True)
        self.test_button.clicked.connect(self.test)
        self.save_button.clicked.connect(self.save)
        row = QHBoxLayout()
        row.addWidget(self.test_button)
        row.addStretch()
        row.addWidget(self.save_button)
        return row

    def fields(self):
        return {name: field.text() for name, field in self.inputs.items()}

    def test(self):
        fields = self.fields()

        def work(report):
            with closing(connect(self.database, **fields)):
                return "It works."

        self.test_button.setEnabled(False)
        self.status.show_message("Connecting…")
        self.worker = Worker(work)
        self.worker.finished.connect(self.show_test)
        self.worker.start()

    def show_test(self):
        self.test_button.setEnabled(True)
        error = self.worker.error
        self.status.show_message(str(error or self.worker.result), error=bool(error))

    def save(self):
        self.secrets_kept = settings.save(self.database, self.fields())
        self.accept()

    def done(self, result):
        """Wait for a running test: Qt cannot close while a thread runs."""
        if self.worker:
            self.worker.wait()
        super().done(result)
