import pytest
from PySide6.QtCore import QEventLoop
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from cato_rag import settings
from cato_rag.gui.connection_window import ConnectionWindow
from cato_rag.gui.window import Window


@pytest.fixture
def window():
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    yield window
    window.close()
    app.processEvents()


def wait(worker):
    loop = QEventLoop()
    worker.finished.connect(loop.quit)
    loop.exec()


def start(page):
    page.options.buttons["SVD"].click()
    page.options.size.setValue(40)
    page.options.overlap.setValue(10)
    page.start_button.click()
    wait(page.worker)


def test_embeds_a_file_and_saves_sql(window, sample, tmp_path, monkeypatch):
    page = window.document_page
    assert not page.start_button.isEnabled()
    page.set_source(str(sample))
    start(page)

    assert page.summary.text() == "10 chunks · 10 dimensions · SVD"
    assert page.results.currentIndex() == 1
    assert page.vector_text.toPlainText().startswith("[")
    assert page.start_button.isEnabled()

    file = tmp_path / "out.sql"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(file), ""))
    page.sql_button.click()
    assert 'CREATE TABLE "sample_svd"' in file.read_text(encoding="utf-8")


def test_shows_errors(window, tmp_path):
    page = window.document_page
    page.set_source(str(tmp_path / "image.png"))
    start(page)
    assert "Unsupported" in page.status.text()
    assert page.status.property("error")
    assert page.start_button.isEnabled()


def test_shows_only_useful_options(window):
    options = window.document_page.options
    assert not options.dimensions.isVisible()  # BERT has a fixed size
    options.buttons["Word2Vec"].click()
    assert options.dimensions.isVisible()
    assert options.pretrained_button.isVisible()
    options.buttons["PCA"].click()
    assert not options.pretrained_button.isVisible()


def test_exports_a_folder_and_asks_before_replacing(window, sample, tmp_path, monkeypatch):
    settings.save("Chroma folder", {"folder": str(tmp_path / "chroma")})
    page = window.batch_page
    page.database.setCurrentText("Chroma folder")
    page.set_source(str(sample.parent / "documents"))
    start(page)
    assert "in documents_svd." in page.status.text()
    assert page.model_button.isEnabled()

    questions = []
    yes = QMessageBox.StandardButton.Yes
    monkeypatch.setattr(QMessageBox, "question", lambda *texts: questions.append(texts) or yes)
    start(page)  # stops because the collection exists, then asks and starts again
    wait(page.worker)
    assert len(questions) == 1
    assert "in documents_svd." in page.status.text()


def test_asks_to_configure_the_database(window, sample, monkeypatch):
    opened = []
    monkeypatch.setattr(ConnectionWindow, "exec", lambda self: opened.append(self.database))
    page = window.batch_page
    page.set_source(str(sample.parent / "documents"))
    page.start_button.click()
    assert opened == ["Postgres"]
    assert "Configure Postgres first" in page.status.text()
    assert page.worker is None


def test_keeps_the_name_typed_by_the_user(window, sample):
    page = window.batch_page
    page.set_source(str(sample.parent / "documents"))
    assert page.name.text() == "documents_bert"
    page.options.buttons["PCA"].click()
    assert page.name.text() == "documents_pca"
    page.name.setText("mine")
    page.name.setModified(True)  # as typing does
    page.options.buttons["SVD"].click()
    assert page.name.text() == "mine"


def test_connection_window_tests_and_saves(window, tmp_path):
    connection = ConnectionWindow("Chroma folder", window)
    connection.inputs["folder"].setText(str(tmp_path / "chroma"))
    connection.test_button.click()
    wait(connection.worker)
    assert connection.status.text() == "It works."
    connection.save_button.click()
    assert settings.load("Chroma folder") == {"folder": str(tmp_path / "chroma")}
