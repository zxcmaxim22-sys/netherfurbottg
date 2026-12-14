# Netherfur Whitelist Bot

Telegram-бот для приёма заявок на вайтлист Minecraft-сервера **Netherfur**.

## Функционал
- Отправка правил сервера файлом при `/start`
- Пошаговая анкета (7 вопросов) с валидацией
- Inline-кнопки «Принять / Отклонить» для админа
- Уведомление игроку о решении
- SQLite-база заявок
- Антиспам: 1 заявка в 24 часа с одного Telegram ID

## Переменные окружения (Bothost)

| Переменная | Обязательна | Пример | Описание |
|---|---|---|---|
| `BOT_TOKEN` | ✅ | `123456:AA...` | Токен от @BotFather |
| `ADMIN_CHAT_ID` | ✅ | `123456789` или `-1001234567890` | Куда приходят заявки |
| `DB_PATH` | ❌ | `/data/applications.db` | Путь к SQLite (по умолчанию рядом с ботом) |

## Деплой на Bothost

1. Залить код в GitHub (без `.env` и `applications.db`).
2. В Bothost: **Создать бота → Telegram**.
3. Указать Git URL и ветку (`main`).
4. Главный файл: `bot.py`.
5. Добавить переменные `BOT_TOKEN` и `ADMIN_CHAT_ID`.
6. Запустить. Логи — в панели Bothost.

## Локальный запуск

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env       # заполнить BOT_TOKEN и ADMIN_CHAT_ID
python bot.py
