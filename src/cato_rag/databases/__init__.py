"""The databases that can receive a batch. They all work the same way:

with closing(connect("Qdrant", address="http://localhost", port="6333", api_key="")) as database:
    if not database.exists("reports"):
        database.save("reports", batch)
"""


def connect(database, /, **fields):
    """Connect to a database, and check that it answers.

    The / lets `fields` contain another `database`: Postgres has a field with that name.
    """
    try:
        return find_connector(database)(**fields)
    except Exception as error:  # each library has its own errors
        reason = str(error).partition("\n")[0]  # the rest is technical
        raise ConnectionError(f"Cannot connect to {database}. {reason}") from error


def find_connector(database):
    """Load only the library we need: together they take several seconds."""
    match database:
        case "Postgres":
            from .postgres import connect
        case "Qdrant":
            from .qdrant import connect
        case "Chroma folder":
            from .chroma import connect_folder as connect
        case "Chroma server":
            from .chroma import connect_server as connect
    return connect
