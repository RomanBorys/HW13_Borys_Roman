from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def get_token():
    email = "user@test.com"
    password = "123456"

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


def test_upload_avatar_forbidden():
    token = get_token()

    response = client.post(
        "/upload-avatar",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403
    
from app.models import User
from app.auth import get_password_hash

def test_admin_login():
    email = "admin_test_unique_123@test.com"

    r = client.post("/auth/register", json={
        "email": email,
        "password": "123456"
    })

    print("REGISTER:", r.status_code, r.text)

    response = client.post(
        "/auth/login",
        data={
            "username": email,
            "password": "123456"
        }
    )

    print("LOGIN:", response.status_code, response.text)

    assert response.status_code == 200