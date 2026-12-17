"""The routes of the service. /docs describes them, and lets you try them."""

from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from psycopg import Connection
from pydantic import BaseModel, Field

from cato_rag import __version__

from . import answers, evaluation, indexes, library
from .auth import Authenticator, Caller, InvalidCredentials, Role
from .database import open_pool
from .llm import LanguageModel, LanguageModelError
from .search import search
from .worker import Worker

MEGABYTE = 1024 * 1024

# ---------- What goes in and out ----------

Collection = Annotated[str, Path(pattern=r"^[a-z0-9][a-z0-9_-]{0,62}$")]
DocumentName = Annotated[str, Path(max_length=500, pattern=r"^[^\x00-\x1f]+$")]
Text = Annotated[str, Field(min_length=1, max_length=2000, pattern=r"^[^\x00]+$")]


class Question(BaseModel):
    question: Text
    limit: int = Field(default=5, ge=1, le=20)


class KnownAnswer(BaseModel):
    question: Text
    document: str = Field(description="Name of the document that answers the question")


class Evaluation(BaseModel):
    questions: list[KnownAnswer] = Field(min_length=1, max_length=200)


class Me(BaseModel):
    name: str
    role: Literal["reader", "administrator"]
    can_ask: bool = Field(description="Whether a language model is configured")


class CollectionSummary(BaseModel):
    name: str
    documents: int


class Document(BaseModel):
    name: str
    status: Literal["waiting", "ready", "failed"]
    error: str | None
    passages: int
    updated_at: datetime


class Received(BaseModel):
    status: Literal["waiting", "unchanged"]


class Passage(BaseModel):
    document: str
    number: int
    content: str
    score: float


class Source(Passage):
    citation: int


class Answer(BaseModel):
    answer: str | None
    sources: list[Source]


class Index(BaseModel):
    model: str
    active: bool
    passages: int
    missing: int


class Measure(BaseModel):
    model: str
    active: bool
    questions: int
    recall_at_5: float
    mean_reciprocal_rank: float


# ---------- What the routes need ----------


def connect(request: Request):
    """Lend a connection to a route. Its changes are saved if the route succeeds."""
    with request.app.state.pool.connection() as connection:
        yield connection


def identify(
    request: Request,
    header: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
):
    return request.app.state.authenticator.identify(header and header.credentials)


def require_administrator(caller: Annotated[Caller, Depends(identify)]):
    if caller.role < Role.ADMINISTRATOR:
        raise HTTPException(403, "Only an administrator can do this.")


async def receive_file(request: Request):
    """Read the body of the request, and stop as soon as it is too long."""
    limit = request.app.state.config.max_file_megabytes
    file = bytearray()
    async for part in request.stream():
        file += part
        if len(file) > limit * MEGABYTE:
            raise HTTPException(413, f"A document cannot exceed {limit} MB.")
    return bytes(file)


def get_language_model(request: Request):
    if request.app.state.language_model is None:
        raise HTTPException(501, "No language model is configured: this service only searches.")
    return request.app.state.language_model


# `scope="function"` saves the changes before the caller receives the reply.
Database = Annotated[Connection, Depends(connect, scope="function")]
reader_only = [Depends(identify)]
administrator_only = [Depends(require_administrator)]

# ---------- Application ----------


def create_app(config, language_model=None, work=True):
    """Build the application. Tests give their own language model, and work without a worker."""

    @asynccontextmanager
    async def run(app):
        app.state.pool = open_pool(config)
        worker = Worker(app.state.pool)
        if work:
            worker.start()
        yield
        if work:
            worker.stop()
        if app.state.language_model:
            app.state.language_model.close()
        app.state.pool.close()

    app = FastAPI(title="Cato RAG", version=__version__, lifespan=run)
    app.state.config = config
    app.state.authenticator = Authenticator(config)
    app.state.language_model = language_model or connect_language_model(config)
    add_error_handlers(app)
    add_routes(app)
    if config.web_folder:
        app.mount("/", StaticFiles(directory=config.web_folder, html=True))
    return app


def connect_language_model(config):
    if not config.llm_url:
        return None
    key = config.llm_key and config.llm_key.get_secret_value()
    return LanguageModel(config.llm_url, config.llm_model, key)


def add_error_handlers(app):
    """Translate the errors of the other modules into HTTP statuses."""
    statuses = {
        InvalidCredentials: 401,
        indexes.UnknownIndex: 404,
        indexes.IndexNotAllowed: 409,
        library.UnsupportedFile: 415,
        LanguageModelError: 502,
    }
    for error, status in statuses.items():
        app.add_exception_handler(error, make_handler(status))


