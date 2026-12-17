"""Measure the search with questions whose answer is known."""

from . import indexes
from .search import search

DEPTH = 5  # people rarely read further


def evaluate(connection, collection, questions):
    """Compare the complete indexes. `questions` is a list of (question, right document)."""
    return [
        {"model": index["model"], "active": index["active"]}
        | measure([
            find_rank(search(connection, collection, question, DEPTH, index["model"]), document)
            for question, document in questions
        ])
        for index in indexes.list_all(connection)
        if not index["missing"]
    ]  # fmt: skip


def find_rank(passages, document):
    """Return the position of the first passage of the right document, or None."""
    for rank, passage in enumerate(passages, start=1):
        if passage["document"] == document:
            return rank
    return None


def measure(ranks):
    """Summarise the ranks.

    Recall is how often the right document is found. The reciprocal rank also rewards a good
    position: 1 if the document comes first, 1/2 if second, 0 if it is not found.
    """
    found = [rank for rank in ranks if rank]
    return {
        "questions": len(ranks),
        "recall_at_5": len(found) / len(ranks),
        "mean_reciprocal_rank": sum(1 / rank for rank in found) / len(ranks),
    }
