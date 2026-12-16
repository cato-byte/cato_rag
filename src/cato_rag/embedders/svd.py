"""SVD: word counts (TF-IDF) reduced with Singular Value Decomposition."""

from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer


class Svd:
    def __init__(self, dimensions=100):
        self.dimensions = dimensions

    def fit(self, chunks):
        self.tfidf = TfidfVectorizer(max_features=5000)
        counts = self.tfidf.fit_transform(chunks)
        dimensions = min(self.dimensions, *counts.shape)  # SVD cannot give more
        self.svd = TruncatedSVD(dimensions, random_state=0).fit(counts)

    def embed(self, chunks):
        return self.svd.transform(self.tfidf.transform(chunks))
