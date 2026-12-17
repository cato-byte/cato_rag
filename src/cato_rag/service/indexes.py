"""The vectors, in one index per embedding model.

Vectors from two models cannot be compared. To change the model, we build a second index beside the
active one, then activate it. The search never stops, and going back is immediate.
"""

from psycopg import sql

from cato_rag.sentence_model import ENGLISH, MULTILINGUAL

MODELS = {"all-minilm-l6-v2": ENGLISH, "multilingual-e5-small": MULTILINGUAL}


class UnknownIndex(LookupError):
    """There is no index for this model."""


class IndexNotAllowed(ValueError):
    """The index is not in the right state for this change."""


def vector_table(model):
    return sql.Identifier(f"vectors_{model}")


def create(connection, model):
    """Create an empty index. The worker then fills it."""
    if model not in MODELS:
        raise UnknownIndex(f"Unknown model. Use one of: {', '.join(MODELS)}")

    connection.execute("INSERT INTO indexes (model) VALUES (%s) ON CONFLICT DO NOTHING", [model])
    connection.execute(
        sql.SQL("""
            CREATE TABLE IF NOT EXISTS {table} (
              chunk_id bigint PRIMARY KEY REFERENCES chunks ON DELETE CASCADE,
              embedding vector({dimensions}) NOT NULL
            )""").format(table=vector_table(model), dimensions=MODELS[model].dimensions)
    )
    connection.execute(
        sql.SQL(
            "CREATE INDEX IF NOT EXISTS {name} ON {table} USING hnsw (embedding vector_cosine_ops)"
        ).format(name=sql.Identifier(f"vectors_{model}_hnsw"), table=vector_table(model))
    )


def activate(connection, model):
    """Use this index for every search from now on."""
    missing = find(connection, model)["missing"]
    if missing:
        raise IndexNotAllowed(f"This index still misses {missing} passages.")
    connection.execute("UPDATE indexes SET active = false WHERE active")
    connection.execute("UPDATE indexes SET active = true WHERE model = %s", [model])


def delete(connection, model):
    if find(connection, model)["active"]:
        raise IndexNotAllowed("This index is in use. Activate another one first.")
    connection.execute("DELETE FROM indexes WHERE model = %s", [model])
    connection.execute(sql.SQL("DROP TABLE {}").format(vector_table(model)))


def list_all(connection):
    """List the indexes, with the number of passages that each one has and misses."""
    total = connection.execute("SELECT count(*) AS total FROM chunks").fetchone()["total"]
    rows = connection.execute("SELECT model, active FROM indexes ORDER BY created_at").fetchall()
    for row in rows:
        count = sql.SQL("SELECT count(*) AS passages FROM {}").format(vector_table(row["model"]))
        row |= connection.execute(count).fetchone()
        row["missing"] = total - row["passages"]
    return rows


def find(connection, model):
    for index in list_all(connection):
        if index["model"] == model:
            return index
    raise UnknownIndex(f"There is no index for {model}.")


def active_model(connection):
    return connection.execute("SELECT model FROM indexes WHERE active").fetchone()["model"]


def save_vectors(connection, model, chunk_ids, vectors):
    statement = sql.SQL(
        "INSERT INTO {} (chunk_id, embedding) VALUES (%s, %s) ON CONFLICT DO NOTHING"
    ).format(vector_table(model))
    rows = [(chunk, vector.tolist()) for chunk, vector in zip(chunk_ids, vectors, strict=True)]
    with connection.cursor() as cursor:
        cursor.executemany(statement, rows)
