"""These tests need PostgreSQL with pgvector: see CONTRIBUTING.md. Without it, they are skipped."""

import os
import zlib

import numpy as np
import psycopg
import pytest
from fastapi.testclient import TestClient

from cato_rag.service import indexes
from cato_rag.service.api import create_app
from cato_rag.service.config import Config
from cato_rag.service.worker import work_once

DATABASE_URL = os.environ.get("DATABASE_URL")
ADMINISTRATOR = {"Authorization": "Bearer administrator-key"}
READER = {"Authorization": "Bearer reader-key"}


class ToyModel:
    """Counts words: fast, and enough to know which passage is the closest."""

    dimensions = 64

    def __init__(self):
        self.embedded = 0

    def embed_question(self, question):
        vector = np.full(self.dimensions, 0.001)
        for word in question.lower().split():
            vector[zlib.crc32(word.strip("?.,!").encode()) % self.dimensions] += 1
        return vector / np.linalg.norm(vector)

    def embed_passages(self, passages):
        self.embedded += len(passages)
        return np.vstack([self.embed_question(passage) for passage in passages])


@pytest.fixture
def models(monkeypatch):
    models = {"first": ToyModel(), "second": ToyModel()}
    monkeypatch.setattr(indexes, "MODELS", models)
    return models


@pytest.fixture
def config(models):
    if not DATABASE_URL:
        pytest.skip("DATABASE_URL is not set")
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        tables = "vectors_first, vectors_second, chunks, documents, indexes"
        connection.execute(f"DROP TABLE IF EXISTS {tables}")
    return Config(
        database_url=DATABASE_URL,
        default_model="first",
        administrator_key="administrator-key",
        reader_key="reader-key",
        max_file_megabytes=1,
    )


@pytest.fixture
def client(config):
    """An administrator. The worker does not run by itself: call `work` instead."""
    with TestClient(create_app(config, work=False), headers=ADMINISTRATOR) as client:
        yield client


@pytest.fixture
def work(client):
    def work():
        while work_once(client.app.state.pool):
            pass

    return work


@pytest.fixture
def library(client, work):
    """A collection with three documents."""
    documents = {
        "bakery.txt": "The bakery sells warm bread every morning.",
        "invoice.txt": "The invoice of March must be paid in April.",
        "sky.txt": "The telescope shows the rings of Saturn.",
    }
    for name, text in documents.items():
        client.put(f"/api/collections/test/documents/{name}", content=text)
    work()
    return documents
