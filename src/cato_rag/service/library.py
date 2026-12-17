"""The documents of each collection."""

import hashlib
from pathlib import PurePosixPath

from cato_rag.files import READERS


class UnsupportedFile(ValueError):
    """The service cannot read this type of file."""


def add(connection, collection, name, file):
    """Receive a document. Return False if this version is already known."""
    if PurePosixPath(name).suffix.lower() not in READERS:
        raise UnsupportedFile(f"Unsupported file type. Use one of: {', '.join(READERS)}")

    received = connection.execute(
        """
        INSERT INTO documents (collection, name, fingerprint, file) VALUES (%s, %s, %s, %s)
        ON CONFLICT (collection, name) DO UPDATE
          SET fingerprint = excluded.fingerprint, file = excluded.file,
              error = NULL, updated_at = now()
          WHERE documents.fingerprint <> excluded.fingerprint OR documents.error IS NOT NULL
        RETURNING id
        """,
        [collection, name, hashlib.sha256(file).hexdigest(), file],
    ).fetchone()
    return received is not None


def list_collections(connection):
    return connection.execute(
        "SELECT collection AS name, count(*) AS documents FROM documents GROUP BY 1 ORDER BY 1"
    ).fetchall()


def list_documents(connection, collection):
    return connection.execute(
        """
        SELECT name, error, updated_at,
               CASE WHEN error IS NOT NULL THEN 'failed'
                    WHEN file IS NOT NULL THEN 'waiting'
                    ELSE 'ready' END AS status,
               (SELECT count(*) FROM chunks WHERE document_id = documents.id) AS passages
        FROM documents WHERE collection = %s ORDER BY name
        """,
        [collection],
    ).fetchall()


def delete(connection, collection, name):
    """Delete a document with its passages and vectors. Return False if it does not exist."""
    deleted = connection.execute(
        "DELETE FROM documents WHERE collection = %s AND name = %s", [collection, name]
    )
    return deleted.rowcount > 0
