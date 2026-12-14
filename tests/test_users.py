"""Auth + user tests: register, login, profile, unauthorized access."""


def test_register_success(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Jatin", "email": "jatin@test.com", "password": "secret123"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "jatin@test.com"
    assert data["role"] == "customer"  # always customer, never self-made admin
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_duplicate_email(client):
    payload = {"name": "Jatin", "email": "jatin@test.com", "password": "secret123"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 409


def test_register_invalid_email_and_short_password(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Jatin", "email": "not-an-email", "password": "123"},
    )
    assert response.status_code == 422
    assert response.json()["success"] is False


def test_login_success_and_profile(client):
    client.post(
        "/api/auth/register",
        json={"name": "Jatin", "email": "jatin@test.com", "password": "secret123"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "jatin@test.com", "password": "secret123"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    assert token

    profile = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert profile.status_code == 200
    assert profile.json()["email"] == "jatin@test.com"


def test_login_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={"name": "Jatin", "email": "jatin@test.com", "password": "secret123"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "jatin@test.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_profile_without_token_is_unauthorized(client):
    assert client.get("/api/auth/me").status_code == 401


def test_profile_with_garbage_token_is_unauthorized(client):
    response = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer garbage.token.here"}
    )
    assert response.status_code == 401


def test_customer_cannot_access_admin_users(client, customer_headers):
    assert client.get("/api/users", headers=customer_headers).status_code == 403


def test_admin_can_list_users(client, admin_headers, customer_headers):
    response = client.get("/api/users", headers=admin_headers)
    assert response.status_code == 200
    emails = [user["email"] for user in response.json()]
    assert "admin@test.com" in emails
    assert "customer@test.com" in emails


def test_update_my_profile(client, customer_headers):
    response = client.put(
        "/api/auth/me",
        json={"name": "New Name", "email": "new@test.com"},
        headers=customer_headers,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "New Name"
    assert response.json()["email"] == "new@test.com"
