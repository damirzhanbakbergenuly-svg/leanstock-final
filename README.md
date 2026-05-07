# LeanStock Final Backend

LeanStock is a FastAPI backend for inventory management. It includes JWT auth, email verification, password reset, RBAC, inventory workflows, admin endpoints, background email jobs, Swagger docs, and tests.

## 1. Install

```bash
cd leanstock_final
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and change `SECRET_KEY` to any long secret that does not start with `CHANGE_ME`.

Example:

```env
SECRET_KEY=my_super_secret_key_for_defense_123456789
```

## 2. Run app

```bash
uvicorn app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
```

## 3. Defense flow in Postman

### Register
POST `http://127.0.0.1:8000/auth/register`

```json
{
  "full_name": "Admin User",
  "email": "admin@test.com",
  "password": "Admin123!",
  "role": "admin"
}
```

In dev mode, response contains `dev_verify_token`. Also check terminal for email simulation.

### Verify email
GET `http://127.0.0.1:8000/auth/verify-email?token=PASTE_TOKEN_HERE`

### Login
POST `http://127.0.0.1:8000/auth/login`

```json
{
  "email": "admin@test.com",
  "password": "Admin123!"
}
```

Copy `access_token`. In Postman Authorization tab choose Bearer Token and paste it.

### Create warehouse
POST `/inventory/warehouses`

```json
{
  "name": "Main Warehouse",
  "location": "Almaty"
}
```

Create another warehouse:

```json
{
  "name": "Reserve Warehouse",
  "location": "Astana"
}
```

### Create product
POST `/inventory/products`

```json
{
  "sku": "KB-001",
  "name": "Gaming Keyboard",
  "category": "Electronics",
  "reorder_level": 5,
  "price": 25000
}
```

### Set stock
POST `/inventory/stock`

```json
{
  "product_id": 1,
  "warehouse_id": 1,
  "quantity": 20
}
```

### Transfer stock
POST `/inventory/transfer`

```json
{
  "product_id": 1,
  "from_warehouse_id": 1,
  "to_warehouse_id": 2,
  "quantity": 10
}
```

### Low stock
GET `/inventory/low-stock`

### Admin users
GET `/admin/users`

### Audit logs
GET `/admin/audit-logs`

### Background jobs
POST `/jobs/send-test-email`

POST `/jobs/low-stock-alerts`

If Redis is not running, the project safely falls back to console email simulation. For real Redis worker:

```bash
redis-server
rq worker emails
```

## 4. Tests

```bash
pytest
```

## 5. Generate openapi.yaml

```bash
python export_openapi.py
```

## Architecture

- FastAPI for API layer
- SQLModel ORM for all database operations
- JWT access and refresh tokens
- RBAC roles: admin, manager, staff
- SlowAPI for rate limiting foundation
- RQ + Redis for background jobs
- SMTP email service with console fallback for local defense
- Swagger UI available at `/docs`

## Important

No raw SQL is used. All database operations are done through SQLModel ORM.
"# leanstock-final" 
