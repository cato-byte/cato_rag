"""Start the app. Without a command, it opens the interface."""

import argparse
import os
import sys
from getpass import getpass
from pathlib import Path

from cato_rag import __version__, settings
from cato_rag.batch import export_folder
from cato_rag.document import embed_file, embed_question
from cato_rag.embedders import EMBEDDERS
from cato_rag.sql import format_vector, search_sql, table_name


def main():
    if sys.stderr is None:  # the Windows app has no console, and libraries write to it
        sys.stdout = sys.stderr = open(os.devnull, "w")

    arguments = read_arguments()
    commands = {"embed": embed, "export": export, "question": question, None: open_window}
    try:
        commands[arguments.command](arguments)
    except Exception as error:  # show a short message instead of Python's details
        sys.exit(f"Error: {error}")


def open_window(arguments):
    from cato_rag.gui import run

    run()


def embed(arguments):
    document = embed_file(arguments.file, arguments.algorithm, **read_options(arguments))
    if arguments.sql:
        Path(arguments.sql).write_text(document.to_sql(), encoding="utf-8")
    else:
        print(document.to_text())
    if arguments.model:
        document.save_model(arguments.model)


def export(arguments):
    fields = settings.load(arguments.database)
    if fields is None:
        raise ValueError(f"{arguments.database} is not configured. Configure it in the app first.")
    for name, value in fields.items():
        if value is None:
            fields[name] = getpass(f"{arguments.database} {name}: ")

    folder = Path(arguments.folder).resolve()
    name = arguments.name or table_name(folder.name, arguments.algorithm)
    batch = export_folder(
        folder,
        arguments.algorithm,
        arguments.database,
        fields,
        name,
        arguments.replace,
        **read_options(arguments),
    )
    if arguments.model:
        batch.save_model(arguments.model, name)
    for source, problem in batch.failures.items():
        print(f"Skipped {source}: {problem}")
    print(f"Saved {len(batch.chunks)} chunks in {name}.")


def question(arguments):
    table, vector = embed_question(arguments.model, arguments.text)
    print(format_vector(vector) if arguments.vector else search_sql(table, vector))


def read_options(arguments):
    options = {"size": arguments.size, "overlap": arguments.overlap}
    if arguments.dimensions:
        options["dimensions"] = arguments.dimensions
    return options


def read_arguments():
    parser = argparse.ArgumentParser(prog="cato-rag", description="Turn documents into vectors.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command")

    embed = commands.add_parser("embed", help="embed a file and print its vectors")
    embed.add_argument("file")
    embed.add_argument("--sql", metavar="FILE", help="write SQL here instead of printing vectors")
    add_options(embed)

    export = commands.add_parser("export", help="embed a folder and save it in a database")
    export.add_argument("folder")
    export.add_argument("--database", choices=settings.FIELDS, required=True)
    export.add_argument("--name", help="collection or table (default: from the folder's name)")
    export.add_argument("--replace", action="store_true", help="replace it if it exists")
    add_options(export)

    question = commands.add_parser("question", help="print SQL that searches for a question")
    question.add_argument("text")
    question.add_argument("--model", metavar="FILE", required=True, help="a saved model")
    question.add_argument("--vector", action="store_true", help="print the vector instead of SQL")
    return parser.parse_args()


def add_options(command):
    """Add the options that `embed` and `export` share."""
    command.add_argument("--algorithm", choices=EMBEDDERS, default="BERT")
    command.add_argument("--dimensions", type=int, help="vector length (BERT always gives 384)")
    command.add_argument("--size", type=int, default=150, help="words per chunk")
    command.add_argument("--overlap", type=int, default=30, help="words shared by two chunks")
    command.add_argument("--model", metavar="FILE", help="save the model, to embed questions later")


if __name__ == "__main__":
    main()
