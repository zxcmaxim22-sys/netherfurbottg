import os
from pathlib import Path

# Пытаемся загрузить .env только если он есть (для локальной разработки).
# На Bothost .env нет — переменные приходят из окружения.
try:
    from dotenv import load_dotenv
    _env_file = Path(__file__).parent / ".env"
    if _env_file.exists():
        load_dotenv(_env_file)
except ImportError:
    pass  # python-dotenv не установлен — работаем только с окружением

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID_RAW = os.getenv("ADMIN_CHAT_ID", "").strip()

BASE_DIR = Path(__file__).parent
RULES_FILE = BASE_DIR / "rules.txt"

# Путь к БД: на Bothost можно указать /data/applications.db (persistent volume),
# локально — просто файл рядом с ботом.
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "applications.db")))


def validate_config():
    """Проверка обязательных настроек при старте."""
    errors = []
    if not BOT_TOKEN:
        errors.append("BOT_TOKEN не задан в переменных окружения")
    if not ADMIN_CHAT_ID_RAW:
        errors.append("ADMIN_CHAT_ID не задан в переменных окружения")
    else:
        try:
            int(ADMIN_CHAT_ID_RAW)
        except ValueError:
            errors.append("ADMIN_CHAT_ID должен быть числом (например, 123456789 или -1001234567890)")
    if not RULES_FILE.exists():
        errors.append(f"Файл правил не найден: {RULES_FILE}")
    if errors:
        raise RuntimeError("Ошибки конфигурации:\n  - " + "\n  - ".join(errors))


ADMIN_CHAT_ID = int(ADMIN_CHAT_ID_RAW) if ADMIN_CHAT_ID_RAW.isdigit() or (ADMIN_CHAT_ID_RAW.startswith("-") and ADMIN_CHAT_ID_RAW[1:].isdigit()) else 0
