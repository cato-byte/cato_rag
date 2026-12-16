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

## Load the vectors into PostgreSQL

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

On Windows, questions are only available in the Python version (the wheel), because the `.exe` has no
terminal output.

> **Only open models that you saved yourself.** A model file can contain code that runs when it is
> opened.

## Privacy

Your documents and vectors stay on your computer. The only download is the BERT model, about 90 MB,
from [Hugging Face](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), the first time you
use it.

## Problems

| Message | Solution |
|---|---|
| No text found | The document is empty or scanned. Run OCR on it first. |
| PCA needs at least two chunks | Use fewer words per chunk, or a longer document. |
| The overlap must be smaller than the chunk size | Lower the overlap. |
| BERT cannot be downloaded | Check the internet connection. It is needed the first time only. |
