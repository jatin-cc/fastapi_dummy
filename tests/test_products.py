"""Product CRUD, search/filter/sort/pagination, image upload tests."""

import io


def _create(client, admin_headers, category_id, name, price, stock=10):
    response = client.post(
        "/api/products",
        json={
            "name": name,
            "description": f"Description of {name}",
            "price": price,
            "stock": stock,
            "category_id": category_id,
        },
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_get_product(client, product):
    fetched = client.get(f"/api/products/{product['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Wireless Headphones"
    assert fetched.json()["price"] == 1999.0


def test_customer_cannot_create_product(client, customer_headers, category):
    response = client.post(
        "/api/products",
        json={
            "name": "Hack Product",
            "price": 1.0,
            "stock": 1,
            "category_id": category["id"],
        },
        headers=customer_headers,
    )
    assert response.status_code == 403


def test_create_product_with_missing_category(client, admin_headers):
    response = client.post(
        "/api/products",
        json={"name": "Orphan", "price": 100.0, "stock": 1, "category_id": 9999},
        headers=admin_headers,
    )
    assert response.status_code == 400


def test_create_product_negative_price_is_422(client, admin_headers, category):
    response = client.post(
        "/api/products",
        json={
            "name": "Bad Price",
            "price": -50.0,
            "stock": 1,
            "category_id": category["id"],
        },
        headers=admin_headers,
    )
    assert response.status_code == 422


def test_put_full_update_and_patch_partial_update(client, admin_headers, product):
    product_id = product["id"]

    replaced = client.put(
        f"/api/products/{product_id}",
        json={
            "name": "Wired Headphones",
            "description": "Updated fully",
            "price": 999.0,
            "stock": 5,
            "category_id": product["category_id"],
        },
        headers=admin_headers,
    )
    assert replaced.status_code == 200
    assert replaced.json()["name"] == "Wired Headphones"
    assert replaced.json()["price"] == 999.0

    # PATCH: only price changes, name must stay as-is.
    patched = client.patch(
        f"/api/products/{product_id}",
        json={"price": 799.0},
        headers=admin_headers,
    )
    assert patched.status_code == 200
    assert patched.json()["price"] == 799.0
    assert patched.json()["name"] == "Wired Headphones"


def test_delete_product(client, admin_headers, product):
    deleted = client.delete(
        f"/api/products/{product['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200
    assert client.get(f"/api/products/{product['id']}").status_code == 404


def test_search_filter_sort_pagination(client, admin_headers, category):
    _create(client, admin_headers, category["id"], "Cotton Shirt", 599.0)
    _create(client, admin_headers, category["id"], "Silk Shirt", 1499.0)
    _create(client, admin_headers, category["id"], "Running Shoes", 2499.0)

    # Search
    found = client.get("/api/products", params={"search": "shirt"}).json()
    assert found["total"] == 2

    # Price filter
    cheap = client.get(
        "/api/products", params={"min_price": 100, "max_price": 1000}
    ).json()
    assert cheap["total"] == 1
    assert cheap["items"][0]["name"] == "Cotton Shirt"

    # Category filter + sort by price ascending
    sorted_items = client.get(
        "/api/products",
        params={
            "category_id": category["id"],
            "sort_by": "price",
            "order": "asc",
        },
    ).json()["items"]
    prices = [item["price"] for item in sorted_items]
    assert prices == sorted(prices)

    # Pagination: 3 products, 2 per page -> page 2 has 1 item
    page2 = client.get(
        "/api/products", params={"page": 2, "limit": 2}
    ).json()
    assert page2["total"] == 3
    assert page2["total_pages"] == 2
    assert len(page2["items"]) == 1


def test_upload_product_image(client, admin_headers, product):
    # Minimal valid PNG header bytes; content type is what we validate.
    fake_png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    response = client.post(
        f"/api/products/{product['id']}/image",
        files={"file": ("photo.png", io.BytesIO(fake_png), "image/png")},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["image_url"].startswith("/uploads/product_")


def test_upload_rejects_non_image(client, admin_headers, product):
    response = client.post(
        f"/api/products/{product['id']}/image",
        files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
        headers=admin_headers,
    )
    assert response.status_code == 400
