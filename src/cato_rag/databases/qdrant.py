"""Qdrant, on this computer, in Docker or online."""

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams


def connect(address, port, api_key):
    client = QdrantClient(url=address, port=int(port), api_key=api_key or None, timeout=30)
    client.get_collections()  # fails if Qdrant does not answer
    return Qdrant(client)


class Qdrant:
    def __init__(self, client):
        self.client = client

    def exists(self, name):
        return self.client.collection_exists(name)

    def save(self, name, batch, replace=False):
        if replace:
            self.client.delete_collection(name)

        size = batch.vectors.shape[1]
        self.client.create_collection(
            name, vectors_config=VectorParams(size=size, distance=Distance.COSINE)
        )
        self.client.upload_collection(
            name,
            vectors=batch.vectors,
            payload=[
                {"source": source, "content": chunk}
                for source, chunk in zip(batch.sources, batch.chunks, strict=True)
            ],
            ids=range(1, len(batch.chunks) + 1),
            wait=True,
        )

    def close(self):
        self.client.close()
