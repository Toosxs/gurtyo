from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

import database as db
from keyboards.main_kb import settings_kb

router = Router(name="settings_router")


def _settings_text(warn_days: int, interval: int) -> str:
    return (
        "⚙️ <b>Налаштування моніторингу</b>\n\n"
        f"• Попереджати за: <b>{warn_days} дн.</b> до кінця SSL\n"
        f"• Інтервал фонової перевірки: <b>кожні {interval} хв.</b>\n\n"
        "Верхній ряд кнопок змінює поріг SSL, нижній — інтервал перевірки:"
    )


@router.message(Command("settings"))
@router.message(F.text == "⚙️ Налаштування")
async def cmd_settings(message: Message) -> None:
    cfg = await db.get_settings(message.from_user.id)
    await message.answer(
        _settings_text(cfg["warn_days"], cfg["check_interval"]),
        reply_markup=settings_kb(cfg["warn_days"], cfg["check_interval"]),
    )


@router.callback_query(F.data.startswith(("set_warn:", "set_interval:")))
async def cb_update_settings(callback: CallbackQuery) -> None:
    action, raw_val = callback.data.split(":")
    value = int(raw_val)
    field = "warn_days" if action == "set_warn" else "check_interval"

    await db.update_setting(callback.from_user.id, field, value)
    cfg = await db.get_settings(callback.from_user.id)

    try:
        await callback.message.edit_text(
            _settings_text(cfg["warn_days"], cfg["check_interval"]),
            reply_markup=settings_kb(cfg["warn_days"], cfg["check_interval"]),
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise

    await callback.answer("Налаштування збережено")