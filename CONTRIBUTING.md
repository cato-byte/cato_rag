# Contributing

## Set up

You need Python 3.11 or newer.

```sh
git clone https://github.com/cato-byte/cato_rag && cd cato_rag
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
cato-rag
```

## How the code is organised

| File | Role |
|---|---|
| `files.py` | Reads the text of a file |
| `chunks.py` | Splits the text |
| `embedders/` | One file per algorithm, all with `fit` and `embed` |
| `sql.py` | Writes the SQL |
| `document.py` | Joins the steps above |
| `gui/` | `layout.py` and `theme.qss` hold the design, `window.py` the behaviour |
| `__main__.py` | The command line |

To add an algorithm, write a class with `fit` and `embed` in `embedders/`, add it to `EMBEDDERS`, and
add its button in `gui/layout.py`.

## Test

```sh
ruff check .
pytest
```

The regression tests compare the vectors with those saved in `tests/reference`. If you change the
vectors on purpose, update them with `python tests/test_embedders.py` and explain why in the changelog.

To also test the SQL in a real database:

```sh
docker run -d --rm -e POSTGRES_PASSWORD=test -p 55432:5432 pgvector/pgvector:pg17
DATABASE_URL=postgresql://postgres:test@localhost:55432/postgres pytest
```

## Build the Debian package

```sh
docker run --rm -v "$PWD:/app" -w /app python:3.11-bookworm packaging/build_and_check_deb.sh
```

## Release

1. Change the version in `src/cato_rag/__init__.py` and describe the changes in `CHANGELOG.md`.
2. Commit, then push a tag: `git tag v0.2.0 && git push origin main v0.2.0`

GitHub Actions tests the code, builds the packages and publishes the release only if everything works.
