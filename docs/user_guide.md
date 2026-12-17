# User guide

## Files

Cato RAG reads TXT, MD, CSV, PDF and DOCX files. A scanned PDF is only a picture of text: run text
recognition (OCR) on it first.

## Chunks

A search returns passages, not whole documents, so the text is split into chunks and each chunk gets
its own vector.

- **Words per chunk:** small chunks give precise results, large chunks keep more context. The default
  is 150. BERT reads only the first 256 tokens of a chunk, about 190 English words, and ignores the
  rest.
- **Overlap:** the words shared by two neighbouring chunks, so a sentence cut at the end of one chunk
  is still complete in the next.

## Vector length

More dimensions keep more detail and take more space. BERT always gives 384. SVD and PCA cannot give
more dimensions than there are chunks, so you may get fewer than you asked for. The results show the
real number.

## Send a folder to a database

In the **Batch** tab:

1. Choose a folder. Its subfolders are included; hidden files and other file types are ignored.
2. Choose the algorithm and its options. All the files are embedded together, so their vectors can be
   compared, whatever the algorithm.
3. Choose a database, and click **Configure** the first time. **Test connection** tells you if it works.
4. Check the collection name, then click **Export to database**.

A file that cannot be read is skipped, and listed at the end. If the collection already exists, Cato
RAG asks before replacing it. To add files, export the whole folder again.

With Word2Vec, SVD and PCA, click **Save model** too: without it, you cannot search with a question.

### Which database?

| Database | What you need |
|---|---|
| Chroma folder | Nothing. The data is stored in a folder of your computer. |
| Chroma server | Its host and port |
| Qdrant | Its address and port, and an API key if it has one |
| Postgres | Host, port, database, username and password. The pgvector extension must be installed. |

Cato RAG connects to a server, but does not start it. To start one with Docker:

```sh
docker run -d -p 127.0.0.1:6333:6333 -v qdrant:/qdrant/storage qdrant/qdrant
docker run -d -p 127.0.0.1:8000:8000 -v chroma:/data chromadb/chroma
docker run -d -p 127.0.0.1:5432:5432 -v postgres:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=secret pgvector/pgvector:pg17
```

The usual values in the **Configure** window match these commands; for Postgres, add the password.

### What is stored

| | Number | File | Text | Vector |
|---|---|---|---|---|
| Postgres | `id` | `source` | `content` | `embedding` |
| Qdrant | id | payload `source` | payload `content` | vector |
| Chroma | id | metadata `source` | document | embedding |

Qdrant and Chroma compare vectors by cosine distance. In Postgres, use the `<=>` operator.

When you replace a collection, Postgres does it in one step: if it fails, the old table stays. Qdrant
and Chroma delete the old collection first, so if it fails, export again.

### Passwords

Passwords and API keys are kept in the keyring of your system, never in a file. If your system has no
keyring, as in Linux on a Chromebook, Cato RAG keeps them until you close it and asks again next time.
The other settings are in `.cato-rag/settings.json`, in your home folder.

From a terminal, `cato-rag export` uses the databases that you configured in the app.

## Load an SQL file into PostgreSQL

You need PostgreSQL with the [pgvector](https://github.com/pgvector/pgvector) extension. To try it
quickly with Docker:

```sh
docker run -d --name vectors -e POSTGRES_PASSWORD=secret -p 5432:5432 pgvector/pgvector:pg17
psql postgresql://postgres:secret@localhost/postgres -f report_bert.sql
```

The file creates one table, named after the document and the algorithm:

| Column | Content |
|---|---|
| `id` | Number of the chunk, from 1 |
| `source` | Name of the document |
| `content` | Text of the chunk |
| `embedding` | Vector of the chunk |

If the table already exists, the file stops and changes nothing. To replace it, run
`DROP TABLE "report_bert";` first.

## Search with a question

A question must be turned into a vector by the **same model** as the document. Save it with
**Save model** (or `--model`), then:

```sh
cato-rag question "What were the sales in March?" --model report.model | psql mydatabase
```

For Qdrant or Chroma, add `--vector` to print the vector of the question, and search with it.

On Windows, questions are only available in the Python version (the wheel), because the `.exe` has no
terminal output.

> **Only open models that you saved yourself.** A model file can contain code that runs when it is
> opened.

## Privacy

Your documents and vectors stay on your computer, unless you export them to a database elsewhere. The only download is the BERT model, about 90 MB,
from [Hugging Face](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), the first time you
use it.

## Problems

| Message | Solution |
|---|---|
| No text found | The document is empty or scanned. Run OCR on it first. |
| PCA needs at least two chunks | Use fewer words per chunk, or a longer document. |
| The overlap must be smaller than the chunk size | Lower the overlap. |
| Cannot connect to… | Check that the database is running, then its address and port. |
| BERT cannot be downloaded | Check the internet connection. It is needed the first time only. |
