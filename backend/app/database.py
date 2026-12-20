from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import get_settings


def normalize_database_url(raw_url: str) -> str:
    """Normalize SQLite or Render postgres:// / postgresql:// URLs to SQLAlchemy + psycopg v3."""
    url = (raw_url or "").strip()
    if not url:
        return "sqlite:///./campus_connect.db"
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def is_sqlite_url(database_url: str) -> bool:
    return normalize_database_url(database_url).startswith("sqlite")


def create_engine_for_url(database_url: str):
    url = normalize_database_url(database_url)
    sqlite = url.startswith("sqlite")
    kwargs: dict = {"pool_pre_ping": True}
    if sqlite:
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        # Disable server-side prepared statements for Neon PgBouncer transaction pooling (-pooler)
        # and recycle connections every 5 minutes to align with Neon Free scale-to-zero suspend.
        kwargs["connect_args"] = {"prepare_threshold": None}
        kwargs["pool_size"] = 3
        kwargs["max_overflow"] = 5
        kwargs["pool_recycle"] = 300

    eng = create_engine(url, **kwargs)
    if sqlite:
        @event.listens_for(eng, "connect")
        def _enable_sqlite_fks(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return eng


settings = get_settings()
DATABASE_URL_NORMALIZED = normalize_database_url(settings.DATABASE_URL)
engine = create_engine_for_url(DATABASE_URL_NORMALIZED)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
