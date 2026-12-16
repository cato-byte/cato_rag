"""PCA: word counts (TF-IDF) reduced with Principal Component Analysis."""

from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer


class Pca:
    def __init__(self, dimensions=100):
        self.dimensions = dimensions

    def fit(self, chunks):
        if len(chunks) < 2:
            raise ValueError("PCA needs at least two chunks. Use smaller chunks or a longer file.")

        self.tfidf = TfidfVectorizer(max_features=5000)
        counts = self.tfidf.fit_transform(chunks).toarray()
        dimensions = min(self.dimensions, len(chunks) - 1, counts.shape[1])  # PCA cannot give more
        self.pca = PCA(dimensions, svd_solver="full").fit(counts)

    def embed(self, chunks):
        return self.pca.transform(self.tfidf.transform(chunks).toarray())
