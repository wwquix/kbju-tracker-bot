import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "data/kbju.db"))
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = BASE_DIR / DATABASE_PATH

APP_TIMEZONE = os.getenv("APP_TIMEZONE", "Europe/Minsk")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()


def _parse_allowed_telegram_user_ids(raw_value):
    return {
        item.strip()
        for item in raw_value.split(",")
        if item.strip()
    }


ALLOWED_TELEGRAM_USER_IDS = _parse_allowed_telegram_user_ids(
    os.getenv("ALLOWED_TELEGRAM_USER_IDS", "")
)
