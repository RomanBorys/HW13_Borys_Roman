def test_unauthorized_access(test_client):
    response = test_client.get("/contacts")

    assert response.status_code in [401, 403]