"""Category CRUD + admin restriction tests."""


def test_create_and_get_category(client, admin_headers):
    created = client.post(
        "/api/categories",
        json={"name": "Fashion", "description": "Clothing"},
        headers=admin_headers,
    )
    assert created.status_code == 201
    category_id = created.json()["id"]

    fetched = client.get(f"/api/categories/{category_id}")  # public read
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Fashion"


def test_list_categories_is_public(client, category):
    response = client.get("/api/categories")
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_customer_cannot_create_category(client, customer_headers):
    response = client.post(
        "/api/categories",
        json={"name": "Fashion"},
        headers=customer_headers,
    )
    assert response.status_code == 403


def test_create_category_without_login_is_unauthorized(client):
    response = client.post("/api/categories", json={"name": "Fashion"})
    assert response.status_code == 401


def test_duplicate_category_name(client, admin_headers, category):
    response = client.post(
        "/api/categories",
        json={"name": "Electronics"},
        headers=admin_headers,
    )
    assert response.status_code == 409


def test_update_and_delete_category(client, admin_headers, category):
    category_id = category["id"]
    updated = client.put(
        f"/api/categories/{category_id}",
        json={"name": "Gadgets", "description": "Updated"},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Gadgets"

    deleted = client.delete(
        f"/api/categories/{category_id}", headers=admin_headers
    )
    assert deleted.status_code == 200
    assert client.get(f"/api/categories/{category_id}").status_code == 404


def test_get_missing_category_returns_404(client):
    response = client.get("/api/categories/9999")
    assert response.status_code == 404
    assert response.json() == {"success": False, "message": "Category not found."}
