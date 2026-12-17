"""Every database must behave the same way.

By default, Qdrant and Chroma run in memory and Postgres is replaced by a fake connection. To test
real servers, start them and set REAL_DATABASES=1, as the CI does.
"""

import os

import chromadb
import numpy as np
import pytest
from qdrant_client import QdrantClient

from cato_rag.batch import Batch
from cato_rag.databases import connect
from cato_rag.databases.chroma import Chroma, no_telemetry
from cato_rag.databases.postgres import Postgres
from cato_rag.databases.qdrant import Qdrant
from cato_rag.settings import FIELDS

REAL = "REAL_DATABASES" in os.environ
NAME = "cato_rag_test"


class FakeConnection:
    """Records the SQL instead of running it."""

    def __init__(self):
        self.statements = []

    def execute(self, sql, values=None):
        self.statements.append(sql)
        return self

    def fetchone(self):
        created = any(f'CREATE TABLE "{NAME}"' in sql for sql in self.statements)
        return [NAME if created else None]

    def close(self):
        pass


def open_database(kind):
    if kind == "Postgres":
        real = REAL and connect(kind, **{**FIELDS[kind], "password": "test"})
        return real or Postgres(FakeConnection())
    if kind == "Qdrant":
        real = REAL and connect(kind, **FIELDS[kind])
        return real or Qdrant(QdrantClient(":memory:"))
    real = REAL and connect("Chroma server", **FIELDS["Chroma server"])
    return real or Chroma(chromadb.EphemeralClient(no_telemetry()))


def read(database):
    """Return {chunk number: (source, content)}."""
    if isinstance(database, Postgres):
        rows = database.connection.execute(f"SELECT id, source, content FROM {NAME}").fetchall()
        return {number: (source, content) for number, source, content in rows}
    if isinstance(database, Qdrant):
        points, _ = database.client.scroll(NAME)
        return {point.id: (point.payload["source"], point.payload["content"]) for point in points}
    found = database.client.get_collection(NAME).get()
    sources = [metadata["source"] for metadata in found["metadatas"]]
    rows = zip(found["ids"], sources, found["documents"], strict=True)
    return {int(number): (source, content) for number, source, content in rows}


def make_batch(*chunks):
    sources = [f"file{number}.txt" for number in range(len(chunks))]
    vectors = np.random.default_rng(0).normal(size=(len(chunks), 4))
    return Batch(None, sources, list(chunks), vectors, {})


@pytest.mark.parametrize("kind", ["Postgres", "Qdrant", "Chroma"])
def test_saves_and_replaces_a_collection(kind):
    database = open_database(kind)
    assert not database.exists(NAME)

    database.save(NAME, make_batch("it's 100% one", "two", "three"))
    assert database.exists(NAME)
    if kind == "Postgres" and not REAL:
        assert any("'it''s 100% one'" in sql for sql in database.connection.statements)
        return  # a fake connection keeps no rows

    assert read(database) == {
        1: ("file0.txt", "it's 100% one"),
        2: ("file1.txt", "two"),
        3: ("file2.txt", "three"),
    }

    database.save(NAME, make_batch("new"), replace=True)
    assert read(database) == {1: ("file0.txt", "new")}
    database.close()


def test_postgres_replaces_in_one_transaction():
    connection = FakeConnection()
    Postgres(connection).save(NAME, make_batch("new"), replace=True)
    sql = connection.statements[0]
    steps = ["BEGIN", "DROP TABLE", "CREATE TABLE", "INSERT", "COMMIT"]
    assert sorted(steps, key=sql.index) == steps


def test_chroma_saves_more_chunks_than_one_request_allows(monkeypatch):
    database = Chroma(chromadb.EphemeralClient(no_telemetry()))
    monkeypatch.setattr(database.client, "get_max_batch_size", lambda: 2)
    database.save("many_chunks", make_batch("a", "b", "c", "d", "e"))
    assert database.client.get_collection("many_chunks").count() == 5


@pytest.mark.parametrize("database", ["Postgres", "Qdrant", "Chroma server"])
def test_connects_with_the_fields_of_the_settings(database):
    """Nothing listens on port 1: the fields must be accepted, then the connection refused."""
    with pytest.raises(ConnectionError, match=f"Cannot connect to {database}") as error:
        connect(database, **{**FIELDS[database], "port": "1"})
    assert not isinstance(error.value.__cause__, TypeError)


def test_chroma_folder_works_after_a_server(tmp_path):
    with pytest.raises(ConnectionError):
        connect("Chroma server", host="localhost", port="1")
    assert not connect("Chroma folder", folder=str(tmp_path)).exists(NAME)
