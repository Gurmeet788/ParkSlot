"""Application configuration loaded from environment variables."""

import os
from dotenv import load_dotenv

load_dotenv()


def _get_required_env(name: str) -> str:
    """Read a required environment variable or raise RuntimeError."""
    val = os.getenv(name, "").strip()
    if not val:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            f"Please set {name} in your environment or .env file."
        )
    return val


SUPABASE_URL: str = _get_required_env("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY: str = _get_required_env("SUPABASE_SERVICE_ROLE_KEY")
JWT_SECRET: str = _get_required_env("JWT_SECRET")
