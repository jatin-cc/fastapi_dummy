





# Todo Pro API — Complete Project Blueprint & Learning Guide

Yeh document ek complete **FastAPI Todo App** banane ke liye step-by-step specification aur blueprint hai. Isme saare **requirements, database models, schemas, file structure, API endpoints, implementation snippets, aur PyTest test plan** diye gaye hain taaki aap poora project khud se build kar sakein.

---

## 1. Topics Covered (Learning Checklist)

| # | Topic | How It Is Applied in This Project |
|---|---|---|
| 1 | **API Authentication** | User Register, Login, Argon2 Password Hashing (`pwdlib`), JWT Access Tokens (`PyJWT`), `GET /api/auth/me` |
| 2 | **Role-Based Access & API Security** | `user` vs `admin` roles (`require_admin`), per-user todo ownership check (`403 Forbidden`), security response headers |
| 3 | **Middleware, CORS & Exception Handling** | Custom HTTP Middleware (`X-Request-ID`, `X-Process-Time-Ms`), `CORSMiddleware`, custom `AppException` classes & global `@app.exception_handler` |
| 4 | **File Upload & File Handling APIs** | `UploadFile` se todo attachment upload (`.png`, `.jpg`, `.jpeg`, `.pdf`, `.txt`, max 2 MB), `FileResponse` se download, disk cleanup on delete |
| 5 | **Async/Await & Asynchronous APIs** | `async def` route handlers, `await file.read()`, aur `await anyio.to_thread.run_sync(...)` taaki blocking DB/disk I/O event loop block na kare |
| 6 | **API Pagination, Search & Filtering** | `page`, `page_size`, `search` (title/description), `status`, `priority`, `tag`, `sort_by`, `sort_order` |
| 7 | **Automatic Swagger / OpenAPI Docs** | `openapi_tags`, route `summary`, `responses={401/403/404/409}`, aur Pydantic `Field(..., examples=[...])` |
| 8 | **FastAPI Testing with PyTest** | Isolated in-memory SQLite (`app.dependency_overrides[get_db]`), `tmp_path` uploads, fixtures (`client`, `user_headers`, `admin_headers`), aur full test cases |
| 9 | **Real-World FastAPI REST API Project** | Clean modular architecture, `.env` config, `/health` endpoint, proper HTTP status codes, aur `README.md` |

---

## 2. Project Requirements

### Functional Requirements
1. **User Management & Auth**
   - User register kar sake (`name`, `email`, `password`). Default role hamesha `user` rahega (koi khud ko `admin` nahi bana sakta).
   - Duplicate email par `409 Conflict` return ho.
   - Login par email + password verify karke JWT token (`access_token`, `token_type: "bearer"`) mile.
   - Protected routes par invalid/missing token ke liye `401 Unauthorized` return ho.
2. **Todo CRUD & Ownership**
   - Logged-in user apna todo create, list, view, update (`PATCH`), aur delete kar sake.
   - Ek user dusre user ka todo na dekh sake, na edit/delete kar sake (`403 Forbidden`).+
   - Todo delete hone par uske saare attachments DB aur disk dono se delete ho jayein.
3. **Pagination, Search, Filtering & Sorting**
   - `GET /api/todos` me `page` (default `1`) aur `page_size` (default `10`, max `100`) ho.
   - `search` keyword `title` aur `description` me case-insensitive search kare.
   - Filters: `status` (`pending`, `in_progress`, `completed`), `priority` (`low`, `medium`, `high`), `tag`.
   - Sorting: `sort_by` (`created_at`, `due_date`, `priority`, `title`) aur `sort_order` (`asc`, `desc`).
   - Response me `items`, `total`, `page`, `page_size`, `total_pages` return ho.
4. **File Attachments**
   - User apne todo par file attach kar sake (`POST /api/todos/{id}/attachments`).
   - Sirf allowed extensions (`.png`, `.jpg`, `.jpeg`, `.pdf`, `.txt`) aur max `2 MB` size allow ho; warna `400 Bad Request`.
   - File disk par unique UUID name se save ho (`todo_{id}_{uuid}.{ext}`).
   - User attachment download (`GET`) aur delete (`DELETE`) kar sake.
