# Figurinha Eye

OpenCV/OCR prototype for reading FIFA World Cup sticker-back codes from a web page.

The detector normalizes phone EXIF orientation, runs OCR over the image, and extracts sticker codes like `CRO 9` and `CAN 13`. The browser UI supports a live webcam source and an image-file source; both send frames to the same `/api/detect` endpoint.

Detected stickers are written to a local SQLite history store at `data/stickers.sqlite3`. The history is keyed by sticker code and keeps first seen time, last seen time, seen count, best confidence, and OCR source text.

## Run

```bash
UV_CACHE_DIR=.uv-cache uv run python main.py
```

Open http://127.0.0.1:9090.

## Test

```bash
UV_CACHE_DIR=.uv-cache uv run pytest -q
```

Current fixture coverage:

- `example/IMG_1337.jpeg` -> `CRO 9`
- `example/IMG_1338.jpeg` -> `CAN 13`

## API

- `POST /api/detect` with multipart `file`: detects a sticker code and records the best match in history.
- `GET /api/history`: lists local sticker history.
- `DELETE /api/history`: clears local sticker history.

Known sticker prefixes are kept in `figurinha_eye/codes.py` and are used as an OCR whitelist before anything is stored.
