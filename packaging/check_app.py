"""Check a built app: try every algorithm and every database library, then open the window.

Usage: python packaging/check_app.py PATH_TO_APP
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

app = sys.argv[1]
tests = Path(__file__).parent.parent / "tests"

with tempfile.TemporaryDirectory() as folder:
    for algorithm in ("BERT", "Word2Vec", "SVD", "PCA"):
        sql = Path(folder) / f"{algorithm}.sql"
        options = ["--algorithm", algorithm, "--size", "40", "--overlap", "10", "--sql", str(sql)]
        subprocess.run([app, "embed", str(tests / "sample.txt"), *options], check=True, timeout=300)
        assert "INSERT INTO" in sql.read_text(encoding="utf-8")
        print(f"{algorithm}: OK")

    # A private home folder, with a Chroma folder that works and two servers that do not exist.
    home = Path(folder) / "home"
    (home / ".cato-rag").mkdir(parents=True)
    connections = {
        "Chroma folder": {"folder": str(home / "chroma")},
        "Qdrant": {"address": "http://localhost", "port": "1", "api_key": ""},
        "Postgres": {
            "host": "localhost",
            "port": "1",
            "database": "postgres",
            "username": "postgres",
            "password": "",
        },
    }
    (home / ".cato-rag" / "settings.json").write_text(json.dumps(connections))
    environment = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
    for database in connections:
        export = [app, "export", str(tests / "documents"), "--algorithm", "SVD"]
        result = subprocess.run(
            [*export, "--database", database],
            env=environment, timeout=300, capture_output=True, text=True,
        )  # fmt: skip
        if database == "Chroma folder":
            assert result.returncode == 0, result.stderr
            assert (home / "chroma" / "chroma.sqlite3").exists()
        elif result.stderr:  # the Windows app has no console, so it prints nothing
            assert f"Cannot connect to {database}" in result.stderr, result.stderr
            assert "No module" not in result.stderr, result.stderr
        print(f"{database}: OK")

window = subprocess.Popen([app], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
try:
    window.wait(timeout=30)
    sys.exit("The window closed by itself.")
except subprocess.TimeoutExpired:
    window.kill()
    print("Window: OK")
