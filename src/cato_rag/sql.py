"""Write vectors as SQL for PostgreSQL with pgvector."""

import re


def format_vector(vector):
    """Write a vector as text: [0.1,0.2,0.3]"""
    return "[" + ",".join(f"{value:.6g}" for value in vector) + "]"


def quote(text):
    """Write text as an SQL string."""
    return "'" + text.replace("'", "''") + "'"


def table_name(source, algorithm):
    """Name the table after the file or folder: report.pdf and PCA give report_pca."""
    stem = source.rsplit(".", 1)[0]
    name = re.sub(r"[^a-z0-9]+", "_", stem.lower()).strip("_") or "document"
    return f"{name[:50]}_{algorithm.lower()}"  # PostgreSQL allows 63 characters


def insert_sql(table, sources, chunks, vectors, replace=False):
    """Return SQL that creates a table and fills it with the chunks and their vectors."""
    drop = f'DROP TABLE IF EXISTS "{table}";\n\n' if replace else ""
    rows = ",\n".join(
        f"  ({number}, {quote(source)}, {quote(chunk)}, '{format_vector(vector)}')"
        for number, (source, chunk, vector) in enumerate(
            zip(sources, chunks, vectors, strict=True), start=1
        )
    )
    return f"""BEGIN;

CREATE EXTENSION IF NOT EXISTS vector;

{drop}CREATE TABLE "{table}" (
  id integer PRIMARY KEY,
  source text NOT NULL,
  content text NOT NULL,
  embedding vector({len(vectors[0])}) NOT NULL
);

INSERT INTO "{table}" (id, source, content, embedding) VALUES
{rows};

COMMIT;
"""


def search_sql(table, vector, limit=5):
    """Return SQL that finds the chunks closest to a vector."""
    return f"""SELECT id, source, content
FROM "{table}"
ORDER BY embedding <=> '{format_vector(vector)}'
LIMIT {limit};
"""
