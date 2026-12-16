import pytest
from PySide6.QtCore import QEventLoop
from PySide6.QtWidgets import QApplication, QFileDialog

from cato_rag.gui.window import Window


@pytest.fixture
def window():
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    yield window
    window.close()
    app.processEvents()


def embed(window):
    window.ui.embed_button.click()
    loop = QEventLoop()
    window.worker.finished.connect(loop.quit)
    loop.exec()


def use_small_chunks(window):
    window.ui.size.setValue(40)
    window.ui.overlap.setValue(10)


def test_embeds_a_file_and_saves_sql(window, sample, tmp_path, monkeypatch):
    assert not window.ui.embed_button.isEnabled()
    window.set_file(str(sample))
    window.ui.algorithm_buttons["SVD"].click()
    use_small_chunks(window)
    embed(window)

    assert window.ui.summary.text() == "10 chunks · 10 dimensions · SVD"
    assert window.ui.results.currentIndex() == 1
    assert window.ui.vector_text.toPlainText().startswith("[")
    assert window.ui.embed_button.isEnabled()

    file = tmp_path / "out.sql"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(file), ""))
    window.ui.sql_button.click()
    assert 'CREATE TABLE "sample_svd"' in file.read_text(encoding="utf-8")


def test_shows_errors(window, tmp_path):
    window.set_file(str(tmp_path / "image.png"))
    embed(window)
    assert "Unsupported" in window.ui.status.text()
    assert window.ui.status.property("error")
    assert window.ui.embed_button.isEnabled()


def test_shows_only_useful_options(window):
    ui = window.ui
    assert not ui.dimensions.isVisible()  # BERT has a fixed size
    ui.algorithm_buttons["Word2Vec"].click()
    assert ui.dimensions.isVisible()
    assert ui.pretrained_button.isVisible()
    ui.algorithm_buttons["PCA"].click()
    assert not ui.pretrained_button.isVisible()
