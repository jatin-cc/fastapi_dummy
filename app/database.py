"""
Database connection setup (SQLAlchemy 2.0, synchronous).

Express comparison:
    // Sequelize
    const sequelize = new Sequelize(process.env.DATABASE_URL);

Choice made for learning: SYNCHRONOUS SQLAlchemy.
Why? The code reads top-to-bottom like normal Python, queries are simple,
and FastAPI automatically runs normal `def` endpoints in a threadpool,
so the server does not block. Async SQLAlchemy adds complexity
(async engine, AsyncSession, await on every query) with no benefit
at this project size. We still learn async/await separately (see main.py).

Which database is used?
    - If DATABASE_URL is set in .env  -> that database (use MySQL there).
    - If not set                      -> local SQLite file, so the project
                                         runs instantly with zero setup.

MySQL example for .env:
    DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/fastapi_ecommerce
"""

import os
from urllib.parse import quote

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Load variables from the .env file into os.environ (like dotenv in Node).
load_dotenv()


def _normalize_database_url(raw_url: str) -> str:
    """
    Normalize DATABASE_URL for SQLAlchemy + Supabase/PostgreSQL compatibility:
    - Upgrades `postgres://` or `postgresql://` to `postgresql+psycopg://`.
    - Percent-encodes unescaped `@` (and other special chars) in the password
      when the authority section has multiple `@` signs.
    - Adds `sslmode=require` for Supabase hosts when not already specified.
    """
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]

    if "://" in url and not url.startswith("sqlite"):
        scheme, rest = url.split("://", 1)
        path_idx = rest.find("/")
        authority = rest if path_idx == -1 else rest[:path_idx]
        suffix = "" if path_idx == -1 else rest[path_idx:]

        if authority.count("@") > 1:
            userinfo, hostinfo = authority.rsplit("@", 1)
            if ":" in userinfo:
                user, password = userinfo.split(":", 1)
                if "%" not in password:
                    password = quote(password, safe="")
                authority = f"{user}:{password}@{hostinfo}"
            url = f"{scheme}://{authority}{suffix}"

        if ("supabase.com" in authority or "supabase.co" in authority) and "sslmode=" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}sslmode=require"

    return url


def _build_connect_args(url: str) -> dict:
    """Return dialect-specific connection arguments."""
    if url.startswith("sqlite"):
        return {"check_same_thread": False}
    # Supabase Transaction Pooler (PgBouncer on port 6543) does not support
    # psycopg3 server-side prepared statements.
    if url.startswith("postgresql+psycopg") and (":6543/" in url or "pooler.supabase.com" in url):
        return {"prepare_threshold": None}
    return {}


RAW_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ecommerce.db")
DATABASE_URL = _normalize_database_url(RAW_DATABASE_URL)
connect_args = _build_connect_args(DATABASE_URL)

# Engine = the connection pool to the database. Created once, reused.
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)


def verify_db_connection() -> None:
    """
    Test the database connection at startup / seed time and print a clear
    status message (or a readable error if .env / network / auth fails).
    """
    safe_url = engine.url.render_as_string(hide_password=True)
    source = ".env DATABASE_URL" if os.getenv("DATABASE_URL") else "default SQLite fallback"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"[DB] Connected successfully using {source}: {safe_url}")
    except SQLAlchemyError as exc:
        orig = getattr(exc, "orig", exc)
        print(f"[DB ERROR] Connection failed using {source}: {safe_url}")
        print(f"[DB ERROR] Reason: {orig}")
        raise SystemExit(1) from exc

# SessionLocal = a factory that creates one database session per request.
# A session is like one "conversation" with the database:
# query -> change -> commit (save) or rollback (undo).
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Parent class for all ORM models (tables). See models.py."""


def get_db():
    """
    Dependency that gives each request its own database session
    and always closes it afterwards, even if an error occurs.

    Used like:  def endpoint(db: Session = Depends(get_db))
    Express equivalent: attaching a DB connection in middleware,
    but explicit and per-endpoint.
    """
    db = SessionLocal()
    try:
        yield db  # <-- endpoint runs here, using this session
    finally:
        db.close()
