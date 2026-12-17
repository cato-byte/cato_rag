import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient
from langfuse import Langfuse
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from cato_rag.service import indexes
from cato_rag.service.api import create_app
from cato_rag.service.evaluation import measure
from cato_rag.service.llm import LanguageModel, LanguageModelError
from cato_rag.service.search import search

from .conftest import READER

SEARCH = "/api/collections/test/search"
ASK = "/api/collections/test/ask"


def test_finds_the_closest_passage_first(client, library):
    found = client.post(SEARCH, json={"question": "warm bread", "limit": 2}).json()
    assert [passage["document"] for passage in found][0] == "bakery.txt"
    assert len(found) == 2
    assert found[0]["score"] > found[1]["score"]


def test_a_small_collection_is_found_among_many_documents(client, library, models):
    """HNSW filters after its search: without an iterative scan, this returns nothing."""
    with client.app.state.pool.connection() as connection:
        add_many_documents(connection, models["first"], 500)
        connection.execute("SET LOCAL enable_sort = off")  # makes PostgreSQL use the HNSW index
        found = search(connection, "test", "bread number", limit=3)
    assert {passage["document"] for passage in found} == library.keys()


def add_many_documents(connection, model, count):
    """Fill another collection with passages that are all closer to the question."""
    connection.execute(
        """
        WITH added AS (
          INSERT INTO documents (collection, name, fingerprint)
          SELECT 'large', n, n FROM generate_series(1, %s) AS n RETURNING id
        )
        INSERT INTO chunks (document_id, number, content) SELECT id, 1, 'bread number' FROM added
        """,
        [count],
    )
    chunks = connection.execute("SELECT id FROM chunks WHERE content = 'bread number'").fetchall()
    noise = np.random.default_rng(0).normal(0, 0.01, (count, model.dimensions))
    vectors = model.embed_question("bread number") + noise
    indexes.save_vectors(connection, "first", [chunk["id"] for chunk in chunks], vectors)


def test_evaluation_compares_the_complete_indexes(client, library, work):
    client.put("/api/indexes/second")
    questions = [
        {"question": "Where is warm bread?", "document": "bakery.txt"},
        {"question": "telescope", "document": "missing.txt"},
    ]
    evaluate = "/api/collections/test/evaluation"
    assert len(client.post(evaluate, json={"questions": questions}).json()) == 1
    work()
    measures = client.post(evaluate, json={"questions": questions}).json()
    assert [item["model"] for item in measures] == ["first", "second"]
    assert measures[0]["recall_at_5"] == 0.5


def test_measure():
    assert measure([1, 2, None, None]) == {
        "questions": 4,
        "recall_at_5": 0.5,
        "mean_reciprocal_rank": 0.375,
    }


# ---------- Answers ----------


@pytest.fixture
def spans():
    return InMemorySpanExporter()


def make_model(spans, reply, requests=None):
    def handle(request):
        if requests is not None:
            requests.append(request)
        return reply

    return LanguageModel(
        "http://llm.test/v1",
        "toy",
        key="secret-key",
        transport=httpx.MockTransport(handle),
        tracer=Langfuse(
            public_key="test",
            secret_key="test",
            base_url="http://langfuse.test",
            span_exporter=spans,
            tracer_provider=TracerProvider(),
        ),
    )


def say(text):
    usage = {"prompt_tokens": 12, "completion_tokens": 3}
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}], "usage": usage})


def test_an_answer_gives_the_passages_it_cites_and_is_traced(config, library, spans):
    requests = []
    model = make_model(spans, say("In the morning [1]. Also [9]."), requests)
    with TestClient(create_app(config, model, work=False), headers=READER) as client:
        body = client.post(ASK, json={"question": "When is there warm bread?"}).json()

    assert body["answer"].startswith("In the morning")
    assert [source["document"] for source in body["sources"]] == ["bakery.txt"]
    assert requests[0].url == "http://llm.test/v1/chat/completions"
    [span] = spans.get_finished_spans()
    assert span.name == "answer"
    assert "secret-key" not in str(span.attributes)


def test_no_passage_means_no_call(config, spans):
    requests = []
    model = make_model(spans, say("Invented"), requests)
    with TestClient(create_app(config, model, work=False), headers=READER) as client:
        body = client.post(ASK, json={"question": "Anything?"}).json()
    assert body == {"answer": None, "sources": []}
    assert not requests


@pytest.mark.parametrize("reply", [httpx.Response(500), httpx.Response(200, json={})])
def test_a_broken_model_gives_a_clear_error(spans, reply):
    with pytest.raises(LanguageModelError):
        make_model(spans, reply).complete("answer", [])


def test_asking_needs_a_language_model(client):
    assert client.post(ASK, json={"question": "Anything?"}).status_code == 501
