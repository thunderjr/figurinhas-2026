# Figurinha Eye

OpenCV/OCR prototype for reading FIFA World Cup sticker-back codes from a web page.

The detector normalizes phone EXIF orientation, runs OCR over the image, and extracts sticker codes like `CRO 9` and `CAN 13`. The browser UI supports a live webcam source and an image-file source; both send frames to the same `/api/detect` endpoint.

Detected stickers are written to a local SQLite collection store at `data/stickers.sqlite3`. The store is keyed by sticker code and keeps owned state plus repeat count. Live camera scans only count a sticker once while it remains visible; it must leave the stream before the same code can count again.

## Run

```bash
UV_CACHE_DIR=.uv-cache uv run python main.py
```

Open http://127.0.0.1:9090.

For browser automation or smoke tests, never use the real collection DB:

```bash
FIGURINHA_DB=/private/tmp/figurinha-eye-browser.sqlite3 UV_CACHE_DIR=.uv-cache uv run python main.py
```

## Test

```bash
UV_CACHE_DIR=.uv-cache uv run pytest -q
```

## Import From Figurinhas App

Use the `Import` button in the collection header and paste your current app exports into the `Missing` and `Repeated` fields.

The import treats every valid sticker as owned unless it appears in `Faltantes`. Items in `Repetidas` become repeat counts, so `CAN: 13(2x)` imports `CAN 13` as owned with `2` repeats.

Current fixture coverage:

- `example/IMG_1337.jpeg` -> `CRO 9`
- `example/IMG_1338.jpeg` -> `CAN 13`

## API

- `POST /api/detect` with multipart `file`: detects a sticker code and records the best match in history.
- `GET /api/history`: lists local sticker history.
- `GET /api/collection`: lists collection groups, owned stickers, and repeats.
- `DELETE /api/history`: clears local sticker history.

Known sticker prefixes are kept in `figurinha_eye/codes.py` and are used as an OCR whitelist before anything is stored.

Collection slots use 20 stickers per country prefix. `CC` has 14 stickers.
`FWC` has 20 slots too, but starts at `00` and then runs from `1` through `19`.
The reset action requires confirmation. Import text is saved in browser localStorage so you can reset and re-import without pasting again.
