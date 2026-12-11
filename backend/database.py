"""
Central SQLAlchemy 2 database engine, metadata, and session management.
Supports environment-driven SQLite (development/testing) and PostgreSQL (target production).
"""
from typing import Optional
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session
from backend.config import get_database_url, normalize_database_url


class Base(DeclarativeBase):
    """SQLAlchemy 2 declarative base for all SiteSense ORM models."""


def is_sqlite_url(url: str) -> bool:
    return url.strip().lower().startswith("sqlite")


def create_configured_engine(database_url: Optional[str] = None) -> Engine:
    """Create a SQLAlchemy Engine configured for either SQLite or PostgreSQL."""
    resolved_url = normalize_database_url(database_url) if database_url else get_database_url()
    sqlite_mode = is_sqlite_url(resolved_url)

    engine_kwargs = {}
    if sqlite_mode:
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    else:
        engine_kwargs["pool_pre_ping"] = True

    eng = create_engine(resolved_url, **engine_kwargs)

    if sqlite_mode:
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return eng


DATABASE_URL: str = get_database_url()
engine: Engine = create_configured_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def configure_database(database_url: Optional[str] = None) -> Engine:
    """Reconfigure module-level engine and SessionLocal (useful for isolated test DBs)."""
    global DATABASE_URL, engine, SessionLocal
    DATABASE_URL = normalize_database_url(database_url) if database_url else get_database_url()
    engine.dispose()
    engine = create_configured_engine(DATABASE_URL)
    SessionLocal.configure(bind=engine)
    return engine


def create_tables(target_engine: Optional[Engine] = None):
    """
    Create all database tables on a fresh database.
    Skips partial `create_all` if the database already contains SiteSense or Alembic tables,
    so schema upgrades on populated databases are performed strictly via Alembic migrations.
    """
    from sqlalchemy import inspect
    import backend.models_db  # noqa: F401 - register all ORM models on Base.metadata

    eng = target_engine or engine
    existing_tables = set(inspect(eng).get_table_names())
    if "alembic_version" in existing_tables or "projects" in existing_tables:
        return
    Base.metadata.create_all(bind=eng)


def get_db():
    """FastAPI dependency: yields a DB session."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_session() -> Session:
    """Direct session creation (for use outside FastAPI request context)."""
    return SessionLocal()
