import keyring
import pytest
from keyring.errors import NoKeyringError

from cato_rag import settings

POSTGRES = {"host": "localhost", "password": "secret"}


@pytest.fixture
def vault(monkeypatch):
    """A keyring in memory."""
    vault = {}
    monkeypatch.setattr(keyring, "set_password", lambda _, name, value: vault.update({name: value}))
    monkeypatch.setattr(keyring, "get_password", lambda _, name: vault.get(name))
    return vault


def test_secrets_go_to_the_keyring_only(vault):
    assert settings.save("Postgres", POSTGRES)
    assert "secret" not in settings.settings_file().read_text()
    settings.in_memory.clear()  # as if the app had restarted
    assert settings.load("Postgres") == POSTGRES


def test_without_keyring_secrets_are_asked_again(monkeypatch):
    def fail(*_):
        raise NoKeyringError

    monkeypatch.setattr(keyring, "set_password", fail)
    monkeypatch.setattr(keyring, "get_password", fail)
    assert not settings.save("Postgres", POSTGRES)
    assert "secret" not in settings.settings_file().read_text()
    assert settings.load("Postgres") == POSTGRES
    settings.in_memory.clear()  # as if the app had restarted
    assert settings.load("Postgres") == {"host": "localhost", "password": None}


def test_an_empty_key_is_not_asked_again(vault):
    settings.save("Qdrant", {"address": "http://localhost", "api_key": ""})
    assert settings.load("Qdrant")["api_key"] == ""


def test_unknown_database_is_not_configured():
    assert settings.load("Postgres") is None
