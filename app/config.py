"""Settings come from environment variables (or a local .env file)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def load_env_file(path=BASE_DIR / ".env"):
    """Read KEY=VALUE lines from .env. Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def load_config(overrides=None):
    load_env_file()
    config = {
        "SECRET_KEY": os.environ.get("SECRET_KEY", ""),
        "DATABASE_PATH": os.environ.get("DATABASE_PATH", str(BASE_DIR / "data" / "app.db")),
        "TOKEN_EXPIRES_MINUTES": int(os.environ.get("TOKEN_EXPIRES_MINUTES", "60")),
        "MAX_CONTENT_LENGTH": 16 * 1024,  # reject request bodies over 16 KB
    }
    config.update(overrides or {})

    # There is deliberately no default secret: a known secret lets anyone forge tokens.
    if len(config["SECRET_KEY"]) < 32:
        raise RuntimeError(
            "SECRET_KEY is missing or shorter than 32 characters. "
            "Copy .env.example to .env and set it (see README.md)."
        )
    return config
