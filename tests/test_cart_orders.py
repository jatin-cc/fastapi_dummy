"""Cart + order flow tests, including stock and ownership rules."""


def _add_to_cart(client, customer_headers, product_id, quantity=1):
    return client.post(
        "/api/cart/items",
        json={"product_id": product_id, "quantity": quantity},
        headers=customer_headers,
    )


def test_cart_add_merge_update_remove(client, customer_headers, product):
    added = _add_to_cart(client, customer_headers, product["id"], quantity=2)
    assert added.status_code == 201
    cart = added.json()
    assert cart["total_items"] == 2
    assert cart["total_price"] == 3998.0

    # Adding the same product merges quantity instead of a second row.
    merged = _add_to_cart(client, customer_headers, product["id"], quantity=1)
    assert len(merged.json()["items"]) == 1
    assert merged.json()["total_items"] == 3

    item_id = merged.json()["items"][0]["id"]
    updated = client.patch(
        f"/api/cart/items/{item_id}",
        json={"quantity": 1},
        headers=customer_headers,
    )
    assert updated.json()["total_price"] == 1999.0

    removed = client.delete(
        f"/api/cart/items/{item_id}", headers=customer_headers
    )
    assert removed.json()["items"] == []
    assert removed.json()["total_price"] == 0


def test_cart_rejects_more_than_stock(client, customer_headers, product):
    response = _add_to_cart(client, customer_headers, product["id"], quantity=999)
    assert response.status_code == 400


def test_admin_cannot_use_cart(client, admin_headers, product):
    response = _add_to_cart(client, admin_headers, product["id"])
    assert response.status_code == 403


def test_place_order_clears_cart_and_reduces_stock(
    client, customer_headers, product
):
    _add_to_cart(client, customer_headers, product["id"], quantity=3)

    order = client.post("/api/orders", headers=customer_headers)
    assert order.status_code == 201, order.text
    data = order.json()
    assert data["status"] == "pending"
    assert data["total_amount"] == 5997.0
    assert data["items"][0]["price_at_purchase"] == 1999.0
    assert data["items"][0]["quantity"] == 3

    # Cart is empty after ordering.
    cart = client.get("/api/cart", headers=customer_headers).json()
    assert cart["items"] == []

    # Stock went 10 -> 7.
    refreshed = client.get(f"/api/products/{product['id']}").json()
    assert refreshed["stock"] == 7

    # Order appears in my orders + details.
    my_orders = client.get("/api/orders", headers=customer_headers).json()
    assert len(my_orders) == 1
    details = client.get(
        f"/api/orders/{data['id']}", headers=customer_headers
    )
    assert details.status_code == 200


def test_place_order_with_empty_cart_fails(client, customer_headers):
    response = client.post("/api/orders", headers=customer_headers)
    assert response.status_code == 400


def test_admin_views_and_updates_order_status(
    client, admin_headers, customer_headers, product
):
    _add_to_cart(client, customer_headers, product["id"], quantity=1)
    order_id = client.post("/api/orders", headers=customer_headers).json()["id"]

    all_orders = client.get("/api/admin/orders", headers=admin_headers)
    assert all_orders.status_code == 200
    assert len(all_orders.json()) == 1

    # Customer cannot use admin order APIs.
    assert (
        client.get("/api/admin/orders", headers=customer_headers).status_code
        == 403
    )

    updated = client.patch(
        f"/api/admin/orders/{order_id}/status",
        json={"status": "shipped"},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "shipped"


def test_cancelled_order_restocks(client, admin_headers, customer_headers, product):
    _add_to_cart(client, customer_headers, product["id"], quantity=4)
    order_id = client.post("/api/orders", headers=customer_headers).json()["id"]
    assert client.get(f"/api/products/{product['id']}").json()["stock"] == 6

    client.patch(
        f"/api/admin/orders/{order_id}/status",
        json={"status": "cancelled"},
        headers=admin_headers,
    )
    assert client.get(f"/api/products/{product['id']}").json()["stock"] == 10
