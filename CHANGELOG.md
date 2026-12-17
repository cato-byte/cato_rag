# Changelog

## 0.2.0

**New: a search service**, with an API and a web interface.

- Add, update, delete and search documents from any application. Only changed documents are converted.
- Answers from a language model, with their sources, and optional traces in Langfuse.
- Multilingual embedding model.
- Build, compare and activate embedding models without stopping the search.
- Reader and administrator roles, with keys or an identity provider.
- Docker image and Compose file.

**Desktop app**

- With Python, install `cato-rag[desktop]`: the interface is now optional.
- New **Batch** tab and `export` command: embed a whole folder and save it in a database.
- Connects to PostgreSQL with pgvector, Qdrant and Chroma.
- `question --vector` prints the vector of a question, for any database.
- Search results in SQL also give the source file.
- Models saved with 0.1.0 cannot be opened: save them again.

## 0.1.0

First version.

- Reads TXT, MD, CSV, PDF and DOCX files.
- Embeds with BERT, Word2Vec, SVD and PCA.
- Shows the vectors, and exports them as SQL for pgvector.
- Saves the model, to search with questions from the command line.
- Packages for Windows, Debian (amd64 and arm64) and Python.
