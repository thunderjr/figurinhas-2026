from __future__ import annotations

import re

StickerMap = dict[str, dict[str, int]]

HEAD_RE = re.compile(r"^([A-Z]{2,4})\b")
NUMBER_TOKEN_RE = re.compile(r"\b(\d{1,2}|00)\s*(?:\((\d+)x\))?")
STRICT_TOKEN_RE = re.compile(r"^(\d{1,2}|00)(?:\((\d+)x\))?$", re.IGNORECASE)
URL_OR_NOISE_RE = re.compile(r"\s*(Baixe|Download|https?://|www\.).*$", re.IGNORECASE)
LEADING_NOISE_RE = re.compile(r"^[^A-Za-z0-9]+")
PRE_SPLIT_RE = re.compile(r"([\d\)])([A-Z]{2,4}\b)")


def parse_sticker_list(text: str) -> StickerMap:
    if not text:
        return {}

    normalized = PRE_SPLIT_RE.sub(r"\1\n\2", text)
    result: StickerMap = {}

    for raw_line in normalized.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        parsed = _parse_sticker_line(line)
        if not parsed:
            continue

        code, items = parsed
        for num, qty in items:
            result.setdefault(code, {})
            result[code][num] = result[code].get(num, 0) + qty

    return result


def _parse_sticker_line(line: str) -> tuple[str, list[tuple[str, int]]] | None:
    stripped = LEADING_NOISE_RE.sub("", line)
    head = HEAD_RE.match(stripped)
    if not head:
        return None

    code = head.group(1)
    colon_idx = stripped.find(":")
    rest = stripped[colon_idx + 1 :] if colon_idx >= 0 else stripped[len(code) :]
    rest = URL_OR_NOISE_RE.sub("", rest)

    items: list[tuple[str, int]] = []
    if colon_idx >= 0:
        for match in NUMBER_TOKEN_RE.finditer(rest):
            items.append((_normalize_num(match.group(1)), int(match.group(2) or "1")))
    else:
        tokens = [token.strip() for token in re.split(r"[,\s]+", rest) if token.strip()]
        for token in tokens:
            match = STRICT_TOKEN_RE.match(token)
            if not match:
                return None
            items.append((_normalize_num(match.group(1)), int(match.group(2) or "1")))

    if not items:
        return None
    return code, items


def _normalize_num(raw: str) -> str:
    return "00" if raw == "00" else str(int(raw))
