import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0"))

BASE_DIR = Path(__file__).parent
RULES_FILE = BASE_DIR / "rules.txt"
DB_PATH = BASE_DIR / "applications.db"

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не задан в .env")
if not ADMIN_CHAT_ID:
    raise RuntimeError("ADMIN_CHAT_ID не задан в .env")
