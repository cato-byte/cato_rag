"""Start the app. Without a command, it opens the interface."""

import argparse
import os
import sys
from pathlib import Path

from cato_rag import __version__
from cato_rag.document import embed_file, question_sql
from cato_rag.embedders import EMBEDDERS


def main():
    if sys.stderr is None:  # the Windows app has no console, and libraries write to it
        sys.stdout = sys.stderr = open(os.devnull, "w")

    arguments = read_arguments()
    try:
        if arguments.command == "embed":
            embed(arguments)
        elif arguments.command == "question":
            print(question_sql(arguments.model, arguments.text))
        else:
            from cato_rag.gui import run

            run()
    except (OSError, ValueError) as error:
        sys.exit(f"Error: {error}")


def embed(arguments):
    options = {"dimensions": arguments.dimensions} if arguments.dimensions else {}
    document = embed_file(
        arguments.file, arguments.algorithm, arguments.size, arguments.overlap, **options
    )
    if arguments.sql:
        Path(arguments.sql).write_text(document.to_sql(), encoding="utf-8")
    else:
        print(document.to_text())
    if arguments.model:
        document.save_model(arguments.model)


def read_arguments():
    parser = argparse.ArgumentParser(prog="cato-rag", description="Turn documents into vectors.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command")

    embed = commands.add_parser("embed", help="embed a file and print its vectors")
    embed.add_argument("file")
    embed.add_argument("--algorithm", choices=EMBEDDERS, default="BERT")
    embed.add_argument("--dimensions", type=int, help="vector length (BERT always gives 384)")
    embed.add_argument("--size", type=int, default=150, help="words per chunk")
    embed.add_argument("--overlap", type=int, default=30, help="words shared by two chunks")
    embed.add_argument("--sql", metavar="FILE", help="write SQL here instead of printing vectors")
    embed.add_argument("--model", metavar="FILE", help="save the model, to embed questions later")

    question = commands.add_parser("question", help="print SQL that searches for a question")
    question.add_argument("text")
    question.add_argument("--model", metavar="FILE", required=True, help="a model saved by embed")
    return parser.parse_args()


if __name__ == "__main__":
    main()
