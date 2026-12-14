"""
Pytest fixtures shared by all test files.

Express comparison: Jest setup + Supertest agent.
    const request = require("supertest"); request(app).get(...)

Key idea: tests use a SEPARATE in-memory SQLite database,
never your real MySQL/SQLite data. We do this with FastAPI's
dependency_overrides: swap get_db for a test version.
Each test gets fresh empty tables, so tests cannot affect each other.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import hash_password
from app.database import Base, get_db
from app.main import app
from app.models import Category, Product, User, UserRole

# In-memory SQLite. StaticPool keeps ONE shared connection,
# otherwise every session would see a different empty database.
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture()
def client():
    """Fresh database + TestClient for every single test."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db_session(client):
    """Direct DB access for arranging test data (admin user, products)."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def _make_user(db, name: str, email: str, password: str, role: UserRole) -> User:
    user = User(
        name=name,
        email=email,
        hashed_password=hash_password(password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _login_headers(client, email: str, password: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client, db_session):
    _make_user(db_session, "Admin", "admin@test.com", "admin123", UserRole.ADMIN)
    return _login_headers(client, "admin@test.com", "admin123")


@pytest.fixture()
def customer_headers(client, db_session):
    _make_user(
        db_session, "Customer", "customer@test.com", "customer123", UserRole.CUSTOMER
    )
    return _login_headers(client, "customer@test.com", "customer123")


@pytest.fixture()
def category(client, admin_headers):
    response = client.post(
        "/api/categories",
        json={"name": "Electronics", "description": "Gadgets"},
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture()
def product(client, admin_headers, category):
    response = client.post(
        "/api/products",
        json={
            "name": "Wireless Headphones",
            "description": "Bluetooth headphones",
            "price": 1999.0,
            "stock": 10,
            "category_id": category["id"],
        },
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    return response.json()
