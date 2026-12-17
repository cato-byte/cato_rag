"""Find the passages closest to a question."""

from psycopg import sql

from . import indexes


def search(connection, collection, question, limit=5, model=None):
    """Return the closest passages, best first, from the active index or from another `model`."""
    model = model or indexes.active_model(connection)
    vector = indexes.MODELS[model].embed_question(question).tolist()

    # HNSW finds the neighbours first and filters the collection after, so it can return too few
    # passages. With this setting, the default since pgvector 1.0, it continues until it has enough.
    connection.execute("SET LOCAL hnsw.iterative_scan = strict_order")
    return connection.execute(
        sql.SQL("""
            SELECT documents.name AS document, chunks.number, chunks.content,
                   1 - (embedding <=> %(vector)s::vector) AS score
            FROM {table}
            JOIN chunks ON chunks.id = chunk_id
            JOIN documents ON documents.id = document_id
            WHERE collection = %(collection)s
            ORDER BY embedding <=> %(vector)s::vector
            LIMIT %(limit)s
            """).format(table=indexes.vector_table(model)),
        {"vector": vector, "collection": collection, "limit": limit},
    ).fetchall()
