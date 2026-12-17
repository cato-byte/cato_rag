"""Converts documents in the background.

The waiting work is in PostgreSQL, so a restart loses nothing and no other server is needed. Slow
steps run outside transactions: a document can change or disappear while we convert it, and then its
result is thrown away.
"""

import logging
import tempfile
import threading
from pathlib import Path, PurePosixPath

from psycopg import sql

from cato_rag.chunks import split_into_chunks
from cato_rag.files import read_text

from . import indexes

logger = logging.getLogger(__name__)

PAUSE = 1  # seconds between two checks when there is nothing to do
PAUSE_AFTER_ERROR = 15
FILL_SIZE = 64  # passages embedded at once when an index is filled


class Worker:
    def __init__(self, pool):
        self.pool = pool
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self.run, name="worker", daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.stopping.set()
        self.thread.join(timeout=30)

    def run(self):
        while not self.stopping.is_set():
            try:
                worked = work_once(self.pool)
            except Exception:  # such as a database that restarts: try again later
                logger.exception("The worker will try again in %s seconds", PAUSE_AFTER_ERROR)
                self.stopping.wait(PAUSE_AFTER_ERROR)
                continue
            if not worked:
                self.stopping.wait(PAUSE)


def work_once(pool):
    """Do one piece of work. Return False if there was nothing to do."""
    return convert_next_document(pool) or fill_next_index(pool)


def convert_next_document(pool):
    with pool.connection() as connection:
        document = connection.execute(
            "SELECT id, name, fingerprint, file FROM documents"
            " WHERE file IS NOT NULL ORDER BY updated_at LIMIT 1"
        ).fetchone()
        models = [index["model"] for index in indexes.list_all(connection)]
    if document is None:
        return False

    try:
        chunks = split_into_chunks(read_bytes(document["name"], document["file"]))
    except Exception as error:  # the file is unreadable: say why, and go on with the others
        logger.warning("Cannot read document %s: %s", document["id"], type(error).__name__)
        with pool.connection() as connection:
            finish(connection, document, error=str(error) or type(error).__name__)
        return True

    vectors = {model: indexes.MODELS[model].embed_passages(chunks) for model in models}
    with pool.connection() as connection:
        if finish(connection, document):
            replace_chunks(connection, document["id"], chunks, vectors)
    return True


def read_bytes(name, file):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"document{PurePosixPath(name).suffix}"
        path.write_bytes(file)
        return read_text(path)


def finish(connection, document, error=None):
    """Mark a document as converted. Return False if it changed in the meantime."""
    finished = connection.execute(
        "UPDATE documents SET file = NULL, error = %s WHERE id = %s AND fingerprint = %s",
        [error, document["id"], document["fingerprint"]],
    )
    return finished.rowcount > 0


def replace_chunks(connection, document_id, chunks, vectors):
    connection.execute("DELETE FROM chunks WHERE document_id = %s", [document_id])
    ids = [
        connection.execute(
            "INSERT INTO chunks (document_id, number, content) VALUES (%s, %s, %s) RETURNING id",
            [document_id, number, content],
        ).fetchone()["id"]
        for number, content in enumerate(chunks, start=1)
    ]
    # An index deleted in the meantime no longer has a table. Lock the others until we finish.
    remaining = connection.execute("SELECT model FROM indexes FOR SHARE").fetchall()
    for model in {row["model"] for row in remaining} & vectors.keys():
        indexes.save_vectors(connection, model, ids, vectors[model])


def fill_next_index(pool):
    """Embed some passages that an index misses, such as all of them when it is new."""
    with pool.connection() as connection:
        incomplete = [index for index in indexes.list_all(connection) if index["missing"]]
        if not incomplete:
            return False
        model = incomplete[0]["model"]
        missing = connection.execute(
            sql.SQL(
                "SELECT id, content FROM chunks WHERE NOT EXISTS"
                " (SELECT FROM {} WHERE chunk_id = chunks.id) ORDER BY id LIMIT %s"
            ).format(indexes.vector_table(model)),
            [FILL_SIZE],
        ).fetchall()

    vectors = indexes.MODELS[model].embed_passages([chunk["content"] for chunk in missing])
    with pool.connection() as connection:
        # Skip the passages that were deleted in the meantime.
        kept = connection.execute(
            "SELECT id FROM chunks WHERE id = ANY(%s) FOR KEY SHARE",
            [[chunk["id"] for chunk in missing]],
        ).fetchall()
        kept = {chunk["id"] for chunk in kept}
        rows = [(chunk["id"], vector) for chunk, vector in zip(missing, vectors, strict=True)]
        rows = [row for row in rows if row[0] in kept]
        indexes.save_vectors(connection, model, [row[0] for row in rows], [row[1] for row in rows])
    return True
