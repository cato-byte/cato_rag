from cato_rag.service import worker

DOCUMENTS = "/api/collections/test/documents"


def send(client, name, text):
    return client.put(f"{DOCUMENTS}/{name}", content=text)


def find(client, name):
    return next(item for item in client.get(DOCUMENTS).json() if item["name"] == name)


def test_a_document_becomes_searchable(client, work):
    assert send(client, "mail/bread.txt", "Warm bread").json() == {"status": "waiting"}
    assert find(client, "mail/bread.txt")["status"] == "waiting"
    work()
    assert find(client, "mail/bread.txt")["status"] == "ready"
    assert client.get("/api/collections").json() == [{"name": "test", "documents": 1}]


def test_an_unchanged_document_is_not_embedded_again(client, library, work, models):
    before = models["first"].embedded
    for name, text in library.items():
        assert send(client, name, text).json() == {"status": "unchanged"}
    work()
    assert models["first"].embedded == before


def test_only_the_changed_document_is_embedded_again(client, library, work, models):
    before = models["first"].embedded
    send(client, "sky.txt", "The telescope shows Jupiter.")
    work()
    assert models["first"].embedded == before + 1


def test_the_old_version_stays_searchable_until_the_new_one_is_ready(client, library, work):
    def read():
        question = {"question": "telescope", "limit": 1}
        return client.post("/api/collections/test/search", json=question).json()[0]["content"]

    send(client, "sky.txt", "The telescope shows Jupiter.")
    assert "Saturn" in read()
    work()
    assert "Jupiter" in read()


def test_a_change_during_the_conversion_wins(client, work, monkeypatch):
    read_bytes = worker.read_bytes

    def change_while_reading(name, file):
        monkeypatch.setattr(worker, "read_bytes", read_bytes)
        send(client, "note.txt", "new version")
        return read_bytes(name, file)

    monkeypatch.setattr(worker, "read_bytes", change_while_reading)
    send(client, "note.txt", "old version")
    work()
    found = client.post("/api/collections/test/search", json={"question": "version"}).json()
    assert [passage["content"] for passage in found] == ["new version"]


def test_a_deleted_document_leaves_nothing(client, library):
    assert client.delete(f"{DOCUMENTS}/sky.txt").status_code == 204
    assert client.delete(f"{DOCUMENTS}/sky.txt").status_code == 404
    assert client.get("/api/indexes").json()[0]["passages"] == 2


def test_an_unreadable_document_says_why_and_can_be_sent_again(client, work):
    send(client, "broken.pdf", b"this is not a PDF")
    send(client, "good.txt", "Warm bread")
    work()
    assert find(client, "broken.pdf")["status"] == "failed"
    assert find(client, "broken.pdf")["error"]
    assert find(client, "good.txt")["status"] == "ready"
    assert send(client, "broken.pdf", b"this is not a PDF").json() == {"status": "waiting"}


def test_refuses_other_file_types_and_large_files(client):
    assert send(client, "photo.png", b"...").status_code == 415
    assert send(client, "large.txt", b"a" * (1024 * 1024 + 1)).status_code == 413
