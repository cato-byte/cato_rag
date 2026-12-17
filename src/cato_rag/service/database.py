"""Connections to PostgreSQL."""

from importlib.resources import files

from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import indexes

AZURE_SCOPE = "https://ossrdbms-aad.database.windows.net/.default"
STARTUP_LOCK = 20_261_217  # any fixed number: it makes two servers start one after the other


def open_pool(config):
    """Open the connections, and create the tables if they are missing."""
    pool = ConnectionPool(
        config.database_url,
        connection_class=choose_connection(config),
        kwargs={"row_factory": dict_row},
        min_size=1,
        max_size=8,
        open=False,
    )
    pool.open(wait=True, timeout=60)
    with pool.connection() as connection:
        connection.execute("SELECT pg_advisory_xact_lock(%s)", [STARTUP_LOCK])
        connection.execute(files(__package__).joinpath("schema.sql").read_text(encoding="utf-8"))
        if not indexes.list_all(connection):
            indexes.create(connection, config.default_model)
            indexes.activate(connection, config.default_model)
    return pool


def choose_connection(config):
    """Return a connection class that finds the password each time it connects."""
    if config.database_identity == "azure":
        from azure.identity import DefaultAzureCredential

        credential = DefaultAzureCredential()

        def find_password():  # a token lasts about an hour, and the library renews it
            return credential.get_token(AZURE_SCOPE).token

    elif config.database_password:
        find_password = config.database_password.get_secret_value
    else:
        return Connection

    class ConnectionWithPassword(Connection):
        @classmethod
        def connect(cls, conninfo="", **options):
            return super().connect(conninfo, password=find_password(), **options)

    return ConnectionWithPassword
