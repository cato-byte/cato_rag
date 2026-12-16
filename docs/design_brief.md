# Design brief: Cato RAG interface

Cato RAG is a desktop app (Python 3.11, PySide6 6.8) that turns a document into vectors. You design
how it looks. The logic is written separately and connects to your widgets by name.

## Write exactly these files

- `src/cato_rag/gui/layout.py`: class `Layout(QWidget)`, which builds and arranges the widgets.
- `src/cato_rag/gui/vector_strip.py`: class `VectorStrip(QWidget)`, described below.
- `src/cato_rag/gui/theme.qss`: all colours, borders, spacing and fonts.
- `src/cato_rag/gui/icon.svg`: the app icon, readable at 16 px. No text in it.

Do not change any other file, do not add dependencies, and do not commit.

## Look

Distinctive, calm and modern, for developers and data people. Avoid the generic dark dashboard with
a purple gradient. One strong accent colour, generous spacing, clear hierarchy, crisp typography
from fonts that Windows and Debian already have. Text must have good contrast, and keyboard focus
must be visible. It must look good at 1100 x 720 and still work at 900 x 600.

## Window

Left panel, the settings from top to bottom; right area, the results.

`Layout` must have these attributes. Use the exact names and types:

| Attribute | Type | Purpose |
|---|---|---|
| `file_button` | `QPushButton` | Large area: "Drop a file here or click to choose". Later shows the file name, which can be long. |
| `algorithm_buttons` | `dict[str, QPushButton]` | Keys in order: "BERT", "Word2Vec", "SVD", "PCA". Checkable and exclusive, BERT checked. Each with a short hint. |
| `dimensions` | `QSpinBox` | Vector length. 2 to 1000, starts at 100. |
| `size` | `QSpinBox` | Words per chunk. 10 to 2000, starts at 150. |
| `overlap` | `QSpinBox` | Words shared by two chunks. 0 to 1000, starts at 30. |
| `pretrained_button` | `QPushButton` | "Use pretrained vectors (optional)". Only shown for Word2Vec; hidden at start. |
| `embed_button` | `QPushButton` | Main action: "Create vectors". Disabled at start. |
| `progress` | `QProgressBar` | Indeterminate and thin. Hidden at start, without moving the rest when shown. |
| `status` | `QLabel` | One or two lines: hints and errors. An error sets the property `error` to true. |
| `results` | `QStackedWidget` | Page 0: friendly empty state. Page 1: the results. |
| `summary` | `QLabel` | For example "12 chunks · 384 dimensions · BERT". |
| `chunk_list` | `QListWidget` | One line per chunk, with the long text cut with an ellipsis. |
| `chunk_text` | `QPlainTextEdit` | Read-only: the text of the selected chunk. |
| `vector_strip` | `VectorStrip` | Draws the vector of the selected chunk. |
| `vector_text` | `QPlainTextEdit` | Read-only, monospace: the vector as text. |
| `copy_button` | `QPushButton` | "Copy vectors" |
| `model_button` | `QPushButton` | "Save model" |
| `sql_button` | `QPushButton` | "Download SQL", the main action of the results. |

`VectorStrip` has one public method, `set_vector(values)`, with a list of 1 to 1000 floats. It draws
them as a "fingerprint" of the vector: colour shows the sign and intensity shows the size. This is
the visual signature of the app, so make it beautiful. It must handle an empty list and all zeros.

## Code

The code must be simple and easy to read: short methods, clear names, a one-line docstring where it
helps, no clever tricks, no unused code, no logic beyond the layout. Lines of at most 100 characters.
`theme.qss` holds the styling; do not call `setStyleSheet` in Python.

## Check your work

Use `.venv/bin/python` with `QT_QPA_PLATFORM=offscreen`. Apply the theme with
`app.setStyleSheet(...)`, fill the widgets with realistic content, save screenshots of both pages at
both sizes to `/tmp`, look at them, and improve the design until it is polished.
Finish with `.venv/bin/ruff check src/cato_rag/gui`.
