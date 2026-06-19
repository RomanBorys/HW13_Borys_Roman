import uuid

def test_register(test_client):
    email = f"test_{uuid.uuid4()}@example.com"

    response = test_client.post("/auth/register", json={
        "email": email,
        "password": "123456"
    })

    assert response.status_code in [200, 201]


def test_login(test_client):
    email = f"login_{uuid.uuid4()}@example.com"

    test_client.post("/auth/register", json={
        "email": email,
        "password": "123456"
    })

    response = test_client.post("/auth/login", data={
        "username": email,
        "password": "123456"
    })

    assert response.status_code == 200
    assert "access_token" in response.json()