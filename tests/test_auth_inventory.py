import os
import sys

sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.main import app
from app.core.db import init_db, engine
from app.models.user import User
init_db()

client = TestClient(app)


def test_full_auth_and_inventory_flow():
    email = "admin_test_final2@test.com"

    r = client.post("/auth/register", json={
        "full_name": "Admin User",
        "email": email,
        "password": "Admin123!",
        "role": "admin"
    })

    assert r.status_code in [200, 409]

    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == email)).first()
        assert user is not None
        user.is_verified = True
        session.add(user)
        session.commit()

    login = client.post("/auth/login", json={
        "email": email,
        "password": "Admin123!"
    })

    assert login.status_code == 200

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    w1 = client.post("/inventory/warehouses", json={
        "name": "Test Warehouse 1",
        "location": "Almaty"
    }, headers=headers)

    assert w1.status_code in [200, 201]

    p1 = client.post("/inventory/products", json={
        "sku": "TEST-LAP-002",
        "name": "Test Laptop",
        "category": "Electronics",
        "reorder_level": 10,
        "price": 350000
    }, headers=headers)

    assert p1.status_code in [200, 201, 409]

    low = client.get("/inventory/low-stock", headers=headers)
    assert low.status_code == 200