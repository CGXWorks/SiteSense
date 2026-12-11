"""
Central configuration loader for SiteSense database, auth, security, and environment settings.
Uses environment variables (with optional .env file loading) and eliminates hardcoded paths or secrets.
"""
import logging
import os
import secrets
from pathlib import Path
from typing import Dict, List, Optional

BASE_DIR: Path = Path(__file__).resolve().parent.parent
logger = logging.getLogger("sitesense.config")

# Runtime-only fallback secret generated per process in non-production dev mode when env is unset.
_EPHEMERAL_DEV_JWT_SECRET: Optional[str] = None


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


def get_environment() -> str:
    """Return deployment environment mode ('development' or 'production')."""
    return get_setting("ENVIRONMENT", "development").lower()


def get_jwt_secret_key() -> str:
    """
    Resolve JWT signing secret from environment / .env (`JWT_SECRET_KEY` or `SITESENSE_JWT_SECRET`).
    Never embeds a hardcoded secret fallback. In production, missing or placeholder secrets raise RuntimeError.
    In local development only, generates an ephemeral per-process CSPRNG secret if unset.
    """
    global _EPHEMERAL_DEV_JWT_SECRET
    secret = get_setting("JWT_SECRET_KEY", "") or get_setting("SITESENSE_JWT_SECRET", "")
    is_placeholder = secret.startswith("CHANGE_ME")

    if secret and not is_placeholder and len(secret) >= 32:
        return secret

    if get_environment() == "production" or get_setting("REQUIRE_JWT_SECRET", "false").lower() == "true":
        raise RuntimeError(
            "JWT_SECRET_KEY must be set to a random string of at least 32 characters in production."
        )

    if secret and not is_placeholder and len(secret) < 32:
        raise RuntimeError("JWT_SECRET_KEY must be at least 32 characters long.")

    if _EPHEMERAL_DEV_JWT_SECRET is None:
        _EPHEMERAL_DEV_JWT_SECRET = secrets.token_urlsafe(48)
        logger.warning(
            "JWT_SECRET_KEY is not configured; generated an ephemeral development secret for this process."
        )
    return _EPHEMERAL_DEV_JWT_SECRET


def get_jwt_algorithm() -> str:
    return get_setting("JWT_ALGORITHM", "HS256")


def get_jwt_expire_minutes() -> int:
    raw = get_setting("JWT_EXPIRE_MINUTES", "60")
    try:
        minutes = int(raw)
        return max(1, minutes)
    except ValueError:
        return 60


def get_jwt_issuer() -> str:
    return get_setting("JWT_ISSUER", "sitesense-api")


def get_jwt_audience() -> str:
    return get_setting("JWT_AUDIENCE", "sitesense-web")


def get_auth_cookie_name() -> str:
    return get_setting("AUTH_COOKIE_NAME", "sitesense_access_token")


def get_csrf_cookie_name() -> str:
    return get_setting("CSRF_COOKIE_NAME", "sitesense_csrf_token")


def get_cookie_secure() -> bool:
    default_secure = "true" if get_environment() == "production" else "false"
    return get_setting("COOKIE_SECURE", default_secure).lower() == "true"


def get_cookie_samesite() -> str:
    val = get_setting("COOKIE_SAMESITE", "lax").lower()
    return val if val in {"lax", "strict", "none"} else "lax"


def get_cors_allowed_origins() -> List[str]:
    raw = get_setting("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    origins = [origin.strip() for origin in raw.split(",") if origin.strip() and origin.strip() != "*"]
    return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]
