import asyncio
import logging
from aiogram.types import BotCommand, BotCommandScopeDefault
from datetime import datetime, timedelta, timezone

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

import database as db
from config import BOT_TOKEN
from handlers import register_routers
from services.checker import check_site, format_check_report


async def background_monitor(bot: Bot) -> None:
    """Фоновий цикл, який періодично перевіряє сайти та надсилає алерти."""
    while True:
        try:
            sites = await db.get_all_sites_with_settings()
            now = datetime.now(timezone.utc)

            for site in sites:
                last_checked = site["last_checked"]
                if not last_checked:
                    continue

                last_dt = datetime.fromisoformat(last_checked)
                if now - last_dt < timedelta(minutes=site["check_interval"]):
                    continue

                result = await check_site(site["domain"], warn_days=site["warn_days"])
                old_status = site["last_status"]

                await db.update_site_result(
                    site_id=site["id"],
                    user_id=site["user_id"],
                    domain=site["domain"],
                    status=result.status,
                    days_left=result.days_left,
                    https_redirect=result.https_redirect,
                    details=result.summary,
                )

                # Сповіщаємо, якщо з'явилася нова проблема або статус погіршився
                if result.status in ("warning", "error") and result.status != old_status:
                    await bot.send_message(
                        chat_id=site["user_id"],
                        text=f"🚨 <b>Сповіщення моніторингу</b>\n\n{format_check_report(result)}",
                    )
        except Exception as e:
            logging.exception("Помилка у фоновому моніторингу: %s", e)

        await asyncio.sleep(60)



async def set_bot_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Головне меню"),
        BotCommand(command="add", description="Додати сайт для моніторингу"),
        BotCommand(command="sites", description="Список сайтів"),
        BotCommand(command="stats", description="Статистика моніторингу"),
        BotCommand(command="history", description="Історія подій"),
        BotCommand(command="settings", description="Налаштування перевірок"),
        BotCommand(command="cancel", description="Скасувати поточну дію"),
        BotCommand(command="about", description="Про бота та автора"),
        BotCommand(command="stop", description="Зупинити моніторинг"),
    ]
    await bot.set_my_commands(commands, scope=BotCommandScopeDefault())


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    await db.init_db()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    register_routers(dp)

    monitor_task = asyncio.create_task(background_monitor(bot))
    try:
        await set_bot_commands(bot)
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        monitor_task.cancel()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())