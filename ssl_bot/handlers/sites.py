import html

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import database as db
from keyboards.main_kb import main_menu_kb, site_actions_kb
from services.checker import check_site, format_check_report, normalize_domain

router = Router(name="sites_router")


class AddSiteState(StatesGroup):
    waiting_for_domain = State()


@router.message(Command("add"))
@router.message(F.text == "➕ Додати сайт")
async def cmd_add(message: Message, state: FSMContext) -> None:
    await state.set_state(AddSiteState.waiting_for_domain)
    await message.answer(
        "Надішли домен або URL сайту для моніторингу (наприклад, <code>google.com</code>).\n"
        "Для скасування напиши /cancel",
        reply_markup=main_menu_kb(),
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    if await state.get_state() is not None:
        await state.clear()
        await message.answer("Дію скасовано.", reply_markup=main_menu_kb())


@router.message(AddSiteState.waiting_for_domain)
async def process_domain(message: Message, state: FSMContext) -> None:
    domain = normalize_domain(message.text or "")
    if not domain:
        await message.answer(
            "Некоректний домен. Спробуй ще раз, наприклад: <code>example.com</code>",
            reply_markup=main_menu_kb(),
        )
        return

    site_id = await db.add_site(message.from_user.id, domain)
    await state.clear()

    if site_id is None:
        await message.answer(
            f"Сайт <b>{html.escape(domain)}</b> уже є у твоєму списку.",
            reply_markup=main_menu_kb(),
        )
        return

    wait_msg = await message.answer(
        f"Додано <b>{html.escape(domain)}</b>. Виконую першу перевірку SSL/HTTPS..."
    )
    user_settings = await db.get_settings(message.from_user.id)
    result = await check_site(domain, warn_days=user_settings["warn_days"])

    await db.update_site_result(
        site_id=site_id,
        user_id=message.from_user.id,
        domain=domain,
        status=result.status,
        days_left=result.days_left,
        https_redirect=result.https_redirect,
        details=result.summary,
    )
    await wait_msg.edit_text(
        format_check_report(result),
        reply_markup=site_actions_kb(site_id),
    )


@router.message(Command("sites"))
@router.message(F.text == "🌐 Мої сайти")
async def cmd_sites(message: Message) -> None:
    sites = await db.get_user_sites(message.from_user.id)
    if not sites:
        await message.answer(
            "Список порожній. Додай перший сайт через /add",
            reply_markup=main_menu_kb(),
        )
        return

    icons = {"ok": "✅", "warning": "⚠️", "error": "❌", "pending": "⏳"}
    for site in sites:
        icon = icons.get(site["last_status"], "ℹ️")
        days = f"{site['days_left']} дн." if site["days_left"] is not None else "—"
        redirect = "Так" if site["https_redirect"] else "Ні"
        text = (
            f"{icon} <b>{html.escape(site['domain'])}</b>\n"
            f"До кінця SSL: <b>{days}</b> | Редирект HTTPS: <b>{redirect}</b>"
        )
        await message.answer(text, reply_markup=site_actions_kb(site["id"]))


@router.callback_query(F.data.startswith("check:"))
async def cb_check_site(callback: CallbackQuery) -> None:
    site_id = int(callback.data.split(":")[1])
    site = await db.get_site_by_id(site_id, callback.from_user.id)
    if not site:
        await callback.answer("Сайт не знайдено.", show_alert=True)
        return

    await callback.answer("Перевіряю сертифікат...")
    user_settings = await db.get_settings(callback.from_user.id)
    result = await check_site(site["domain"], warn_days=user_settings["warn_days"])

    await db.update_site_result(
        site_id=site["id"],
        user_id=callback.from_user.id,
        domain=site["domain"],
        status=result.status,
        days_left=result.days_left,
        https_redirect=result.https_redirect,
        details=result.summary,
    )
    try:
        await callback.message.edit_text(
            format_check_report(result),
            reply_markup=site_actions_kb(site["id"]),
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise


@router.callback_query(F.data.startswith("delete:"))
async def cb_delete_site(callback: CallbackQuery) -> None:
    site_id = int(callback.data.split(":")[1])
    deleted = await db.delete_site(site_id, callback.from_user.id)
    if deleted:
        await callback.message.edit_text("🗑 Сайт видалено з моніторингу.")
        await callback.answer("Видалено")
    else:
        await callback.answer("Сайт уже видалено.", show_alert=True)