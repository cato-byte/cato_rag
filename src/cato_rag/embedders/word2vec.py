"""Word2Vec: one vector per word, averaged over the chunk."""

import numpy as np
from gensim.models import KeyedVectors
from gensim.models import Word2Vec as Model
from gensim.utils import simple_preprocess


class Word2Vec:
    def __init__(self, dimensions=100, pretrained=None):
        """`pretrained` is an optional .bin or .txt file of word2vec vectors."""
        self.dimensions = dimensions
        self.pretrained = pretrained

    def fit(self, chunks):
        if self.pretrained:
            binary = str(self.pretrained).endswith(".bin")
            self.words = KeyedVectors.load_word2vec_format(self.pretrained, binary=binary)
            return

        sentences = [simple_preprocess(chunk) for chunk in chunks]
        if not any(sentences):
            raise ValueError("Word2Vec found no words in this file.")
        # One worker and a fixed seed give the same vectors every time.
        model = Model(
            sentences, vector_size=self.dimensions, min_count=1, epochs=50, workers=1, seed=0
        )
        self.words = model.wv

    def embed(self, chunks):
        return np.array([self.embed_chunk(chunk) for chunk in chunks])

    def embed_chunk(self, chunk):
        known = [word for word in simple_preprocess(chunk) if word in self.words]
        if not known:
            return np.zeros(self.words.vector_size)
        return self.words[known].mean(axis=0)
