"""Turn all the files of a folder into vectors, and save them in a database."""

import re
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .chunks import split_into_chunks
from .databases import connect
from .document import save_model
from .embedders import EMBEDDERS
from .files import READERS, read_text


@dataclass
class Batch:
    """The chunks of many files. `sources` gives the file of each chunk."""

    embedder: object
    sources: list[str]
    chunks: list[str]
    vectors: np.ndarray
    failures: dict[str, str]  # file: what went wrong

    def save_model(self, path, name):
        save_model(path, name, self.embedder)


class CollectionExists(ValueError):
    """The collection is already in the database."""


def export_folder(
    folder, algorithm, database, fields, name, replace=False, report=print, **options
):
    """Embed a folder and save it in a database. `report` receives the progress, as text."""
    check_name(name)
    with closing(connect(database, **fields)) as connection:
        exists = connection.exists(name)
        if exists and not replace:
            raise CollectionExists(f"{name} already exists in {database}.")

        batch = embed_folder(folder, algorithm, report=report, **options)
        report(f"Saving to {database}…")
        connection.save(name, batch, replace=exists)
    return batch


def embed_folder(folder, algorithm, size=150, overlap=30, report=print, **options):
    """Embed all the files together, so that their vectors can be compared."""
    sources, chunks, failures = [], [], {}
    for path in find_files(folder):
        source = path.relative_to(folder).as_posix()
        report(source)
        try:
            new_chunks = split_into_chunks(read_text(path), size, overlap)
        except Exception as error:  # one bad file must not stop the others
            failures[source] = str(error)
            continue
        chunks += new_chunks
        sources += [source] * len(new_chunks)

    if not chunks:
        raise ValueError("This folder has no file that can be read.")

    report(f"Creating {len(chunks)} vectors…")
    embedder = EMBEDDERS[algorithm](**options)
    embedder.fit(chunks)
    return Batch(embedder, sources, chunks, embedder.embed(chunks), failures)


def find_files(folder):
    """List the supported files of a folder and its subfolders, except the hidden ones."""
    return [
        path
        for path in sorted(Path(folder).rglob("*"))
        if path.suffix.lower() in READERS
        and path.is_file()
        and not any(part.startswith(".") for part in path.relative_to(folder).parts)
    ]


def check_name(name):
    """Accept only names that work in every database."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,61}[a-z0-9]", name):
        raise ValueError("The name needs 3 to 63 characters: a-z, 0-9, _ or - inside.")
