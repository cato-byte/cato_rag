"""Regression tests: the vectors must stay the same from one version to the next.

After an intended change, update the reference vectors with: python tests/test_embedders.py
"""

import pickle
from pathlib import Path

import numpy as np
import pytest

from cato_rag.chunks import split_into_chunks
from cato_rag.embedders import EMBEDDERS, Pca, Svd, Word2Vec

REFERENCE = Path(__file__).parent / "reference"
DIMENSIONS = 8
TOLERANCE = 1e-3


def embed(algorithm, chunks):
    embedder = EMBEDDERS[algorithm](dimensions=DIMENSIONS)
    embedder.fit(chunks)
    return embedder, embedder.embed(chunks)


@pytest.mark.parametrize("algorithm", EMBEDDERS)
def test_vectors_match_the_reference(algorithm, chunks):
    _, vectors = embed(algorithm, chunks)
    reference = np.loadtxt(REFERENCE / f"{algorithm}.csv", delimiter=",")
    np.testing.assert_allclose(vectors, reference, atol=TOLERANCE)


@pytest.mark.parametrize("algorithm", EMBEDDERS)
def test_saved_model_gives_the_same_vectors(algorithm, chunks):
    embedder, vectors = embed(algorithm, chunks)
    reopened = pickle.loads(pickle.dumps(embedder))
    np.testing.assert_allclose(reopened.embed(chunks), vectors, atol=1e-6)


@pytest.mark.parametrize("algorithm", ["BERT", "SVD", "PCA"])
def test_question_finds_the_right_chunk(algorithm, chunks):
    embedder, vectors = embed(algorithm, chunks)
    question = embedder.embed(["How does yeast make bread dough rise?"])[0]
    similarity = vectors @ question / np.linalg.norm(vectors, axis=1) / np.linalg.norm(question)
    assert "yeast" in chunks[similarity.argmax()]


def test_dimensions_are_limited_by_the_number_of_chunks(chunks):
    for embedder, expected in ((Svd(1000), len(chunks)), (Pca(1000), len(chunks) - 1)):
        embedder.fit(chunks)
        assert embedder.embed(chunks).shape == (len(chunks), expected)


def test_pca_needs_two_chunks():
    with pytest.raises(ValueError, match="two chunks"):
        Pca().fit(["only one"])


def test_word2vec_uses_pretrained_vectors(tmp_path):
    file = tmp_path / "vectors.txt"
    file.write_text("2 3\nhello 1 2 3\nworld 3 4 5\n")
    embedder = Word2Vec(pretrained=str(file))
    embedder.fit([])
    assert embedder.embed(["Hello world!", "unknown"]).tolist() == [[2, 3, 4], [0, 0, 0]]


if __name__ == "__main__":
    text = (Path(__file__).parent / "sample.txt").read_text(encoding="utf-8")
    for name in EMBEDDERS:
        vectors = embed(name, split_into_chunks(text, size=40, overlap=10))[1]
        np.savetxt(REFERENCE / f"{name}.csv", vectors, delimiter=",", fmt="%.6f")
