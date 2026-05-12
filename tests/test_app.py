from fastapi.testclient import TestClient

from figurinha_eye.app import app
from figurinha_eye.store import StickerHistoryStore


client = TestClient(app)


def test_detect_endpoint_with_portrait_fixture():
    app.state.history_store = StickerHistoryStore(":memory:")

    with open("example/IMG_1337.jpeg", "rb") as image:
        response = client.post(
            "/api/detect",
            files={"file": ("IMG_1337.jpeg", image, "image/jpeg")},
        )

    assert response.status_code == 200
    assert response.json()["best"]["code"] == "CRO 9"
    assert response.json()["historyItem"]["seenCount"] == 1


def test_history_endpoint_lists_recorded_stickers():
    app.state.history_store = StickerHistoryStore(":memory:")
    app.state.history_store.record_detection(
        {
            "code": "CAN 13",
            "country": "CAN",
            "number": 13,
            "confidence": 0.9,
            "text": "CAN 13",
        }
    )

    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json()["items"][0]["code"] == "CAN 13"


def test_index_serves_webcam_ui():
    response = client.get("/")

    assert response.status_code == 200
    assert "Source" in response.text
    assert "Camera" in response.text
