"""PostgreSQL with the pgvector extension."""

import psycopg

from cato_rag.sql import insert_sql


def connect(host, port, database, username, password):
    return Postgres(
        psycopg.connect(
            host=host,
            port=port,
            dbname=database,
            user=username,
            password=password,
            connect_timeout=10,
            autocommit=True,
        )
    )


class Postgres:
    def __init__(self, connection):
        self.connection = connection

    def exists(self, name):
        found = self.connection.execute("SELECT to_regclass(%s)", [f'"{name}"']).fetchone()
        return found[0] is not None

    def save(self, name, batch, replace=False):
        """Save everything or nothing: if it fails, the old table stays."""
        self.connection.execute(
            insert_sql(name, batch.sources, batch.chunks, batch.vectors, replace)
        )

    def close(self):
        self.connection.close()
