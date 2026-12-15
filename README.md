# FastAPI eCommerce REST API — Learn FastAPI by Building

A complete, beginner-friendly eCommerce backend built to **learn FastAPI practically**.
Written for a MERN / Express.js developer who is new to FastAPI.
Every file is commented with Express comparisons.

> **Status: complete.** Auth + roles, categories, products (search/filter/sort/
> pagination/image upload), cart, orders, admin order management, middleware,
> CORS, custom error handling, Swagger docs, and 33 passing Pytest tests.

---

## 1. Project Introduction

Customers browse products, register, log in, manage a cart and place orders.
Admins manage products, categories, users and order status.
No payment gateway — intentionally simple, learning-first, no over-engineering.

## 2. Features

- **Users:** register, login, Argon2 password hashing, JWT auth, profile, admin/customer roles
- **Categories:** full CRUD (public reads, admin writes)
- **Products:** full CRUD, PUT vs PATCH, image upload (type + 2 MB size validation),
  search, category/price filters, sorting, pagination
- **Cart:** add (quantity merge), view with totals, update quantity, remove, clear, stock checks
- **Orders:** place from cart (stock decrease + cart clear in one transaction),
  my orders, order details, price snapshot per item
- **Admin:** user management, all orders, order status lifecycle, cancel restocks items
- **Platform:** CORS, request timing/logging middleware, consistent error JSON,
  auto Swagger/OpenAPI docs, async demo endpoint, Pytest suite

## 3. Technology Stack

| Technology | Purpose | Express/MERN equivalent |
|---|---|---|
| Python 3.12+ | Language | JavaScript / Node.js |
| FastAPI | Web framework | Express.js |
| Uvicorn | ASGI server | `app.listen()` / nodemon |
| PostgreSQL (Supabase) / MySQL / SQLite | Database | PostgreSQL / MySQL |
| SQLAlchemy 2.0 (sync) | ORM | Sequelize / Prisma |
| Pydantic v2 | Validation + schemas | Joi / Zod |
| PyJWT | JWT tokens | jsonwebtoken |
| pwdlib (Argon2) | Password hashing | bcrypt |
| python-multipart | File uploads | multer |
| python-dotenv | `.env` loading | dotenv |
| Pytest + HTTPX | Testing | Jest + Supertest |

**Sync vs async choice:** synchronous SQLAlchemy + normal `def` endpoints
(FastAPI runs them in a threadpool). Simpler to learn, reads top-to-bottom.
`async def` is used where it fits: file-upload reading and `/api/async-demo`.

## 4. Folder Structure

```text
fastapi-ecommerce/
├── app/
│   ├── main.py           # Entry point: app, CORS, middleware, error handlers
│   ├── database.py       # Engine, SessionLocal, Base, get_db dependency
│   ├── models.py         # SQLAlchemy tables + relationships
│   ├── schemas.py        # Pydantic request/response schemas
│   ├── auth.py           # Password hashing + JWT create/verify
│   ├── dependencies.py   # Depends(): current user / admin / customer
│   └── routers/          # Like Express Router files
│       ├── users.py      # /api/auth/* and /api/users/*
│       ├── categories.py # /api/categories/*
│       ├── products.py   # /api/products/* (+ image upload)
│       ├── cart.py       # /api/cart/*
│       └── orders.py     # /api/orders/* and /api/admin/orders/*
├── uploads/              # Uploaded product images (served at /uploads/...)
├── tests/
│   ├── conftest.py       # Fixtures: test DB, client, auth headers
│   ├── test_users.py
│   ├── test_categories.py
│   ├── test_products.py
│   └── test_cart_orders.py
├── seed.py               # Demo data: admin, customer, categories, products
├── .env.example          # Copy to .env for MySQL + real secret
├── .gitignore
├── requirements.txt      # Dependencies (like package.json)
└── README.md
```

## 5. Python Installation

Install Python 3.12+ from https://www.python.org/downloads/
(Windows: tick **"Add python.exe to PATH"**). Verify: `python --version`.

## 6. Virtual Environment Setup

