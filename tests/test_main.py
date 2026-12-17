import sys

import pytest

from cato_rag.__main__ import main


def run(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["cato-rag", *map(str, arguments)])
    main()


def test_embed_then_question(monkeypatch, capsys, tmp_path, sample):
    sql, model = tmp_path / "out.sql", tmp_path / "out.model"
    options = ["--algorithm", "SVD", "--size", 40, "--overlap", 10, "--dimensions", 5]
    run(monkeypatch, "embed", sample, *options, "--sql", sql, "--model", model)
    assert 'CREATE TABLE "sample_svd"' in sql.read_text(encoding="utf-8")
    assert "vector(5)" in sql.read_text(encoding="utf-8")

    run(monkeypatch, "question", "hot bread", "--model", model)
    assert 'FROM "sample_svd"' in capsys.readouterr().out
    run(monkeypatch, "question", "hot bread", "--model", model, "--vector")
    assert capsys.readouterr().out.startswith("[")


def test_embed_prints_vectors(monkeypatch, capsys, sample):
    run(monkeypatch, "embed", sample, "--algorithm", "PCA", "--size", 40, "--overlap", 10)
    assert capsys.readouterr().out.startswith("[")


def test_errors_are_short(monkeypatch):
    with pytest.raises(SystemExit, match="Error: Unsupported file type"):
        run(monkeypatch, "embed", "image.png")


def test_works_without_a_console(monkeypatch, sample):
    """The Windows app has no console: printing must not fail."""
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    run(monkeypatch, "embed", sample, "--algorithm", "SVD")
    print("progress", file=sys.stderr)
    sys.stderr.write("progress")
