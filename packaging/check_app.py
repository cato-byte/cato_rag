"""Check a built app: embed a file with every algorithm, then open the window.

Usage: python packaging/check_app.py PATH_TO_APP
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

app = sys.argv[1]
sample = Path(__file__).parent.parent / "tests" / "sample.txt"

with tempfile.TemporaryDirectory() as folder:
    for algorithm in ("BERT", "Word2Vec", "SVD", "PCA"):
        sql = Path(folder) / f"{algorithm}.sql"
        options = ["--algorithm", algorithm, "--size", "40", "--overlap", "10", "--sql", str(sql)]
        subprocess.run([app, "embed", str(sample), *options], check=True, timeout=300)
        assert "INSERT INTO" in sql.read_text(encoding="utf-8")
        print(f"{algorithm}: OK")

window = subprocess.Popen([app], env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
try:
    window.wait(timeout=30)
    sys.exit("The window closed by itself.")
except subprocess.TimeoutExpired:
    window.kill()
    print("Window: OK")
