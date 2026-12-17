import sys

import pytest

from cato_rag import settings
from cato_rag.__main__ import main
from cato_rag.batch import CollectionExists, check_name, embed_folder, export_folder, find_files
from cato_rag.databases import connect
from cato_rag.document import embed_question


@pytest.fixture
def folder(tmp_path, sample):
    """A folder with two good files, one broken file and files to ignore."""
    folder = tmp_path / "My Files"
    (folder / "more").mkdir(parents=True)
    (folder / ".hidden").mkdir()
    text = sample.read_text(encoding="utf-8")
    (folder / "a.txt").write_text(text, encoding="utf-8")
    (folder / "more" / "b.md").write_text(text[::-1], encoding="utf-8")
    (folder / "broken.pdf").write_text("not a PDF")
    (folder / "photo.png").write_text("")
    (folder / ".hidden" / "c.txt").write_text(text, encoding="utf-8")
    return folder


def test_finds_supported_files(folder):
    names = [path.name for path in find_files(folder)]
    assert names == ["a.txt", "broken.pdf", "b.md"]


@pytest.mark.parametrize("algorithm", ["Word2Vec", "SVD", "PCA"])
def test_embeds_all_files_together(folder, algorithm):
    batch = embed_folder(folder, algorithm, size=40, overlap=10, dimensions=5)
    assert batch.vectors.shape == (len(batch.chunks), 5)
    assert set(batch.sources) == {"a.txt", "more/b.md"}
    assert list(batch.failures) == ["broken.pdf"]


def test_refuses_to_overwrite(folder, tmp_path):
    target = ("SVD", "Chroma folder", {"folder": str(tmp_path / "chroma")}, "my_files")
    export_folder(folder, *target)
    with pytest.raises(CollectionExists):
        export_folder(folder, *target)
    export_folder(folder, *target, replace=True)


def test_refuses_an_empty_folder(tmp_path):
    with pytest.raises(ValueError, match="no file"):
        embed_folder(tmp_path, "SVD")


@pytest.mark.parametrize("name", ["", "ab", "Upper", "has space", 'quote"', "_start", "x" * 64])
def test_refuses_bad_names(name):
    with pytest.raises(ValueError, match="name"):
        check_name(name)


def test_export_command(folder, tmp_path, monkeypatch, capsys):
    chroma = {"folder": str(tmp_path / "chroma")}
    model = tmp_path / "files.model"
    command = ["export", str(folder), "--database", "Chroma folder", "--algorithm", "SVD"]
    monkeypatch.setattr(sys, "argv", ["cato-rag", *command, "--model", str(model)])
    with pytest.raises(SystemExit, match="not configured"):
        main()

    settings.save("Chroma folder", chroma)
    main()
    output = capsys.readouterr().out
    assert "Skipped broken.pdf" in output
    assert "in my_files_svd." in output

    name, vector = embed_question(model, "How is bread made?")
    collection = connect("Chroma folder", **chroma).client.get_collection(name)
    assert collection.query(query_embeddings=[vector], n_results=1)["ids"]
