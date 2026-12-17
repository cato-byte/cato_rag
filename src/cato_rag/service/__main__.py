"""Start the service: `cato-rag-service`, or `python -m cato_rag.service`."""

import logging
import os
import sys

import uvicorn
from pydantic import ValidationError

from .api import create_app
from .config import Config


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        config = Config()
    except ValidationError as error:
        sys.exit("\n".join(problem["msg"] for problem in error.errors()))

    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8080"))
    uvicorn.run(create_app(config), host=host, port=port)


if __name__ == "__main__":
    main()
