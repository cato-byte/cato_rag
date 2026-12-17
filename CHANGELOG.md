# Changelog

## Not released yet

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
