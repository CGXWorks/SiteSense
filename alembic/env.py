"""Alembic environment script wired to SiteSense SQLAlchemy 2 metadata and DATABASE_URL."""
import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

from backend.config import get_database_url, normalize_database_url
from backend.database import Base
import backend.models_db  # noqa: F401 - register all ORM models on Base.metadata

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def resolve_alembic_url() -> str:
    """Resolve DB URL from explicit Alembic config override, env var, or central config."""
    configured = config.get_main_option("sqlalchemy.url")
    if configured and configured.strip() and configured.strip() != "sqlite:///./sitesense.db":
        return normalize_database_url(configured)

    env_url = os.environ.get("DATABASE_URL")
    if env_url and env_url.strip():
        return normalize_database_url(env_url)

    return get_database_url()


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = resolve_alembic_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=url.lower().startswith("sqlite"),
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    url = resolve_alembic_url()
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = url

    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=url.lower().startswith("sqlite"),
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