5. **Admin Panel (RBAC)**
   - `/api/admin/*` endpoints sirf `admin` role wale users ke liye open hon; normal `user` ko `403 Forbidden` mile.
   - Admin saare users ki list dekh sake, kisi user ka role update kar sake, aur sabhi users ke todos dekh sake.

### Non-Functional Requirements
- **Uniform Error Format**: Har error (`400`, `401`, `403`, `404`, `409`, `422`, `500`) ek consistent JSON shape return kare:
  ```json
  {
    "success": false,
    "error": "Validation Error",
    "detail": "...",
    "request_id": "uuid-from-middleware"
  }
  ```
- **Security Headers & Tracing**: Har response me `X-Request-ID`, `X-Process-Time-Ms`, `X-Content-Type-Options: nosniff`, aur `X-Frame-Options: DENY` headers aayein.
- **CORS**: `.env` me configured `CORS_ORIGINS` se frontend requests allow hon.

---

## 3. Recommended File Structure

```text
todo_app/
├── app/
│   ├── __init__.py
│   ├── config.py          # .env loading, SECRET_KEY, DATABASE_URL, UPLOAD_DIR, CORS_ORIGINS
│   ├── database.py        # SQLAlchemy engine, SessionLocal, Base, get_db dependency
│   ├── models.py          # ORM Models: User, Todo, TodoAttachment + Enums
│   ├── schemas.py         # Pydantic v2 Request/Response models + OpenAPI examples
│   ├── auth.py            # hash_password, verify_password, create_access_token, get_current_user, require_admin
│   ├── exceptions.py      # AppException, NotFoundException, ForbiddenException, BadRequestException + global handlers
│   ├── middleware.py      # RequestContextAndSecurityMiddleware (Request ID, timing, security headers)
│   ├── main.py            # FastAPI app, lifespan, OpenAPI metadata, CORS, middleware, routers, /health
│   └── routers/
│       ├── __init__.py
│       ├── auth.py        # /api/auth/register, /login, /me
│       ├── todos.py       # /api/todos/* (CRUD, search/filter/pagination, attachments)
│       └── admin.py       # /api/admin/* (users list, role update, all todos)
├── tests/
│   ├── __init__.py
│   ├── conftest.py        # In-memory SQLite override, tmp_path uploads, client/user/admin fixtures
│   ├── test_auth.py
│   ├── test_todos.py
│   ├── test_uploads.py
│   └── test_admin_and_middleware.py
├── uploads/               # Uploaded attachment files (.gitkeep)
├── .env.example
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## 4. Database Models (`app/models.py`)

### Entity Relationship
- **User (1) ─── (Many) Todo** (`cascade="all, delete-orphan"`)
- **Todo (1) ─── (Many) TodoAttachment** (`cascade="all, delete-orphan"`)

### Enums
- `UserRole`: `"user"`, `"admin"`
- `TodoStatus`: `"pending"`, `"in_progress"`, `"completed"`
- `TodoPriority`: `"low"`, `"medium"`, `"high"`

### Table Schemas

#### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | Integer | Primary Key, Indexed |
| `name` | String(100) | Not Null |
| `email` | String(255) | Unique, Indexed, Not Null |
| `hashed_password` | String(255) | Not Null |
| `role` | Enum(`UserRole`) | Default `user`, Not Null |
| `created_at` | DateTime(TZ) | Default UTC now |

#### `todos`
| Column | Type | Constraints |
|---|---|---|
| `id` | Integer | Primary Key, Indexed |
| `title` | String(200) | Not Null, Indexed |
| `description` | Text | Nullable |
| `status` | Enum(`TodoStatus`) | Default `pending`, Indexed |
| `priority` | Enum(`TodoPriority`) | Default `medium`, Indexed |
| `tag` | String(50) | Nullable, Indexed |
| `due_date` | DateTime(TZ) | Nullable |
| `owner_id` | Integer | ForeignKey(`users.id`, ondelete=`CASCADE`), Not Null |
| `created_at` | DateTime(TZ) | Default UTC now |
| `updated_at` | DateTime(TZ) | Auto-updated UTC now |

#### `todo_attachments`
| Column | Type | Constraints |
|---|---|---|
| `id` | Integer | Primary Key, Indexed |
| `todo_id` | Integer | ForeignKey(`todos.id`, ondelete=`CASCADE`), Not Null |
| `original_filename` | String(255) | Not Null |
| `stored_filename` | String(255) | Unique, Not Null |
| `content_type` | String(100) | Not Null |
| `file_size` | Integer | Not Null |
| `uploaded_at` | DateTime(TZ) | Default UTC now |

---

## 5. Pydantic Schemas (`app/schemas.py`)

Har schema me `Field(..., examples=[...])` use karein taaki Swagger UI (`/docs`) me automatic sample payloads dikhen:

- **Auth**:
  - `UserRegister`: `name` (2–100 chars), `email` (`EmailStr`), `password` (6–128 chars)
  - `UserLogin`: `email`, `password`
  - `UserOut`: `id`, `name`, `email`, `role`, `created_at` (`model_config = ConfigDict(from_attributes=True)`) — *never include `hashed_password`!*
  - `TokenOut`: `access_token`, `token_type = "bearer"`
  - `RoleUpdate`: `role` (`UserRole`)
- **Todos & Attachments**:
  - `AttachmentOut`: `id`, `todo_id`, `original_filename`, `content_type`, `file_size`, `uploaded_at`
  - `TodoCreate`: `title`, `description?`, `status`, `priority`, `tag?`, `due_date?`
  - `TodoUpdate`: sabhi fields optional (`None` default) for `PATCH`
  - `TodoOut`: all todo fields + `attachments: list[AttachmentOut] = []`
  - `PaginatedTodos`: `items: list[TodoOut]`, `total`, `page`, `page_size`, `total_pages`
- **Errors**:
  - `ErrorResponse`: `success: bool = False`, `error: str`, `detail`, `request_id`

---

## 6. Complete API Endpoints

### Health
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Returns `{"status": "ok", "service": "todo-pro-api"}` |

### Authentication (`/api/auth`)
| Method | Path | Auth | Success Code | Description |
|---|---|---|---|---|
| `POST` | `/api/auth/register` | Public | `201` | Create user (`role="user"`), `409` on duplicate email |
| `POST` | `/api/auth/login` | Public | `200` | Verify credentials, return JWT `TokenOut`, `401` on failure |
| `GET` | `/api/auth/me` | Bearer | `200` | Return current `UserOut` |

### Todos & File Attachments (`/api/todos`)
| Method | Path | Auth | Success Code | Description |
|---|---|---|---|---|
| `POST` | `/api/todos` | Bearer | `201` | Create todo for current user |
| `GET` | `/api/todos` | Bearer | `200` | Paginated list with `page`, `page_size`, `search`, `status`, `priority`, `tag`, `sort_by`, `sort_order` |
| `GET` | `/api/todos/{todo_id}` | Owner / Admin | `200` | Get single todo (`403` if not owner, `404` if missing) |
| `PATCH` | `/api/todos/{todo_id}` | Owner / Admin | `200` | Partial update using `payload.model_dump(exclude_unset=True)` |
| `DELETE` | `/api/todos/{todo_id}` | Owner / Admin | `204` | Delete todo + delete attachment files from disk |
| `POST` | `/api/todos/{todo_id}/attachments` | Owner / Admin | `201` | Upload file (`UploadFile`), validate extension & size (max 2 MB) |
| `GET` | `/api/todos/{todo_id}/attachments/{attachment_id}` | Owner / Admin | `200` | Download file via `FileResponse` |
| `DELETE` | `/api/todos/{todo_id}/attachments/{attachment_id}` | Owner / Admin | `204` | Delete attachment record + file on disk |

### Admin RBAC (`/api/admin`)
| Method | Path | Auth | Success Code | Description |
|---|---|---|---|---|
| `GET` | `/api/admin/users` | Admin only | `200` | List all registered users |
| `PATCH` | `/api/admin/users/{user_id}/role` | Admin only | `200` | Promote/demote user role |
| `GET` | `/api/admin/todos` | Admin only | `200` | Paginated list of all users' todos |

---

## 7. Topic-by-Topic Implementation Guide (Reference Patterns)

### A. JWT Auth & RBAC (`app/auth.py`)
```python
from pwdlib import PasswordHash
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

