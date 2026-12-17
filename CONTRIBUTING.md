# Contributing

## Set up

You need Python 3.11 or newer.

```sh
git clone https://github.com/cato-byte/cato_rag && cd cato_rag
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
cato-rag
```

To work on the web interface, start the service on port 8080, then:

```sh
cd web && npm install && npm run dev
```

## How the code is organised

| Folder | Role |
|---|---|
| `src/cato_rag/` | Reads, splits and embeds: shared by the service and the desktop app |
| `src/cato_rag/service/` | API and background worker. `__init__.py` lists its modules |
| `src/cato_rag/gui/`, `embedders/`, `databases/` | Desktop app |
| `web/` | React interface of the service. `api.ts` contains every call |

| File | Role |
|---|---|
| `files.py` | Reads the text of a file |
| `chunks.py` | Splits the text |
| `embedders/` | One file per algorithm, all with `fit` and `embed` |
| `sentence_model.py` | Runs the pretrained models |
| `sql.py` | Writes the SQL |
| `document.py` | Joins the steps above |
| `batch.py` | Embeds a folder and saves it in a database |
| `databases/` | One file per database, all with `exists`, `save` and `close` |
| `settings.py` | Remembers how to connect to each database |
| `gui/` | One file per page. `page.py` holds what they share, and `theme.qss` the style |
| `__main__.py` | The command line |

To add an algorithm, write a class with `fit` and `embed` in `embedders/`, add it to `EMBEDDERS`, and
add its hint to `HINTS` in `gui/options.py`.

To add a database, write a class with `exists`, `save` and `close` in `databases/`, add it to
`find_connector`, and add its fields to `FIELDS` in `settings.py`.

## Test

```sh
ruff check .
pytest
```

The regression tests compare the vectors with those saved in `tests/reference`. If you change the
vectors on purpose, update them with `python tests/test_embedders.py` and explain why in the changelog.

The tests of the service need PostgreSQL, and are skipped without it:

```sh
docker run -d --rm -p 5432:5432 -e POSTGRES_PASSWORD=test pgvector/pgvector:pg17
DATABASE_URL=postgresql://postgres:test@localhost/postgres pytest tests/service
(cd web && npm test)
```

**They delete the tables of the service: never use a real database.** `tests/check_service.py` checks a
running service with the real models, as the CI does.

The other tests need no server: Qdrant and Chroma run in memory, and Postgres is replaced by a fake
connection. GitHub Actions runs the same tests with real servers. To do it yourself:

```sh
docker run -d --rm -p 5432:5432 -e POSTGRES_PASSWORD=test pgvector/pgvector:pg17
docker run -d --rm -p 6333:6333 qdrant/qdrant
docker run -d --rm -p 8000:8000 chromadb/chroma
REAL_DATABASES=1 DATABASE_URL=postgresql://postgres:test@localhost/postgres pytest
```

## Build the Debian package

```sh
docker run --rm -v "$PWD:/app" -w /app python:3.11-bookworm packaging/build_and_check_deb.sh
```

## Release

1. Change the version in `src/cato_rag/__init__.py` and describe the changes in `CHANGELOG.md`.
2. Commit, then push a tag: `git tag v0.3.0 && git push origin main v0.3.0`

GitHub Actions tests the code, builds the packages and publishes the release only if everything works.
