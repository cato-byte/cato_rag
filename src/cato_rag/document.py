"""Turn a file into vectors: read it, split it, embed it."""

import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .chunks import split_into_chunks
from .embedders import EMBEDDERS
from .files import read_text
from .sql import format_vector, insert_sql, table_name


@dataclass
class Document:
    """A file's chunks and their vectors."""

    source: str
    algorithm: str
    embedder: object
    chunks: list[str]
    vectors: np.ndarray

    def to_text(self):
        return "\n".join(format_vector(vector) for vector in self.vectors)

    def table(self):
        return table_name(self.source, self.algorithm)

    def to_sql(self):
        sources = [self.source] * len(self.chunks)
        return insert_sql(self.table(), sources, self.chunks, self.vectors)

    def save_model(self, path):
        save_model(path, self.table(), self.embedder)


def embed_file(path, algorithm, size=150, overlap=30, **options):
    """Embed a file. `options` go to the algorithm, such as `dimensions`."""
    chunks = split_into_chunks(read_text(path), size, overlap)
    embedder = EMBEDDERS[algorithm](**options)
    embedder.fit(chunks)
    return Document(Path(path).name, algorithm, embedder, chunks, embedder.embed(chunks))


def save_model(path, table, embedder):
    """Save what is needed to embed questions later."""
    Path(path).write_bytes(pickle.dumps((table, embedder)))


def embed_question(model_path, question):
    """Return the table to search, and the vector of the question.

    Opening a model can run code hidden in it: only open models you saved yourself.
    """
    table, embedder = pickle.loads(Path(model_path).read_bytes())
    return table, embedder.embed([question])[0]
