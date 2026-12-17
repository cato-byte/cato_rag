def search(client):
    body = {"question": "warm bread", "limit": 1}
    return client.post("/api/collections/test/search", json=body).json()[0]["document"]


def test_changes_the_model_without_stopping_the_search(client, library, work, models):
    assert client.put("/api/indexes/second").json() == {
        "model": "second",
        "active": False,
        "passages": 0,
        "missing": 3,
    }
    assert client.post("/api/indexes/second/activate").status_code == 409  # incomplete
    assert search(client) == "bakery.txt"

    work()
    assert client.post("/api/indexes/second/activate").json()["active"]
    assert search(client) == "bakery.txt"
    assert client.get("/api/health").json()["model"] == "second"

    # Both indexes receive the new documents, so going back loses nothing.
    client.put("/api/collections/test/documents/new.txt", content="A new document")
    work()
    assert [index["missing"] for index in client.get("/api/indexes").json()] == [0, 0]
    assert client.post("/api/indexes/first/activate").status_code == 200


def test_the_active_index_cannot_be_deleted(client, library, work):
    assert client.delete("/api/indexes/first").status_code == 409
    client.put("/api/indexes/second")
    assert client.delete("/api/indexes/second").status_code == 204
    assert client.delete("/api/indexes/second").status_code == 404


def test_refuses_unknown_models(client):
    assert client.put("/api/indexes/unknown").status_code == 404
