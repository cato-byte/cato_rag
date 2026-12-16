"""The embedding algorithms. They all work the same way:

embedder = EMBEDDERS["PCA"](dimensions=50)
embedder.fit(chunks)
vectors = embedder.embed(chunks)  # one row per chunk
"""

from .bert import Bert
from .pca import Pca
from .svd import Svd
from .word2vec import Word2Vec

EMBEDDERS = {"BERT": Bert, "Word2Vec": Word2Vec, "SVD": Svd, "PCA": Pca}
