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

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Load variables from the .env file into os.environ (like dotenv in Node).
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ecommerce.db")

# SQLite needs this extra argument because FastAPI uses multiple threads.
# MySQL does not need it, so we only add it for SQLite.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

# Engine = the connection pool to the database. Created once, reused.
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)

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
