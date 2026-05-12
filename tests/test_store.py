from figurinha_eye.store import StickerHistoryStore


def test_history_upserts_detection_counts(tmp_path):
    store = StickerHistoryStore(tmp_path / "history.sqlite3")
    detection = {
        "code": "CRO 9",
        "country": "CRO",
        "number": 9,
        "confidence": 0.8,
        "text": "CRO9",
    }

    first = store.record_detection(detection)
    second = store.record_detection({**detection, "confidence": 0.9})

    assert first["seenCount"] == 1
    assert second["seenCount"] == 2
    assert second["bestConfidence"] == 0.9
    assert store.list_history()[0]["code"] == "CRO 9"
