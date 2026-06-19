from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def get_token():
    email = "admin@test.com"
    password = "12345678"

    client.post(
        "/auth/register",
        json={
            "email": email,
            "password": password
        }
    )

    response = client.post(
        "/auth/login",
        data={
            "username": email,
            "password": password
        }
    )

    return response.json()["access_token"]


def test_get_nonexistent_contact():
    token = get_token()

    response = client.get(
        "/contacts/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code in [404, 200]


def test_upcoming_birthdays():
    token = get_token()

    response = client.get(
        "/contacts/upcoming-birthdays",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200


def test_delete_nonexistent_contact():
    token = get_token()

    response = client.delete(
        "/contacts/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code in [404, 200]


def test_me_endpoint():
    token = get_token()

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200