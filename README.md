# Cato RAG

Search your documents by meaning, from any application.

Ask *"When must I pay?"* and find *"Invoice 2041 is due before 31 March"*, even though the words are
different. With a language model, Cato RAG also writes the answer and gives its sources: this is
**retrieval-augmented generation (RAG)**.

![The result of a search](docs/images/service_search.png)

There are two ways to use it:

- **The service** keeps your documents searchable. Programs call its API, and people use its web
  interface.
- **The desktop app** turns files into vectors and sends them to your own database. It also shows how
  four embedding algorithms differ.

## Start the service

You need [Docker](https://docs.docker.com/get-docker/).

```sh
git clone https://github.com/cato-byte/cato_rag && cd cato_rag
cp .env.example .env   # then fill in the two secrets
docker compose up
```

Open <http://localhost:8080> and sign in with your administrator key. Only your computer can reach it.

To get answers as well as passages, add a [language model](docs/service.md#answers).

## Call it from your application

```sh
API=http://localhost:8080/api
AUTH="Authorization: Bearer $ADMINISTRATOR_KEY"

# Add or update a document. If it did not change, nothing happens.
curl -H "$AUTH" -T invoice.pdf $API/collections/accounting/documents/invoice.pdf

# Find passages
curl -H "$AUTH" --json '{"question": "When must I pay?"}' $API/collections/accounting/search

# Get an answer with its sources
curl -H "$AUTH" --json '{"question": "When must I pay?"}' $API/collections/accounting/ask
```

<http://localhost:8080/docs> describes every route.

## How it works

```mermaid
flowchart LR
    people[People] --> web[React interface] --> api
    programs[Other applications] --> api[FastAPI]
    api --> database[(PostgreSQL<br/>documents, vectors)]
    worker[Background worker] --> database
    api -. question + passages .-> llm[Language model]
    llm -. traces .-> langfuse[Langfuse]
```

- **Only changed documents are converted again**, in the background. The old version stays searchable
  until the new one is ready.
- **You can change the embedding model without stopping the search**: build a second index, compare both
  on your own questions, then activate the better one.
- **Two roles**: readers search, administrators also change documents and models.

[The service guide](docs/service.md) explains the design, the configuration and the limits.

## Desktop app

[Download it](https://github.com/cato-byte/cato_rag/releases) for Windows or Debian. With Python 3.11 or
newer: `pipx install "./FILE.whl[desktop]"`, then `cato-rag`.

![The desktop app](docs/images/results.png)

Choose a file and an algorithm (BERT, Word2Vec, SVD or PCA), look at the vectors, and save them in
PostgreSQL, Qdrant or Chroma. Everything stays on your computer. See the
[user guide](docs/user_guide.md) and [how the algorithms work](docs/algorithms.md).

## Documentation

- [Service guide](docs/service.md)
- [Desktop user guide](docs/user_guide.md)
- [Algorithm guide](docs/algorithms.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
