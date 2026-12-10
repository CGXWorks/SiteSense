"""
Central configuration loader for SiteSense database and environment settings.
Uses environment variables (with optional .env file loading) and eliminates hardcoded paths.
"""
import os
from pathlib import Path
from typing import Dict

BASE_DIR: Path = Path(__file__).resolve().parent.parent


def _load_dotenv_file(env_path: Path) -> Dict[str, str]:
    """Read key=value pairs from a .env file without overriding existing process env vars."""
    loaded: Dict[str, str] = {}
    if not env_path.exists() or not env_path.is_file():
        return loaded

    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                val = val[1:-1]
            if key:
                loaded[key] = val
    except OSError:
        return loaded
    return loaded


def get_setting(name: str, default: str) -> str:
    """Resolve configuration setting from environment first, then .env, then default."""
    if name in os.environ and os.environ[name].strip():
        return os.environ[name].strip()
    dotenv_values = _load_dotenv_file(BASE_DIR / ".env")
    if name in dotenv_values and dotenv_values[name].strip():
        return dotenv_values[name].strip()
    return default


def normalize_database_url(url: str) -> str:
    """
    Normalize DATABASE_URL for SQLAlchemy 2 compatibility across SQLite and PostgreSQL.
    - Resolves relative SQLite paths (`sqlite:///./sitesense.db`) relative to BASE_DIR.
    - Maps generic `postgres://` or `postgresql://` URLs to `postgresql+psycopg://` when psycopg v3 is installed.
    """
    cleaned = url.strip()
    if cleaned.startswith("sqlite:///./"):
        rel = cleaned[len("sqlite:///./"):]
        return f"sqlite:///{(BASE_DIR / rel).resolve().as_posix()}"
    if cleaned.startswith("postgres://"):
        cleaned = "postgresql://" + cleaned[len("postgres://"):]
    if cleaned.startswith("postgresql://"):
        try:
            import psycopg  # noqa: F401
            return "postgresql+psycopg://" + cleaned[len("postgresql://"):]
        except ImportError:
            return cleaned
    return cleaned


def get_database_url() -> str:
    """Return the active SQLAlchemy database URL from environment or default local SQLite path."""
    default_sqlite = f"sqlite:///{(BASE_DIR / 'sitesense.db').resolve().as_posix()}"
    raw = get_setting("DATABASE_URL", default_sqlite)
    return normalize_database_url(raw)


def get_default_currency() -> str:
    """Return configured ISO 4217 default currency code."""
    return get_setting("DEFAULT_CURRENCY", "INR").upper()[:3]


def get_default_timezone() -> str:
    """Return configured IANA default project timezone."""
    return get_setting("DEFAULT_TIMEZONE", "Asia/Kolkata")
