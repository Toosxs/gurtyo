from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardRemove

import database as db
from keyboards.main_kb import main_menu_kb

router = Router(name="start_router")


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await db.set_user_active(message.from_user.id, True)
    text = (
        "<b>SSL &amp; HTTPS Monitor Bot</b>\n\n"
        "Я стежу за SSL-сертифікатами, доступністю та безпекою твоїх сайтів:\n"
        "• /add — додати сайт для моніторингу\n"
        "• /sites — список сайтів та ручна перевірка\n"
        "• /stats — загальна статистика\n"
        "• /history — історія останніх перевірок\n"
        "• /settings — поріг сповіщень та інтервал\n"
        "• /about — про бота та використані технології\n"
        "• /stop — зупинити моніторинг і сповіщення"
    )
    await message.answer(text, reply_markup=main_menu_kb())


@router.message(Command("stop"))
async def cmd_stop(message: Message, state: FSMContext) -> None:
    await state.clear()
    await db.set_user_active(message.from_user.id, False)
    await message.answer(
        "⏹ <b>Моніторинг зупинено.</b>\n\n"
        "Фонові перевірки та сповіщення вимкнені, але твої сайти збережено.\n"
        "Щоб знову запустити бота, натисни /start.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(Command("about", "credits"))
@router.message(F.text == "ℹ️ Про бота")
async def cmd_about(message: Message) -> None:
    text = (
        "ℹ️ <b>Про бота</b>\n\n"
        "<b>Автор:</b> Toosxs\n"
        "<b>Призначення:</b> Лабораторна робота №8 — Telegram-бот для моніторингу та безпеки вебсайтів.\n\n"
        "<b>Що перевіряє бот:</b>\n"
        "• Валідність і термін дії SSL-сертифіката\n"
        "• Коректність редиректу HTTP → HTTPS\n"
        "• Статус-код сервера (2xx / 4xx / 5xx) та час відповіді\n"
        "• Наявність загроз (фішинг, malware) через Google Safe Browsing\n\n"
        "<b>Технології та бібліотеки:</b>\n"
        "• <code>Python 3</code> + <code>aiogram 3</code> (роутери, FSM, middleware)\n"
        "• <code>ssl</code> &amp; <code>socket</code> — перевірка TLS/SSL-сертифікатів\n"
        "• <code>aiohttp</code> — асинхронні HTTP/HTTPS та API-запити\n"
        "• <code>aiosqlite</code> (SQLite) — локальна база даних\n"
        "• <code>python-dotenv</code> — безпечне зберігання токенів у <code>.env</code>\n"
        "• <code>Google Safe Browsing API v4</code> — перевірка сайтів на загрози"
    )
    await message.answer(text, reply_markup=main_menu_kb())