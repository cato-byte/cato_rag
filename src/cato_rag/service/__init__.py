"""Search documents by meaning, from any application.

| Module | Role |
|---|---|
| `api` | The routes, and who may call them |
| `auth` | Who is calling |
| `library` | The documents |
| `indexes` | The vectors, one index per embedding model |
| `worker` | Converts the documents in the background |
| `search` | Finds passages |
| `evaluation` | Measures the search |
| `answers`, `llm` | Writes an answer from the passages |
| `database`, `config` | Connection and settings |
"""
