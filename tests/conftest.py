import os
from pathlib import Path


os.environ.setdefault(
    "FIGURINHA_DB",
    str(Path("/private/tmp/figurinha-eye-pytest-import.sqlite3")),
)
