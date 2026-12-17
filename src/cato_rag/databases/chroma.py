"""Chroma, in a folder of this computer or on a server."""

from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.errors import NotFoundError


def connect_folder(folder):
    return Chroma(chromadb.PersistentClient(Path(folder).expanduser(), no_telemetry()))


def connect_server(host, port):
    return Chroma(chromadb.HttpClient(host, int(port), settings=no_telemetry()))


def no_telemetry():
    """Return new settings each time, because Chroma modifies them."""
    return Settings(anonymized_telemetry=False)


class Chroma:
    def __init__(self, client):
        self.client = client

    def exists(self, name):
        try:
            self.client.get_collection(name, embedding_function=None)
            return True
        except NotFoundError:
            return False

    def save(self, name, batch, replace=False):
        if replace:
            self.client.delete_collection(name)

        collection = self.client.create_collection(
            name, embedding_function=None, configuration={"hnsw": {"space": "cosine"}}
        )
        step = self.client.get_max_batch_size()  # Chroma limits the size of each request
        for start in range(0, len(batch.chunks), step):
            end = min(start + step, len(batch.chunks))
            collection.add(
                ids=[str(number) for number in range(start + 1, end + 1)],
                embeddings=batch.vectors[start:end],
                documents=batch.chunks[start:end],
                metadatas=[{"source": source} for source in batch.sources[start:end]],
            )

    def close(self):
        self.client.close()
