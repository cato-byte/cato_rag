"""Turn a file into vectors: read it, split it, embed it."""

import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .chunks import split_into_chunks
from .embedders import EMBEDDERS
from .files import read_text
from .sql import format_vector, insert_sql, search_sql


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

    def to_sql(self):
        return insert_sql(self.source, self.algorithm, self.chunks, self.vectors)

    def save_model(self, path):
        """Save what is needed to embed questions later."""
        model = (self.source, self.algorithm, self.embedder)
        Path(path).write_bytes(pickle.dumps(model))


def embed_file(path, algorithm, size=150, overlap=30, **options):
    """Embed a file. `options` go to the algorithm, such as `dimensions`."""
    chunks = split_into_chunks(read_text(path), size, overlap)
    embedder = EMBEDDERS[algorithm](**options)
    embedder.fit(chunks)
    return Document(Path(path).name, algorithm, embedder, chunks, embedder.embed(chunks))


def question_sql(model_path, question):
    """Return SQL that finds the chunks closest to a question.

    Opening a model can run code hidden in it: only open models you saved yourself.
    """
    source, algorithm, embedder = pickle.loads(Path(model_path).read_bytes())
    return search_sql(source, algorithm, embedder.embed([question])[0])
