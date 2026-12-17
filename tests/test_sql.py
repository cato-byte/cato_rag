"""The database test runs when DATABASE_URL points to a PostgreSQL server with pgvector."""

import os

import pytest

from cato_rag.document import embed_file, embed_question
from cato_rag.sql import format_vector, quote, search_sql, table_name


def test_formats_vectors_and_text():
    assert format_vector([0.5, -1, 1e-7]) == "[0.5,-1,1e-07]"
    assert quote("it's") == "'it''s'"


def test_names_the_table_after_the_file():
    assert table_name("My Report (v2).pdf", "PCA") == "my_report_v2_pca"
    assert table_name("文档.txt", "BERT") == "document_bert"
    assert len(table_name("x" * 200 + ".txt", "Word2Vec")) <= 63


@pytest.mark.skipif("DATABASE_URL" not in os.environ, reason="DATABASE_URL is not set")
@pytest.mark.parametrize("algorithm", ["BERT", "Word2Vec", "SVD", "PCA"])
def test_sql_works_in_pgvector(algorithm, tmp_path, sample):
    import psycopg

    file = tmp_path / "it's a test.txt"
    file.write_text(sample.read_text(encoding="utf-8") + r" It's 100% \ tricky; --", "utf-8")
    document = embed_file(file, algorithm, size=40, overlap=10)
    document.save_model(tmp_path / "model")

    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as database:
        database.execute(f'DROP TABLE IF EXISTS "{document.table()}"')
        database.execute(document.to_sql())
        table, vector = embed_question(tmp_path / "model", document.chunks[3])
        rows = database.execute(search_sql(table, vector)).fetchall()

    assert rows[0] == (4, file.name, document.chunks[3])
