from uuid import uuid4
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def register_and_login():
    data = {
        "username": f"test_{uuid4().hex}",
        "password": "Test123456"
    }

    response = client.post("/api/register", json=data)
    assert response.status_code == 201

    response = client.post("/api/login", json=data)
    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def create_link(headers):
    response = client.post(
        "/api/shorten",
        json={"url": "https://example.com"},
        headers=headers
    )

    assert response.status_code == 201

    return response.json()["code"]


def test_registration_and_login():
    headers = register_and_login()
    assert headers["Authorization"].startswith("Bearer ")


def test_create_link_and_redirect():
    headers = register_and_login()
    code = create_link(headers)

    response = client.get(
        f"/{code}",
        follow_redirects=False
    )

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/"


def test_click_statistics():
    headers = register_and_login()
    code = create_link(headers)

    for _ in range(3):
        response = client.get(
            f"/{code}",
            follow_redirects=False
        )
        assert response.status_code == 302

    response = client.get(
        f"/api/links/{code}/stats",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["total_clicks"] == 3
    assert len(response.json()["recent_clicks"]) == 3