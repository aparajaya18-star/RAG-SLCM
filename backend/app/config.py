import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR)))
DATA_DIR.mkdir(parents=True, exist_ok=True)

APP_PASSWORD = os.getenv("APP_PASSWORD", "")

def parse_users(raw: str) -> dict[str, str]:
    users = {}
    for entry in raw.split(","):
        name, _, key = entry.partition(":")
        name, key = name.strip().lower(), key.strip()
        if name and key:
            users[key] = name
    return users

USERS = parse_users(os.getenv("APP_USERS", ""))
if APP_PASSWORD and not USERS:
    USERS = {APP_PASSWORD: "owner"}

DEFAULT_OWNER = next(iter(USERS.values()), "local")

AUTH_DISABLED = os.getenv("AUTH_DISABLED") == "1"
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "50"))
WARN_AT = int(os.getenv("WARN_AT", "45"))
GUEST_LIMIT = int(os.getenv("GUEST_LIMIT", "10"))
GUEST_HOURS = int(os.getenv("GUEST_HOURS", "12"))
TOKEN_DAYS = int(os.getenv("TOKEN_DAYS", "30"))
MAX_DOCS = int(os.getenv("MAX_DOCS", "30"))
GUEST_DOCS = int(os.getenv("GUEST_DOCS", "3"))
