import asyncio
import logging
import re

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    FSInputFile,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, ADMIN_CHAT_ID, RULES_FILE, DB_PATH, validate_config
import database as db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

USERNAME_RE = re.compile(r"^@[A-Za-z0-9_]{4,32}$")


# ---------- Состояния анкеты ----------
class Form(StatesGroup):
    mc_nick = State()
    tg_user = State()
    ds_nick = State()
    reason = State()
    age = State()
    call_name = State()
    gameplay = State()


QUESTIONS = {
    "mc_nick":   "1️⃣ <b>Ник в Minecraft</b>\nНапиши свой точный игровой ник:",
    "tg_user":   "2️⃣ <b>Юз в Telegram</b>\nФормат: <code>@username</code>",
    "ds_nick":   "3️⃣ <b>Ник в Discord</b> (если есть)\nЕсли нет — напиши «нет»:",
    "reason":    "4️⃣ <b>Почему вы хотите играть на нашем сервере?</b>\n<i>(минимум 50 символов)</i>",
    "age":       "5️⃣ <b>Сколько вам лет?</b>\nТолько число, минимум 10:",
    "call_name": "6️⃣ <b>Как к вам обращаться?</b>\nНик или имя:",
    "gameplay":  "7️⃣ <b>Какой у вас тип геймплея?</b>\n"
                 "Пве, пвп, билдерство и т.д.\n\n"
                 "⚠️ Напоминаем: <i>у нас PvP только по взаимному согласию.</i>",
}

ORDER = ["mc_nick", "tg_user", "ds_nick", "reason", "age", "call_name", "gameplay"]

LABELS = {
    "mc_nick":   "Ник в Minecraft",
    "tg_user":   "Юз в Telegram",
    "ds_nick":   "Ник в Discord",
    "reason":    "Почему хочет играть",
    "age":       "Возраст",
    "call_name": "Как обращаться",
    "gameplay":  "Тип геймплея",
}


# ---------- /start ----------
@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Подать заявку", callback_data="start_apply")]
    ])

    await message.answer(
        "👋 Привет! Это бот для подачи заявок на вайтлист сервера <b>Netherfur</b>.\n\n"
        "Нажми на кнопку ниже, чтобы ознакомиться с правилами и заполнить анкету 👇",
        reply_markup=kb
    )


# ---------- /apply (альтернатива кнопке) ----------
@dp.message(Command("apply"))
async def cmd_apply(message: Message, state: FSMContext):
    await start_form(message, state)


# ---------- Обработка нажатия на кнопку ----------
@dp.callback_query(F.data == "start_apply")
async def on_start_apply(call: CallbackQuery, state: FSMContext):
    await start_form(call.message, state)
    await call.answer()


# ---------- Логика старта анкеты ----------
async def start_form(message: Message, state: FSMContext):
    await state.clear()

    # Антиспам: 1 заявка в 24 часа
    if await db.has_recent_application(message.from_user.id, hours=24):
        await message.answer(
            "⏳ <b>Вы уже отправляли заявку за последние 24 часа.</b>\n\n"
            "Пожалуйста, дождитесь ответа администрации. "
            "Если заявка была отклонена — можно попробовать снова через сутки."
        )
        return

    # Отправляем правила файлом
    if RULES_FILE.exists():
        await message.answer_document(
            FSInputFile(RULES_FILE, filename="Правила_Netherfur.txt"),
            caption=(
                "📜 <b>Правила Minecraft-сервера Netherfur</b>\n\n"
                "Прочитай внимательно. Отправка заявки = согласие с правилами.\n\n"
                "Начинаем анкету 👇\n"
                "<i>Отменить анкету — /cancel</i>"
            ),
        )
    else:
        await message.answer(
            "⚠️ Файл с правилами не найден. Продолжаем анкету 👇"
        )

    await state.set_state(Form.mc_nick)
    await message.answer(QUESTIONS["mc_nick"])


# ---------- /cancel ----------
@dp.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Ты сейчас не заполняешь анкету.")
        return
    await state.clear()
    await message.answer("❌ Анкета отменена. Чтобы начать заново — напиши /apply")


# ---------- Хелпер: спросить следующий вопрос ----------
async def ask_next(message: Message, state: FSMContext, key: str):
    data = await state.get_data()
    data[key] = message.text.strip()
    await state.update_data(data)

    idx = ORDER.index(key)
    if idx + 1 < len(ORDER):
        nxt = ORDER[idx + 1]
        await state.set_state(getattr(Form, nxt))
        await message.answer(QUESTIONS[nxt])
    else:
        await finish_form(message, state, data)


# ---------- Валидация по шагам ----------
@dp.message(Form.mc_nick)
async def s1(message: Message, state: FSMContext):
    nick = message.text.strip()
    if not (3 <= len(nick) <= 16):
        await message.answer("⚠️ Ник в Minecraft — от 3 до 16 символов. Повтори:")
        return
    await ask_next(message, state, "mc_nick")


@dp.message(Form.tg_user)
async def s2(message: Message, state: FSMContext):
    tg = message.text.strip()
    if not USERNAME_RE.match(tg):
        await message.answer(
            "⚠️ Юз должен быть в формате <code>@username</code> "
            "(4–32 символа, буквы/цифры/_). Повтори:"
        )
        return
    await ask_next(message, state, "tg_user")


@dp.message(Form.ds_nick)
async def s3(message: Message, state: FSMContext):
    await ask_next(message, state, "ds_nick")


