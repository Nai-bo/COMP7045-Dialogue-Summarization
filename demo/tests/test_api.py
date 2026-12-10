from fastapi.testclient import TestClient

from app import app


client = TestClient(app)


def test_home_page_is_served():
    response = client.get("/")

    assert response.status_code == 200
    assert "Dialogue Brief" in response.text


def test_health_reports_textrank_ready():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["textrank_ready"] is True


def test_textrank_summary_endpoint():
    response = client.post(
        "/api/summarize",
        json={
            "text": "Amanda: I baked cookies.\nJerry: Great!\nAmanda: I will bring them tomorrow.",
            "mode": "textrank",
            "num_sentences": 2,
            "reference": "Amanda baked cookies and will bring them tomorrow.",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["effective_mode"] == "textrank"
    assert body["summary"]
    assert body["rouge"]["rouge1"] >= 0


def test_bart_without_configuration_falls_back():
    response = client.post(
        "/api/summarize",
        json={
            "text": "Amanda: I baked cookies.\nJerry: Great!",
            "mode": "bart",
            "num_sentences": 1,
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["effective_mode"] == "textrank"
    assert body["fallback_used"] is True