```bash
cd fastapi
python -m venv .venv            # create once (use Python 3.10+, e.g. py -3.14 -m venv .venv)
.venv\Scripts\activate.bat      # Windows Command Prompt (cmd)
.venv\Scripts\Activate.ps1      # Windows PowerShell
source .venv/bin/activate       # macOS / Linux
```

Active venv shows `(.venv)` in your terminal. Like `node_modules`, never commit it.

## 7. Dependency Installation

```bash
pip install -r requirements.txt
```

## 8. Database Setup (Supabase / PostgreSQL / MySQL / SQLite)

**Option A — Supabase (PostgreSQL, recommended):**
Copy your **Session / Transaction Pooler** connection string from Supabase
(Project Settings → Database → Connect) and put it in `.env` as `DATABASE_URL`.

**Option B — Local MySQL:**
```sql
CREATE DATABASE fastapi_ecommerce;
```

**Option C — No DB setup yet (SQLite fallback):**
Skip `DATABASE_URL` in `.env` and the app uses a local SQLite file (`ecommerce.db`)
automatically — no code change needed.

Tables are created automatically on first run (`Base.metadata.create_all`).
Real projects use migrations (Alembic) — noted as a next step, skipped for learning simplicity.

## 9. Environment Variables

```bash
cp .env.example .env     # copy .env.example .env on Windows
```

```env
# Supabase (PostgreSQL) example:
DATABASE_URL=postgresql://postgres.<project-ref>:YOUR_PASSWORD@aws-0-ap-southeast-2.pooler.supabase.com:6543/postgres

# Or MySQL example:
# DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/fastapi_ecommerce

SECRET_KEY=change-this-to-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Generate a secret: `python -c "import secrets; print(secrets.token_hex(32))"`

## 10. Database Connection Setup

`app/database.py` reads `DATABASE_URL` from `.env`, creates the SQLAlchemy
**engine** (connection pool), `SessionLocal` (one session per request), and the
`get_db` dependency that yields a session and always closes it.

Built-in Supabase & `.env` compatibility helpers in `app/database.py`:
- `_normalize_database_url()`: upgrades `postgres://` / `postgresql://` to
  `postgresql+psycopg://`, safely URL-encodes special characters (like `@`) in
  passwords, and adds `sslmode=require` for Supabase hosts.
- `_build_connect_args()`: sets `prepare_threshold=None` for Supabase
  Transaction Pooler (`:6543` / `pooler.supabase.com`) so `psycopg` works with PgBouncer.
- `verify_db_connection()`: runs `SELECT 1` on startup and in `seed.py`, printing
  `[DB] Connected successfully using .env DATABASE_URL: ...` (or a clear `[DB ERROR]` message).

## 11. How to Run the Application

```bash
python seed.py                          # demo data (once, safe to re-run)
uvicorn app.main:app --reload           # --reload = nodemon, dev only
```

Demo logins created by seed:

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `admin123` |
| Customer | `customer@example.com` | `customer123` |

Change/delete these before any real deployment.

## 12. Swagger Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json

**Testing protected APIs in Swagger:** login via `POST /api/auth/login`,
copy `access_token`, click **Authorize** (top right), paste the token.
(Or use Authorize directly with email in the username field — it calls
`POST /api/auth/token`, the form version of login.)

## 13. API Endpoint List

Access key: 🌐 public · 🔑 logged in · 👤 customer · 🛡️ admin

