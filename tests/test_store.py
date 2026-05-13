from figurinha_eye.codes import sticker_count_for_prefix, sticker_numbers_for_prefix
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


def test_collection_marks_owned_and_repeats(tmp_path):
    store = StickerHistoryStore(tmp_path / "history.sqlite3")
    detection = {
        "code": "CAN 13",
        "country": "CAN",
        "number": 13,
        "confidence": 0.9,
        "text": "CAN 13",
    }
    store.record_detection(detection)
    store.record_detection(detection)

    collection = store.list_collection()
    can = next(group for group in collection["groups"] if group["country"] == "CAN")
    sticker = next(sticker for sticker in can["stickers"] if sticker["code"] == "CAN 13")

    assert sticker["owned"] is True
    assert sticker["repeatCount"] == 1
    assert can["ownedCount"] == 1
    assert can["totalCount"] == 20


def test_collection_uses_cc_special_count(tmp_path):
    store = StickerHistoryStore(tmp_path / "history.sqlite3")

    collection = store.list_collection()
    cc = next(group for group in collection["groups"] if group["country"] == "CC")

    assert sticker_count_for_prefix("CAN") == 20
    assert sticker_count_for_prefix("CC") == 14
    assert cc["totalCount"] == 14
    assert len(cc["stickers"]) == 14
    assert collection["totalCount"] == 994


def test_collection_uses_fwc_zero_to_nineteen(tmp_path):
    store = StickerHistoryStore(tmp_path / "history.sqlite3")

    collection = store.list_collection()
    fwc = next(group for group in collection["groups"] if group["country"] == "FWC")

    assert sticker_numbers_for_prefix("FWC") == ["00", *[str(number) for number in range(1, 20)]]
    assert fwc["totalCount"] == 20
    assert fwc["stickers"][0]["code"] == "FWC 00"
    assert fwc["stickers"][-1]["code"] == "FWC 19"


def test_seed_from_tracking_app_prefills_owned_and_repeated(tmp_path):
    store = StickerHistoryStore(tmp_path / "history.sqlite3")

    summary = store.seed_from_tracking_app(
        missing={"CAN": {"12": 1}, "FWC": {"00": 1}},
        repeated={"CAN": {"13": 2}, "CC": {"14": 1}},
    )
    history = {item["code"]: item for item in store.list_history()}
    collection = store.list_collection()
    can = next(group for group in collection["groups"] if group["country"] == "CAN")
    can_12 = next(sticker for sticker in can["stickers"] if sticker["code"] == "CAN 12")
    can_13 = next(sticker for sticker in can["stickers"] if sticker["code"] == "CAN 13")

    assert summary["ownedCount"] == 992
    assert summary["repeatCount"] == 3
    assert "FWC 00" not in history
    assert history["CAN 13"]["seenCount"] == 3
    assert can_12["owned"] is False
    assert can_13["owned"] is True
    assert can_13["repeatCount"] == 2


def test_adjust_repeats_never_drops_below_owned_copy(tmp_path):
    store = StickerHistoryStore(tmp_path / "history.sqlite3")
    store.record_detection(
        {
            "code": "CAN 13",
            "country": "CAN",
            "number": 13,
            "confidence": 0.9,
            "text": "CAN 13",
        }
    )

    added = store.adjust_repeats("CAN 13", 2)
    removed = store.adjust_repeats("CAN 13", -5)

    assert added["seenCount"] == 3
    assert removed["seenCount"] == 1
    assert store.adjust_repeats("CAN 99", 1) is None
