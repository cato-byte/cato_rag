import pytest

from cato_rag.chunks import split_into_chunks


def test_chunks_share_the_overlap():
    assert split_into_chunks("a b c d e f g", size=3, overlap=1) == ["a b c", "c d e", "e f g"]


def test_last_chunk_can_be_shorter():
    assert split_into_chunks("a b c d", size=3, overlap=1) == ["a b c", "c d"]


def test_short_text_gives_one_chunk():
    assert split_into_chunks("a b", size=150, overlap=30) == ["a b"]


@pytest.mark.parametrize("overlap", [3, 4, -1])
def test_overlap_must_be_smaller_than_size(overlap):
    with pytest.raises(ValueError, match="overlap"):
        split_into_chunks("a b c", size=3, overlap=overlap)
