from pathlib import Path

import pytest

from cato_rag.chunks import split_into_chunks

SAMPLE = Path(__file__).parent / "sample.txt"


@pytest.fixture
def sample():
    return SAMPLE


@pytest.fixture
def chunks():
    return split_into_chunks(SAMPLE.read_text(encoding="utf-8"), size=40, overlap=10)