| Method | Endpoint | Access | Description |
|---|---|---|---|
| GET | `/` , `/health` | 🌐 | Welcome / health check |
| GET | `/api/async-demo` | 🌐 | Async/await demo |
| POST | `/api/auth/register` | 🌐 | Register (always customer role) |
| POST | `/api/auth/login` | 🌐 | Login (JSON) → JWT |
| POST | `/api/auth/token` | 🌐 | Login (form, for Swagger Authorize) |
| GET | `/api/auth/me` | 🔑 | My profile |
| PUT | `/api/auth/me` | 🔑 | Update my profile |
| GET | `/api/users` | 🛡️ | List users |
| GET | `/api/users/{user_id}` | 🛡️ | Get user |
| PUT | `/api/users/{user_id}` | 🛡️ | Update role / is_active |
| DELETE | `/api/users/{user_id}` | 🛡️ | Delete user |
| POST | `/api/categories` | 🛡️ | Create category |
| GET | `/api/categories` | 🌐 | List categories |
| GET | `/api/categories/{id}` | 🌐 | Category details |
| PUT | `/api/categories/{id}` | 🛡️ | Replace category |
| DELETE | `/api/categories/{id}` | 🛡️ | Delete (blocked if products exist) |
| POST | `/api/products` | 🛡️ | Create product |
| GET | `/api/products` | 🌐 | List: search/filter/sort/paginate |
| GET | `/api/products/{id}` | 🌐 | Product details |
| PUT | `/api/products/{id}` | 🛡️ | Full replace (all fields) |
| PATCH | `/api/products/{id}` | 🛡️ | Partial update (sent fields only) |
| DELETE | `/api/products/{id}` | 🛡️ | Delete product + image |
| POST | `/api/products/{id}/image` | 🛡️ | Upload image (jpg/png/webp/gif, ≤2 MB) |
| GET | `/api/cart` | 👤 | View cart + totals |
| POST | `/api/cart/items` | 👤 | Add to cart (merges quantity) |
| PATCH | `/api/cart/items/{item_id}` | 👤 | Update quantity |
| DELETE | `/api/cart/items/{item_id}` | 👤 | Remove item |
| DELETE | `/api/cart` | 👤 | Clear cart |
| POST | `/api/orders` | 👤 | Place order from cart |
| GET | `/api/orders` | 👤 | My orders |
| GET | `/api/orders/{order_id}` | 👤 | My order details |
| GET | `/api/admin/orders` | 🛡️ | All orders |
| GET | `/api/admin/orders/{order_id}` | 🛡️ | Any order details |
| PATCH | `/api/admin/orders/{order_id}/status` | 🛡️ | Update status (cancel restocks) |

Product listing examples (all combinable):

```text
GET /api/products?page=1&limit=10
GET /api/products?search=shirt
GET /api/products?category_id=2
GET /api/products?min_price=100&max_price=1000
GET /api/products?sort_by=price&order=asc
GET /api/products?search=shirt&category_id=2&sort_by=price&order=desc&page=1&limit=5
```

## 14. Authentication Instructions

1. `POST /api/auth/register` → account created (password Argon2-hashed).
2. `POST /api/auth/login` → `{access_token, token_type: "bearer", user}`.
3. Send the token on protected requests: `Authorization: Bearer <token>`.
4. Token expires after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 60).
5. `401` = not logged in / bad token. `403` = logged in but wrong role.

## 15. Example Requests and Responses

```bash
# Login
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"customer@example.com","password":"customer123"}'
# {"access_token":"eyJ...","token_type":"bearer","user":{...}}

# Search products
curl "http://127.0.0.1:8000/api/products?search=shirt&sort_by=price&order=asc"
# {"items":[...],"total":2,"page":1,"limit":10,"total_pages":1}

# Add to cart (protected)
curl -X POST http://127.0.0.1:8000/api/cart/items \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"product_id":1,"quantity":2}'
# {"items":[...],"total_items":2,"total_price":3998.0}

# Error shape (everywhere)
# {"success":false,"message":"Product not found."}
# Validation: {"success":false,"message":"...","errors":[{"field":"body.price","message":"..."}]}
```

## 16. Database Tables and Relationships

```text
users        id, name, email (unique), hashed_password, role, is_active, created_at
categories   id, name (unique), description, created_at
products     id, name, description, price, stock, image_url,
             category_id -> categories.id, created_at
cart_items   id, user_id -> users.id, product_id -> products.id, quantity, created_at
orders       id, user_id -> users.id, total_amount, status, created_at
order_items  id, order_id -> orders.id, product_id -> products.id,
             quantity, price_at_purchase
```

