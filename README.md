# Cato RAG

Turn documents into vectors with BERT, Word2Vec, SVD or PCA, and export them as SQL for
[pgvector](https://github.com/pgvector/pgvector).

![The main window](docs/images/results.png)

Open a document, choose an algorithm, and Cato RAG splits the text into chunks and gives you one
vector per chunk. You can read the vectors, copy them, or download an SQL file that loads them into
PostgreSQL. Everything runs on your computer: your documents are never uploaded.

## Install

Download the file for your system from the [latest release](../../releases/latest).

| System | File | How |
|---|---|---|
| Windows | `cato-rag-VERSION.exe` | Double-click it. The file is not signed, so Windows may ask you to confirm: *More info → Run anyway*. |
| Debian 12+, Ubuntu 24.04+ | `cato-rag_VERSION_amd64.deb`, or `arm64` | `sudo apt install ./cato-rag_VERSION_amd64.deb` |
| Any system with Python 3.11+ | `cato_rag-VERSION-py3-none-any.whl` | `pipx install ./cato_rag-VERSION-py3-none-any.whl`, then run `cato-rag` |

`dpkg --print-architecture` tells you whether you need `amd64` or `arm64`.

## Use

1. Choose a file: TXT, MD, CSV, PDF or DOCX.
2. Choose an algorithm. If you are not sure, keep BERT.
3. Click **Create vectors**.
4. Click **Download SQL**, then load the file: `psql mydatabase -f report_bert.sql`

It also works from a terminal:

```sh
cato-rag embed report.pdf --algorithm BERT --sql report.sql --model report.model
cato-rag question "What were the sales in March?" --model report.model
```

The second command prints the SQL that finds the chunks closest to the question.

## Which algorithm?

| Algorithm | Understands meaning | Vector length | Best for |
|---|---|---|---|
| BERT | Yes | 384 | Search in English documents |
| Word2Vec | A little; more with pretrained vectors | You choose | Learning, long documents |
| SVD | No, it compares words | Up to the number of chunks | Fast keyword-like search |
| PCA | No, it compares words | Up to the number of chunks − 1 | Comparing with SVD |

[The algorithm guide](docs/algorithms.md) explains how each one works, and its limits.

## Documentation

- [User guide](docs/user_guide.md)
- [Algorithm guide](docs/algorithms.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
