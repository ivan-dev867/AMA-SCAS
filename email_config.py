import os
from pathlib import Path


def load_smtp_credentials():
    env_path = Path(__file__).with_name(".env")
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, separator, value = line.partition("=")
            if separator and key.strip() in {"SMTP_EMAIL", "SMTP_APP_PASSWORD", "SMTP_ADMIN_EMAIL"}:
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))

    email = os.getenv("SMTP_EMAIL")
    app_password = os.getenv("SMTP_APP_PASSWORD")
    if not email or not app_password:
        raise RuntimeError(
            f"Set SMTP_EMAIL and SMTP_APP_PASSWORD in {env_path} or the environment."
        )
    return email, app_password
