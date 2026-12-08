import html
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

import database as db
from keyboards.main_kb import main_menu_kb

router = Router(name="analytics_router")


@router.message(Command("stats"))
@router.message(F.text == "📊 Статистика")
async def cmd_stats(message: Message) -> None:
    stats = await db.get_stats(message.from_user.id)
    text = (
        "📊 <b>Статистика моніторингу</b>\n\n"
        f"• Усього сайтів: <b>{stats['total']}</b>\n"
        f"• ✅ Усе гаразд: <b>{stats['ok']}</b>\n"
        f"• ⚠️ Попередження (скоро спливає / без редиректу): <b>{stats['warning']}</b>\n"
        f"• ❌ Критичні помилки SSL: <b>{stats['error']}</b>\n"
        f"• 🔓 Без редиректу HTTP → HTTPS: <b>{stats['no_redirect']}</b>"
    )
    await message.answer(text, reply_markup=main_menu_kb())


@router.message(Command("history"))
@router.message(F.text == "📜 Історія")
async def cmd_history(message: Message) -> None:
    events = await db.get_history(message.from_user.id, limit=10)
    if not events:
        await message.answer(
            "Історія подій порожня. Додай сайт через /add",
            reply_markup=main_menu_kb(),
        )
        return

    icons = {"ok": "✅", "warning": "⚠️", "error": "❌"}
    lines = ["📜 <b>Останні 10 подій:</b>\n"]
    for ev in events:
        dt = datetime.fromisoformat(ev["created_at"]).strftime("%d.%m %H:%M")
        icon = icons.get(ev["status"], "ℹ️")
        lines.append(
            f"{icon} <code>{dt}</code> — <b>{html.escape(ev['domain'])}</b>\n"
            f"   {html.escape(ev['details'])}"
        )
    await message.answer("\n".join(lines), reply_markup=main_menu_kb())