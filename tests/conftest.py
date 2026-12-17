from pathlib import Path

import pytest

from cato_rag import settings
from cato_rag.chunks import split_into_chunks

SAMPLE = Path(__file__).parent / "sample.txt"


@pytest.fixture
def sample():
    return SAMPLE


@pytest.fixture
def chunks():
    return split_into_chunks(SAMPLE.read_text(encoding="utf-8"), size=40, overlap=10)


@pytest.fixture(autouse=True)
def private_settings(tmp_path, monkeypatch):
    """Keep the tests away from your own settings."""
    monkeypatch.setattr(settings, "FOLDER", tmp_path / "settings")
    monkeypatch.setattr(settings, "in_memory", {})