password_hasher = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    # 1. Check Bearer header -> 401 if missing
    # 2. jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    # 3. Load User from DB -> 401 if not found
    ...

def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required")
    return current_user
```

### B. Middleware & CORS (`app/middleware.py` & `app/main.py`)
```python
class RequestContextAndSecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - start) * 1000:.2f}"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response
```
`app/main.py` me `CORSMiddleware` add karein (`allow_origins=CORS_ORIGINS`, `allow_methods=["*"]`, `allow_headers=["*"]`).

### C. Global Exception Handling (`app/exceptions.py`)
Custom `AppException(status_code, error, detail)` banayein aur `@app.exception_handler` register karein for:
- `AppException`
- `HTTPException`
- `RequestValidationError` (`422`)
- `Exception` (`500`)

### D. Async/Await & File Upload (`app/routers/todos.py`)
```python
@router.post("/{todo_id}/attachments", response_model=AttachmentOut, status_code=201)
async def upload_attachment(
    todo_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await anyio.to_thread.run_sync(_get_owned_todo, db, todo_id, current_user)
    content = await file.read()  # Async non-blocking read
    # Validate extension & size -> save with uuid4 filename -> save TodoAttachment in DB
```

### E. Pagination, Search & Filtering (`GET /api/todos`)
- `filters = [Todo.owner_id == current_user.id]`
- `if search`: `or_(Todo.title.ilike(f"%{search}%"), Todo.description.ilike(f"%{search}%"))`
- `if status_filter`: `Todo.status == status_filter`
- `if priority`: `Todo.priority == priority`
- `if tag`: `Todo.tag == tag`
- `total = db.scalar(select(func.count(Todo.id)).where(*filters))`
- `.order_by(order_expr).offset((page - 1) * page_size).limit(page_size)`

---

## 8. PyTest Setup & Test Cases Plan (`tests/`)

### `pytest.ini`
```ini
[pytest]
testpaths = tests
pythonpath = .
```

### `tests/conftest.py` (Fixtures)
1. **In-memory SQLite** (`sqlite://` + `StaticPool`) aur `app.dependency_overrides[get_db] = override_get_db` taaki tests kabhi aapka real database touch na karein.
2. `client(tmp_path, monkeypatch)`: Har test se pehle tables drop/create kare aur `UPLOAD_DIR` ko `tmp_path / "uploads"` par point kare.
3. `user_headers`, `other_user_headers`, `admin_headers`: Test users create karke JWT `Authorization` headers return karein.
4. `sample_todo`: Ek sample todo create karke return kare.

### Minimum Test Cases to Write
- **`test_auth.py`**: register (`201`), duplicate email (`409`), login + `/me` (`200`), wrong password (`401`), missing token (`401`).
- **`test_todos.py`**: create/get/patch/delete (`201`/`200`/`204`/`404`), dusre user ka todo access karne par `403`, pagination + search + filter + sort.
- **`test_uploads.py`**: upload + download + delete (`201`/`200`/`204`), invalid extension (`400`), oversized file (`400`).
- **`test_admin_and_middleware.py`**: normal user on `/api/admin/*` (`403`), admin on `/api/admin/*` (`200`), `X-Request-ID` & security headers check, CORS preflight (`OPTIONS`), validation error JSON shape (`422`).

---

## 9. Step-by-Step Build & Run Commands

1. **Dependencies (`requirements.txt`)**:
   `fastapi`, `uvicorn[standard]`, `SQLAlchemy>=2.0`, `pydantic[email]>=2.0`, `PyJWT`, `pwdlib[argon2]`, `python-multipart`, `python-dotenv`, `anyio`, `pytest`, `httpx`
2. **Environment setup**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   copy .env.example .env
   ```
3. **Recommended Build Order**:
   `config.py` → `database.py` → `models.py` → `schemas.py` → `auth.py` → `exceptions.py` → `middleware.py` → `routers/auth.py` → `routers/todos.py` → `routers/admin.py` → `main.py` → `tests/`
4. **Run Server & Open Swagger UI**:
   ```powershell
   uvicorn app.main:app --reload
   # Open http://127.0.0.1:8000/docs
   ```
5. **Run Tests**:
   ```powershell
   pytest -v
   ```