- One category → many products; one user → many cart items + orders; one order → many items.
- No separate `carts` table: a cart is all `cart_items` for that user. Simple on purpose.
- `price_at_purchase` freezes the paid price; later price changes never rewrite old orders.
- Order status flow: `pending → confirmed → shipped → delivered`, or `cancelled` (restocks).

## 17. File Upload Instructions

`POST /api/products/{id}/image` as admin, multipart form field name `file`.
Allowed: jpg/png/webp/gif, max 2 MB. Saved in `uploads/` with a random name,
served at `/uploads/<filename>`, path stored in `products.image_url`.
In Swagger: open the endpoint → Try it out → choose file → Execute.

## 18. How to Run Tests

```bash
pytest            # all tests
pytest -v         # verbose, one line per test
pytest tests/test_products.py -v   # one file
```

Tests use a separate in-memory SQLite DB (dependency override in
`tests/conftest.py`) — your real data is never touched.
Coverage: register/login/profile, unauthorized + forbidden access,
category/product CRUD, PUT vs PATCH, search/filter/sort/pagination,
image upload validation, cart merge/stock rules, order placement,
stock decrease, admin status update, cancel restock. **33 tests.**

## 19. Common Errors and Solutions

| Error | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'fastapi'` | venv inactive / not installed | Activate `.venv`, `pip install -r requirements.txt` |
| `Could not import module "app.main"` | Wrong folder | Run uvicorn from inside `fastapi-ecommerce/` |
| `address already in use` | Port 8000 busy | `--port 8001` |
| `401 Not authenticated` | Missing/invalid Bearer token | Login, send `Authorization: Bearer <token>` |
| `403 Admin access required` | Customer token on admin API | Login as admin |
| `422 Validation failed` | Bad body/query types or values | Read `errors` list in response |
| `TypeError: unsupported operand type(s) for \|` | Python < 3.10 used in `.venv` | Recreate `.venv` with Python 3.10+ (`py -3.14 -m venv .venv`) |
| `ModuleNotFoundError: No module named 'psycopg'` | PostgreSQL driver missing | Install `psycopg[binary]` (`pip install -r requirements.txt`) |
| `[DB ERROR] failed to resolve host` | Unencoded `@` in DB password or wrong host | Handled automatically by `_normalize_database_url()`, or check `.env` host |
| MySQL `Access denied` / `Unknown database` | Wrong `.env` / DB not created | Check `DATABASE_URL`, run `CREATE DATABASE ...` |
| Upload `400 Only jpg...` | Wrong file type or >2 MB | Use jpg/png/webp/gif under 2 MB |
| Swagger Authorize fails | Email typed wrong | Username field = your email, or paste token from login |

## 20. Complete Learning Roadmap (how this project maps to topics)

| Phase | Topic | Where in code |
|---|---|---|
| 1 | Intro + setup | `main.py`, Uvicorn, `/docs` |
| 2 | HTTP methods, PUT vs PATCH | products router |
| 3 | Path/query params, body, validation | products list, `Query(...)`, schemas |
| 4 | Pydantic, response models, status codes | `schemas.py`, `response_model=` |
| 5 | Structure + APIRouter | `app/routers/*` |
| 6 | Depends(), middleware, CORS, exceptions | `dependencies.py`, `main.py` |
| 7 | PostgreSQL (Supabase) / MySQL + SQLAlchemy | `database.py`, `models.py` |
| 8 | Product/category CRUD | routers + transactions |
| 9 | Auth + JWT | `auth.py`, users router |
| 10 | Roles + security | `get_current_admin/customer` |
| 11 | File uploads | `POST /api/products/{id}/image` |
| 12 | Async/await | upload endpoint, `/api/async-demo` |
| 13 | Pagination/search/filter | `GET /api/products` |
| 14 | Cart + orders | cart/orders routers |
| 15 | Swagger + Pytest | `/docs`, `tests/` |
| 16 | Final integration | this README + seed |

**Suggested next steps after this project:** Alembic migrations,
refresh tokens, password reset, Decimal money fields, Docker,
deploying with `uvicorn` behind a reverse proxy.
