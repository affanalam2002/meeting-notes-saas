import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./data/meetings.db")

# SQLite needs this arg to allow multiple threads to touch the connection
# (FastAPI background tasks run in a thread pool).
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_session() -> Session:
    """FastAPI dependency — yields a session and closes it when done."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. Called once on startup."""
    # Import models so they're registered with Base.metadata
    from models import Meeting  # noqa: F401

    # Ensure the sqlite file's parent dir exists.
    if DATABASE_URL.startswith("sqlite:///"):
        path = DATABASE_URL.removeprefix("sqlite:///")
        parent = os.path.dirname(path) or "."
        os.makedirs(parent, exist_ok=True)

    Base.metadata.create_all(bind=engine)
