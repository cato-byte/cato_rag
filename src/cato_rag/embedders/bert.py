"""BERT: a small pretrained sentence model (all-MiniLM-L6-v2)."""

from cato_rag.sentence_model import ENGLISH


class Bert:
    def __init__(self, dimensions=384):
        """The model always gives 384 dimensions, so `dimensions` has no effect."""

    def fit(self, chunks):
        """Nothing to learn: the model is already trained."""

    def embed(self, chunks):
        return ENGLISH.embed_passages(chunks)
