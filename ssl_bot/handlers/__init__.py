from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware, Dispatcher
from aiogram.types import Message, TelegramObject

from handlers.analytics import router as analytics_router
from handlers.settings import router as settings_router
from handlers.sites import router as sites_router
from handlers.start import router as start_router

MENU_BUTTONS = {
    "➕ Додати сайт",
    "🌐 Мої сайти",
    "📊 Статистика",
    "📜 Історія",
    "⚙️ Налаштування",
    "ℹ️ Про бота",
}


class ResetStateOnCommandMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.text:
            text = event.text.strip()
            if text in MENU_BUTTONS or (text.startswith("/") and not text.startswith("/cancel")):
                state = data.get("state")
                if state is not None:
                    await state.clear()
                data["raw_state"] = None
        return await handler(event, data)


def register_routers(dp: Dispatcher) -> None:
    dp.message.outer_middleware(ResetStateOnCommandMiddleware())
    dp.include_routers(
        start_router,
        sites_router,
        analytics_router,
        settings_router,
    )