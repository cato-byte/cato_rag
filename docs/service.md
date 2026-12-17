# Service guide

## Life of a document

1. An application sends a file: `PUT /api/collections/{collection}/documents/{name}`.
2. The service compares its fingerprint (SHA-256) with the last version. If nothing changed, it stops
   here.
3. Otherwise it stores the file as *waiting*, and answers immediately.
4. The worker reads the text, splits it into passages of 150 words that share 30 words, and turns each
   passage into a vector.
5. One transaction replaces the old passages with the new ones. Until then, searches find the old
   version.

A file that cannot be read becomes *failed*, with the reason. Send it again to retry.

The service reads TXT, MD, CSV, PDF and DOCX files, up to 20 MB. A scanned PDF needs text recognition
(OCR) first.

## Roles

| | Reader | Administrator |
|---|:-:|:-:|
| Search, ask, list documents and indexes | ✓ | ✓ |
| Add and delete documents | | ✓ |
| Build, compare, activate and delete indexes | | ✓ |

The service checks the role on every request. The interface only hides what you cannot do.

Callers send `Authorization: Bearer ...` with:

- **a key**, the simplest way for a program or on your own computer;
- **or a token** from an identity provider such as Entra ID, Cognito or Keycloak (OpenID Connect). The
  service checks its signature, issuer, audience and expiry, then reads the role from a claim.

A role applies to every collection. To separate two teams completely, start two services.

## Change the embedding model

Vectors from two models cannot be compared, so a new model needs new vectors for every passage.

1. **Models → Build an index.** The worker fills it in the background. New documents go to both indexes.
2. **Compare the models.** Write some real questions, each with the document that answers it.
   - *Found in the first 5* (recall): how often the right document appears.
   - *Mean reciprocal rank*: 1 if it always comes first, 0.5 if it usually comes second.
3. **Activate** the better one. The service refuses an incomplete index.
4. Keep the old index until you are sure: going back is immediate. Then delete it.

![Two models compared on four questions](images/service_models.png)

| Model | Languages | Reads up to |
|---|---|---|
| `multilingual-e5-small` (default) | About 100 | 512 tokens |
| `all-minilm-l6-v2` | English | 256 tokens |

To add one, describe it in `sentence_model.py` and add it to `MODELS` in `service/indexes.py`.

## Answers

Any server that follows the OpenAI format works: Ollama, Azure OpenAI, a company gateway... To run a
model on your own computer, uncomment `LLM_URL` and `LLM_MODEL` in `.env`, then:

```sh
docker compose --profile llm up -d
docker compose exec ollama ollama pull qwen2.5:3b
```

The service sends the question and the five closest passages to the model. It asks for an answer based
only on them, with the number of each passage used. The reply contains the cited passages, so a person
can check. Without any passage, the model is not called.

**With an online model, the passages leave your computer.** Do not use one for private documents
without permission.

### Traces

With `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_BASE_URL`,
[Langfuse](https://langfuse.com) records each call: duration, tokens, question, passages and answer.

## Configuration

`.env` covers the usual cases. To run the service without Compose, set these variables:

| Variable | Default | Role |
|---|---|---|
| `CATO_RAG_DATABASE_URL` | local PostgreSQL | Address of the database, without the password |
| `CATO_RAG_DATABASE_PASSWORD` | | Password |
| `CATO_RAG_DATABASE_IDENTITY` | | `azure`: use a managed identity instead of a password |
| `CATO_RAG_ADMINISTRATOR_KEY`, `CATO_RAG_READER_KEY` | | Keys for programs |
| `CATO_RAG_OIDC_ISSUER`, `CATO_RAG_OIDC_AUDIENCE` | | Identity provider, and the name it gives to this service |
| `CATO_RAG_OIDC_ROLES_CLAIM` | `roles` | Claim that contains `reader` or `administrator` |
| `CATO_RAG_LLM_URL`, `CATO_RAG_LLM_MODEL`, `CATO_RAG_LLM_KEY` | | Language model |
| `CATO_RAG_DEFAULT_MODEL` | `multilingual-e5-small` | Embedding model of a new database |
| `CATO_RAG_MAX_FILE_MEGABYTES` | `20` | Largest file accepted |
| `HOST`, `PORT` | `127.0.0.1`, `8080` | Where the service listens |

## Design decisions

**PostgreSQL for everything.** Documents, waiting work and vectors change together, in one transaction.
With a separate vector database and a queue, a failure between two of them would leave a document
without its vectors, or the reverse. The price: at tens of millions of passages, a dedicated database
would be faster.

**An API in front of the database.** Applications need neither the database password nor the embedding
model, and they cannot search with the wrong model by mistake. The roles are checked in one place.

**A worker inside the service.** One process is simpler to run. The work is in the database, so a
restart loses nothing.

**No saved models from users.** The desktop app can open a model file, which can run hidden code. The
service never does: it only uses the models listed in its code.

## Limits

- A small multilingual model prefers documents in the language of the question. A French question can
  place a French document above a better one in English. Read several passages, and measure with your own
  questions.
- The search always returns the closest passages, even if none answers the question.
- The instructions tell the language model to ignore orders hidden in documents, but no instruction is
  a guarantee. The service gives it no tools, so a bad document can spoil an answer, not change data.
- Do not expose the service directly to the internet: put it behind HTTPS and a sign-in.
