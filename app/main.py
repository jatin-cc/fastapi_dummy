"""
Application entry point (like server.js / index.js in Express).

Request lifecycle in FastAPI:
    1. Uvicorn receives the HTTP request.
    2. Middleware runs (CORS check, our timing/logging middleware).
    3. FastAPI matches the route and validates path/query/body
       using type hints + Pydantic. Invalid input -> 422, your
       code never runs.
    4. Dependencies run (get_db, get_current_user, get_current_admin).
       Auth failure -> 401/403, your code never runs.
    5. Your endpoint function runs and returns data.
    6. FastAPI validates/serializes the response using response_model.
    7. Middleware runs again on the way out (adds X-Process-Time).

Sync vs async endpoints:
    - `def` endpoint: FastAPI runs it in a threadpool. Use for normal
      code and our synchronous SQLAlchemy queries. Safe default.
    - `async def` endpoint: runs on the event loop. Use only when you
      `await` non-blocking I/O (file upload read, HTTP calls).
      NEVER do blocking work (sync DB, time.sleep) inside async def:
      it would freeze the whole server, like blocking Node's event loop.
"""

import asyncio
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  (import so tables are registered)
from app.database import Base, engine, verify_db_connection
from app.routers import cart, categories, orders, products, users,wishlist

# Verify .env / database connection first so startup gives a clear message or error,
# then create tables if they do not exist yet.
verify_db_connection()
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FastAPI eCommerce API",
    description=(
        "Beginner-friendly eCommerce REST API built to learn FastAPI. "
        "Register/login via /api/auth, click Authorize (top right) and "
        "paste your token to test protected APIs. "
        "Demo accounts after running `python seed.py`: "
        "admin@example.com / admin123 and customer@example.com / customer123."
    ),
    version="1.0.0",
)

# ----------------------------------------------------------------------- CORS
# Browsers block frontend JS from calling an API on another origin
# unless the API allows it. Express equivalent: app.use(cors({...})).
# In production, replace "*" origins with your real frontend domains.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React (CRA/Next) dev server
        "http://localhost:5173",  # Vite dev server
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------------------------------------- custom middleware
@app.middleware("http")
async def log_and_time_requests(request: Request, call_next):
    """
    Runs for EVERY request, before and after the endpoint.
    Express equivalent:
        app.use((req, res, next) => { const start = Date.now(); ... next(); });
    Adds an X-Process-Time header and logs method, path, status, duration.
    """
    start = time.perf_counter()
    response = await call_next(request)  # endpoint runs here
    duration = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{duration:.4f}"
    print(
        f"{request.method} {request.url.path} "
        f"-> {response.status_code} ({duration * 1000:.1f} ms)"
    )
    return response


# ------------------------------------------------------------ exception handling
# One consistent error shape for the whole API:
#     {"success": false, "message": "..."}            (HTTPException)
#     {"success": false, "message": "...", "errors": [...]}  (validation)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Turns raise HTTPException(404, 'Product not found.') into clean JSON.
    Express equivalent: a central error-handling middleware."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": exc.detail},
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
):
    """422 errors: bad types, missing fields, failed Field() rules.
    `errors` lists exactly which field failed and why."""
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "Validation failed. Check the errors list.",
            "errors": [
                {
                    "field": ".".join(str(p) for p in error["loc"]),
                    "message": error["msg"],
                }
                for error in exc.errors()
            ],
        },
    )


# ---------------------------------------------------------------------- routes
app.include_router(users.auth_router)
app.include_router(users.users_router)
app.include_router(categories.router)
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(orders.admin_router)
app.include_router(wishlist.router)

# Serve uploaded product images at /uploads/<filename>.
# Express equivalent: app.use("/uploads", express.static("uploads")).
Path("uploads").mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


# --------------------------------------------------------------- health / demo
@app.get("/", tags=["Health"])
async def root() -> dict[str, str]:
    """Root endpoint. async def example: no blocking work inside,
    so it can run directly on the event loop."""
    return {
        "message": "Welcome to FastAPI eCommerce API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Health check. Plain `def` example: FastAPI runs it in a
    threadpool. Both styles are fine for a tiny response like this."""
    return {"status": "ok"}


@app.get("/api/async-demo", tags=["Learning"])
async def async_demo() -> dict[str, str]:
    """
    Async/await demo: `await asyncio.sleep(...)` pauses THIS request
    without blocking the server, so other requests keep flowing.
    Same idea as await new Promise(...) in Node.
    Contrast: time.sleep(1) here would block every other request.
    """
    await asyncio.sleep(0.1)
    return {"message": "This response waited 0.1s without blocking the server."}
