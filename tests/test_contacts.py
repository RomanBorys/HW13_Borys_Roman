import uuid
def get_token(test_client):
    email = f"contact_{uuid.uuid4()}@example.com"

    test_client.post("/auth/register", json={
        "email": email,
        "password": "123456"
    })

    from app.database import SessionLocal
    from app import models

    db = SessionLocal()
    user = db.query(models.User).filter(models.User.email == email).first()

    test_client.get(f"/auth/verify/{user.verification_token}")

    login = test_client.post("/auth/login", data={
        "username": email,
        "password": "123456"
    })

    return login.json()["access_token"]

def test_create_contact(test_client):
    token = get_token(test_client)

    response = test_client.post(
        "/contacts",
        json={
            "first_name": "Roman",
            "last_name": "Test",
            "email": "roman@test.com",
            "phone": "123456",
            "birthday": "2000-01-01"
        },
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code in [200, 201]


def test_get_contacts(test_client):
    token = get_token(test_client)

    response = test_client.get(
        "/contacts",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200