def make_handler(status):
    def handle(request, error):
        headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
        return JSONResponse({"detail": str(error)}, status, headers)

    return handle


def add_routes(app):
    @app.get("/api/health", tags=["Service"])
    def health(database: Database) -> dict[str, str]:
        """Say if the service works. The only route without sign-in."""
        return {"status": "ok", "model": indexes.active_model(database)}

    @app.get("/api/me", tags=["Service"])
    def me(caller: Annotated[Caller, Depends(identify)]) -> Me:
        """Say who you are for the service, and what you can do."""
        can_ask = app.state.language_model is not None
        return Me(name=caller.name, role=caller.role.name.lower(), can_ask=can_ask)

    @app.get("/api/collections", tags=["Documents"], dependencies=reader_only)
    def list_collections(database: Database) -> list[CollectionSummary]:
        return library.list_collections(database)

    @app.get(
        "/api/collections/{collection}/documents", tags=["Documents"], dependencies=reader_only
    )
    def list_documents(collection: Collection, database: Database) -> list[Document]:
        return library.list_documents(database, collection)

    @app.put(
        "/api/collections/{collection}/documents/{name:path}",
        tags=["Documents"],
        status_code=202,
        dependencies=administrator_only,
        openapi_extra={"requestBody": {"content": {"application/octet-stream": {}}}},
    )
    def add_document(
        collection: Collection,
        name: DocumentName,
        file: Annotated[bytes, Depends(receive_file)],
        database: Database,
    ) -> Received:
        """Add or update a document. It is converted in the background, unless it did not change."""
        added = library.add(database, collection, name, file)
        return Received(status="waiting" if added else "unchanged")

    @app.delete(
        "/api/collections/{collection}/documents/{name:path}",
        tags=["Documents"],
        status_code=204,
        dependencies=administrator_only,
    )
    def delete_document(collection: Collection, name: DocumentName, database: Database) -> None:
        if not library.delete(database, collection, name):
            raise HTTPException(404, "This document does not exist.")

    @app.post("/api/collections/{collection}/search", tags=["Search"], dependencies=reader_only)
    def search_passages(
        collection: Collection, body: Question, database: Database
    ) -> list[Passage]:
        """Find the passages closest to a question, in meaning."""
        return search(database, collection, body.question, body.limit)

    @app.post("/api/collections/{collection}/ask", tags=["Search"], dependencies=reader_only)
    def ask(
        request: Request,
        collection: Collection,
        body: Question,
        language_model: Annotated[LanguageModel, Depends(get_language_model)],
    ) -> Answer:
        """Answer a question from the documents, with its sources."""
        with request.app.state.pool.connection() as database:  # not kept during the slow call
            passages = search(database, collection, body.question, body.limit)
        return answers.answer(language_model, body.question, passages)

    @app.post(
        "/api/collections/{collection}/evaluation", tags=["Models"], dependencies=administrator_only
    )
    def evaluate(collection: Collection, body: Evaluation, database: Database) -> list[Measure]:
        """Measure each complete index on questions whose answer is known."""
        questions = [(item.question, item.document) for item in body.questions]
        return evaluation.evaluate(database, collection, questions)

    @app.get("/api/models", tags=["Models"], dependencies=reader_only)
    def list_models() -> list[str]:
        """List the embedding models that you can use."""
        return list(indexes.MODELS)

    @app.get("/api/indexes", tags=["Models"], dependencies=reader_only)
    def list_indexes(database: Database) -> list[Index]:
        return indexes.list_all(database)

    @app.put(
        "/api/indexes/{model}", tags=["Models"], status_code=202, dependencies=administrator_only
    )
    def create_index(model: str, database: Database) -> Index:
        """Start an index for another model. It is filled in the background."""
        indexes.create(database, model)
        return indexes.find(database, model)

    @app.post("/api/indexes/{model}/activate", tags=["Models"], dependencies=administrator_only)
    def activate_index(model: str, database: Database) -> Index:
        """Search with this index from now on. It must be complete."""
        indexes.activate(database, model)
        return indexes.find(database, model)

    @app.delete(
        "/api/indexes/{model}", tags=["Models"], status_code=204, dependencies=administrator_only
    )
    def delete_index(model: str, database: Database) -> None:
        indexes.delete(database, model)
