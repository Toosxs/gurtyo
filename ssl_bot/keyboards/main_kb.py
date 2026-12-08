from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Додати сайт"), KeyboardButton(text="🌐 Мої сайти")],
            [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📜 Історія")],
            [KeyboardButton(text="⚙️ Налаштування"), KeyboardButton(text="ℹ️ Про бота")],
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Обери дію з меню...",
    )


def site_actions_kb(site_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔍 Перевірити зараз", callback_data=f"check:{site_id}"),
                InlineKeyboardButton(text="🗑 Видалити", callback_data=f"delete:{site_id}"),
            ]
        ]
    )


def settings_kb(current_warn: int, current_interval: int) -> InlineKeyboardMarkup:
    warn_buttons = [
        InlineKeyboardButton(
            text=f"{'✅ ' if current_warn == d else ''}{d} дн.",
            callback_data=f"set_warn:{d}",
        )
        for d in (7, 14, 30)
    ]
    interval_buttons = [
        InlineKeyboardButton(
            text=f"{'✅ ' if current_interval == m else ''}{m} хв.",
            callback_data=f"set_interval:{m}",
        )
        for m in (15, 60, 360)
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            warn_buttons,
            interval_buttons,
        ]
    )