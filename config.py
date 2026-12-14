import os
from pathlib import Path

# Пытаемся загрузить .env только если он есть (для локальной разработки).
try:
    from dotenv import load_dotenv
    _env_file = Path(__file__).parent / ".env"
    if _env_file.exists():
        load_dotenv(_env_file)
except ImportError:
    pass

# Умный поиск переменных: ищет и ADMIN_CHAT_ID, и admin_chat_id, и с пробелами
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip() or os.getenv("bot_token", "").strip()
ADMIN_CHAT_ID_RAW = (
    os.getenv("ADMIN_CHAT_ID", "").strip() or 
    os.getenv("admin_chat_id", "").strip() or
    os.getenv("CHAT_ID", "").strip()
)

# ==========================================
# ВНИМАНИЕ: Если Bothost так и не передаст ID,
# раскомментируй строку ниже и впиши свой ID вручную!
# ADMIN_CHAT_ID_RAW = "5387760755" 
# ==========================================

BASE_DIR = Path(__file__).parent
RULES_FILE = BASE_DIR / "rules.txt"

# Путь к БД
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "applications.db")))


def validate_config():
    """Проверка обязательных настроек при старте."""
    errors = []
    if not BOT_TOKEN:
        errors.append("BOT_TOKEN не задан в переменных окружения")
    if not ADMIN_CHAT_ID_RAW:
        errors.append("ADMIN_CHAT_ID не задан в переменных окружения")
    if not RULES_FILE.exists():
        errors.append(f"Файл правил не найден: {RULES_FILE}")
    if errors:
        raise RuntimeError("Ошибки конфигурации:\n  - " + "\n  - ".join(errors))


ADMIN_CHAT_ID = int(ADMIN_CHAT_ID_RAW) if ADMIN_CHAT_ID_RAW.isdigit() or (ADMIN_CHAT_ID_RAW.startswith("-") and ADMIN_CHAT_ID_RAW[1:].isdigit()) else 0
