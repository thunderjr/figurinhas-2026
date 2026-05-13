# Agent Instructions

- Never overwrite, delete, reset, seed, clear, or otherwise mutate the user's real collection database at `data/stickers.sqlite3` unless the user explicitly requests that exact operation.
- Tests must use a separate SQLite database file, never the real app database. Prefer pytest temp paths such as `tmp_path / "test-stickers.sqlite3"`.
- Browser-driven tests must also use a separate SQLite database file. Start the app for browser automation with `FIGURINHA_DB=/private/tmp/figurinha-eye-browser.sqlite3`.
- Do not use the normal dev server on port `9090` for browser tests unless you first confirm it is running with a non-real `FIGURINHA_DB`.
- Browser or manual smoke checks that need data must use disposable test data and clean it up without touching the user's real database unless explicitly authorized.