@dp.message(Form.reason)
async def s4(message: Message, state: FSMContext):
    text = message.text.strip()
    # Изменено с 10 на 50 символов
    if len(text) < 50:
        await message.answer(
            "⚠️ Расскажи чуть подробнее (минимум 50 символов). Повтори:"
        )
        return
    await ask_next(message, state, "reason")


@dp.message(Form.age)
async def s5(message: Message, state: FSMContext):
    raw = message.text.strip()
    if not raw.isdigit():
        await message.answer("⚠️ Возраст — только число. Повтори:")
        return
    age = int(raw)
    if age < 10 or age > 99:
        await message.answer("⚠️ Возраст должен быть от 10 до 99. Повтори:")
        return
    await ask_next(message, state, "age")


@dp.message(Form.call_name)
async def s6(message: Message, state: FSMContext):
    if not message.text.strip():
        await message.answer("⚠️ Напиши, как к тебе обращаться:")
        return
    await ask_next(message, state, "call_name")


@dp.message(Form.gameplay)
async def s7(message: Message, state: FSMContext):
    await ask_next(message, state, "gameplay")


# ---------- Финал анкеты ----------
def build_admin_text(app: dict, app_id: int) -> str:
    return (
        f"📥 <b>Новая заявка №{app_id}</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>От:</b> {app['full_name']} "
        f"(id: <code>{app['user_id']}</code>, @{app['username'] or '—'})\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"<b>{LABELS['mc_nick']}:</b> {app['mc_nick']}\n"
        f"<b>{LABELS['tg_user']}:</b> {app['tg_user']}\n"
        f"<b>{LABELS['ds_nick']}:</b> {app['ds_nick']}\n"
        f"<b>{LABELS['reason']}:</b> {app['reason']}\n"
        f"<b>{LABELS['age']}:</b> {app['age']}\n"
        f"<b>{LABELS['call_name']}:</b> {app['call_name']}\n"
        f"<b>{LABELS['gameplay']}:</b> {app['gameplay']}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "📊 <b>Статус:</b> ⏳ На рассмотрении"
    )


def admin_kb(app_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Принять", callback_data=f"accept:{app_id}"),
        InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject:{app_id}"),
    ]])


async def finish_form(message: Message, state: FSMContext, data: dict):
    await state.clear()

    user = message.from_user
    payload = {
        "user_id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "mc_nick": data["mc_nick"],
        "tg_user": data["tg_user"],
        "ds_nick": data["ds_nick"],
        "reason": data["reason"],
        "age": int(data["age"]),
        "call_name": data["call_name"],
        "gameplay": data["gameplay"],
    }

    app_id = await db.create_application(payload)
    payload["id"] = app_id

    try:
        msg = await bot.send_message(
            ADMIN_CHAT_ID,
            build_admin_text(payload, app_id),
            reply_markup=admin_kb(app_id),
        )
        await db.set_admin_msg_id(app_id, msg.message_id)
    except Exception:
        logging.exception("Не удалось отправить заявку админу")

    await message.answer(
        f"✅ <b>Заявка №{app_id} отправлена на рассмотрение!</b>\n\n"
        "Мы свяжемся с вами после проверки. Спасибо, что выбрали Netherfur 💜"
    )


# ---------- Кнопки «Принять / Отклонить» ----------
@dp.callback_query(F.data.startswith("accept:") | F.data.startswith("reject:"))
async def on_review(call: CallbackQuery):
    action, raw_id = call.data.split(":", 1)
    app_id = int(raw_id)

    app = await db.get_application(app_id)
    if not app:
        await call.answer("Заявка не найдена", show_alert=True)
        return
    if app["status"] != "pending":
        await call.answer(f"Заявка уже обработана: {app['status']}", show_alert=True)
        return

    new_status = "accepted" if action == "accept" else "rejected"
    await db.set_status(app_id, new_status)

    # Обновляем сообщение у админа (автопометка статуса + снятие кнопок)
    stamp = (
        "✅ <b>Статус:</b> <b>ПРИНЯТА</b>"
        if new_status == "accepted"
        else "❌ <b>Статус:</b> <b>ОТКЛОНЕНА</b>"
    )
    reviewed_by = call.from_user.full_name
    new_text = build_admin_text(app, app_id).replace(
        "📊 <b>Статус:</b> ⏳ На рассмотрении",
        f"{stamp}\n🕓 <b>Обработал:</b> {reviewed_by}",
    )

    try:
        await call.message.edit_text(new_text)  # кнопки исчезают
    except Exception:
        logging.exception("Не удалось обновить сообщение админа")

    # Уведомляем игрока
    try:
        if new_status == "accepted":
            await bot.send_message(
                app["user_id"],
                f"🎉 <b>Ваша заявка №{app_id} одобрена!</b>\n\n"
                f"Добро пожаловать на <b>Netherfur</b>, {app['call_name']}! 💜\n"
                # Изменённая строка:
                f"Скоро вы будете добавлены в вайтлист!\n"
                "Приятной игры!",
            )
        else:
            await bot.send_message(
                app["user_id"],
                f"😔 <b>Заявка №{app_id} отклонена.</b>\n\n"
                "Ты можешь попробовать снова через 24 часа, "
                "уделив больше внимания ответу «Почему вы хотите играть».",
            )
    except Exception:
        logging.exception("Не удалось уведомить игрока %s", app["user_id"])

    await call.answer("Готово ✅")


# ---------- Запуск ----------
async def main():
    validate_config()

    await db.init_db()
    logging.info("✅ Бот запущен. БД: %s", DB_PATH)
    logging.info("📥 Заявки идут в чат: %s", ADMIN_CHAT_ID)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
