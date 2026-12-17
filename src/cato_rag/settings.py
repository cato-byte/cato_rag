"""Remember how to connect to each database.

Passwords and keys go to the system keyring, never to the settings file. Without a keyring, they are
kept in memory until the app closes.
"""

import json
from pathlib import Path

import keyring
from keyring.errors import KeyringError

FOLDER = Path.home() / ".cato-rag"
SECRETS = {"password", "api_key"}

# The fields of each database, with their usual values.
FIELDS = {
    "Postgres": {
        "host": "localhost",
        "port": "5432",
        "database": "postgres",
        "username": "postgres",
        "password": "",
    },
    "Qdrant": {"address": "http://localhost", "port": "6333", "api_key": ""},
    "Chroma folder": {"folder": str(FOLDER / "chroma")},
    "Chroma server": {"host": "localhost", "port": "8000"},
}

in_memory = {}


def save(database, fields):
    """Save the fields of a database. Return False if a secret could not be kept in the keyring."""
    kept = True
    public = dict(fields)
    for name in SECRETS & fields.keys():
        if fields[name]:
            public[name] = None  # None means: look in the keyring
            kept = save_secret(f"{database} {name}", fields[name])

    FOLDER.mkdir(exist_ok=True)
    everything = {**read_file(), database: public}
    settings_file().write_text(json.dumps(everything, indent=2), encoding="utf-8")
    return kept


def load(database):
    """Return the fields of a database, or None if it is not configured.

    A secret is None when it must be asked again.
    """
    fields = read_file().get(database)
    if fields is None:
        return None
    return {
        name: load_secret(f"{database} {name}") if value is None else value
        for name, value in fields.items()
    }


def save_secret(name, value):
    in_memory[name] = value
    try:
        keyring.set_password("cato-rag", name, value)
        return True
    except KeyringError:
        return False


def load_secret(name):
    if name in in_memory:
        return in_memory[name]
    try:
        return keyring.get_password("cato-rag", name)
    except KeyringError:
        return None


def read_file():
    if not settings_file().exists():
        return {}
    return json.loads(settings_file().read_text(encoding="utf-8"))


def settings_file():
    return FOLDER / "settings.json"
