import os
from pathlib import Path
from dotenv import load_dotenv

# Explicitly locate and load the .env file from backend root
BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)
else:
    load_dotenv()  # Fallback to system environment


class Settings:
    """Application settings and secret manager."""

    @property
    def openweather_api_key(self) -> str:
        """
        Safely retrieves the OpenWeatherMap API key.
        Raises ValueError if the key is missing or unconfigured placeholder.
        """
        api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
        if not api_key or api_key in ("your_api_key_here", "your_openweather_api_key_here"):
            raise ValueError(
                "OPENWEATHER_API_KEY is not configured. "
                "Please set a valid API key in backend/.env"
            )
        return api_key

    def is_api_key_configured(self) -> bool:
        """Check if a valid API key is present without raising an exception."""
        api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
        return bool(api_key and api_key not in ("your_api_key_here", "your_openweather_api_key_here"))

    PLACEHOLDER_PASSWORDS = (
        "your_postgresql_password",
        "YOUR_PASSWORD",
        "your_password",
        "YOUR_POSTGRESQL_PASSWORD",
        "<password>",
        "YOUR_POSTGRES_PASSWORD",
    )

    @property
    def database_url(self) -> str:
        """
        Safely retrieves the PostgreSQL DATABASE_URL from environment.
        Normalizes standard cloud postgres URLs (e.g. Render, Supabase, Neon)
        to the postgresql+psycopg driver scheme.
        Raises ValueError if not configured or still set to a placeholder value.
        Never hardcodes credentials — reads from environment only.
        """
        url = os.getenv("DATABASE_URL", "").strip()
        if not url or any(p in url for p in self.PLACEHOLDER_PASSWORDS):
            raise ValueError(
                "DATABASE_URL is not configured. "
                "Please set a valid connection string in backend/.env"
            )
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://") and not url.startswith("postgresql+"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    def is_database_configured(self) -> bool:
        """Check if DATABASE_URL is present and not a placeholder, without raising."""
        url = os.getenv("DATABASE_URL", "").strip()
        return bool(url and not any(p in url for p in self.PLACEHOLDER_PASSWORDS))

    def get_safe_database_info(self) -> str:
        """
        Returns a safe, password-free description of the database host for logging.
        Never exposes the password or full connection string.
        """
        url = os.getenv("DATABASE_URL", "").strip()
        if not url:
            return "DATABASE_URL not set"
        # Extract only host:port/dbname — mask credentials
        try:
            # Strip the driver prefix (e.g. postgresql+psycopg://)
            after_scheme = url.split("://", 1)[-1]
            # Remove user:password@ if present
            if "@" in after_scheme:
                host_part = after_scheme.split("@", 1)[1]
            else:
                host_part = after_scheme
            return f"postgresql://{host_part}"
        except Exception:
            return "postgresql://<host>/<database>"

    @property
    def scheduler_enabled(self) -> bool:
        """
        Check if the background scheduler is enabled.
        Disabled by default (False) to prevent unexpected automatic API calls or DB writes.
        """
        val = os.getenv("AEROSENSE_SCHEDULER_ENABLED", "false").strip().lower()
        return val in ("true", "1", "yes")

    @property
    def scheduler_interval_minutes(self) -> int:
        """
        Retrieve and validate the background collection interval in minutes.
        Default: 30 minutes. Must be an integer greater than 0.
        Raises ValueError for invalid, 0, or negative interval values.
        """
        val_str = os.getenv("AEROSENSE_COLLECTION_INTERVAL_MINUTES", "30").strip()
        try:
            interval = int(val_str)
        except ValueError:
            raise ValueError(
                f"AEROSENSE_COLLECTION_INTERVAL_MINUTES must be an integer greater than 0, got '{val_str}'."
            )
        if interval <= 0:
            raise ValueError(
                f"AEROSENSE_COLLECTION_INTERVAL_MINUTES must be an integer greater than 0, got {interval}."
            )
        return interval

    @property
    def environment(self) -> str:
        """Application environment: 'development', 'staging', or 'production'."""
        return os.getenv("ENVIRONMENT", "development").strip().lower()

    @property
    def allowed_origins(self) -> list:
        """
        Configurable allowed CORS origins for production.
        Set AEROSENSE_ALLOWED_ORIGINS in .env as a comma-separated list of origins,
        e.g. 'http://localhost:5173,https://aerosense.mydomain.com'.
        Defaults to ['*'] if empty.
        """
        origins_str = os.getenv("AEROSENSE_ALLOWED_ORIGINS", "").strip()
        if not origins_str:
            return ["*"]
        return [origin.strip() for origin in origins_str.split(",") if origin.strip()]


settings = Settings()
