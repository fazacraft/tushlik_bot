from __future__ import annotations

from typing import Iterable

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from ..utils.formatters import fmt_money
from .callback_data import (
    MemberCD,
    MenuCD,
    OrderCD,
    PaymentCD,
    ProfileCD,
    RestaurantCD,
    ServiceCD,
    StatsCD,
)


def restaurants_kb(restaurants: Iterable, *, with_new: bool = True) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for r in restaurants:
        kb.button(
            text=f"🏪 {r.name}",
            callback_data=RestaurantCD(action="select", id=r.id).pack(),
        )
    if with_new:
        kb.button(
            text="➕ Yangi restoran",
            callback_data=RestaurantCD(action="new").pack(),
        )
    kb.adjust(1)
    return kb.as_markup()


def restaurants_manage_kb(restaurants: Iterable) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for r in restaurants:
        kb.button(
            text=f"🏪 {r.name}",
            callback_data=RestaurantCD(action="manage", id=r.id).pack(),
        )
    kb.button(
        text="➕ Yangi restoran",
        callback_data=RestaurantCD(action="new").pack(),
    )
    kb.adjust(1)
    return kb.as_markup()


def restaurant_detail_kb(restaurant_id: int, menu_items: Iterable) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for m in menu_items:
        mark = "" if m.is_available else " (🚫)"
        kb.button(
            text=f"🍽 {m.name} — {fmt_money(m.price)}{mark}",
            callback_data=MenuCD(action="edit", item_id=m.id, restaurant_id=restaurant_id).pack(),
        )
    kb.button(
        text="➕ Taom qo'shish",
        callback_data=MenuCD(action="add", restaurant_id=restaurant_id).pack(),
    )
    kb.button(
        text="🗑 Restoranni o'chirish",
        callback_data=RestaurantCD(action="delete", id=restaurant_id).pack(),
    )
    kb.button(text="⬅️ Orqaga", callback_data=RestaurantCD(action="back").pack())
    kb.adjust(1)
    return kb.as_markup()


def menu_item_actions_kb(item_id: int, restaurant_id: int, available: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(
        text="💰 Narxni o'zgartir",
        callback_data=MenuCD(action="price", item_id=item_id, restaurant_id=restaurant_id).pack(),
    )
    kb.button(
        text="🚫 Mavjud emas" if available else "✅ Mavjud",
        callback_data=MenuCD(action="toggle", item_id=item_id, restaurant_id=restaurant_id).pack(),
    )
    kb.button(
        text="🗑 O'chirish",
        callback_data=MenuCD(action="delete", item_id=item_id, restaurant_id=restaurant_id).pack(),
    )
    kb.button(
        text="⬅️ Orqaga",
        callback_data=MenuCD(action="back", restaurant_id=restaurant_id).pack(),
    )
    kb.adjust(1)
    return kb.as_markup()


def members_pick_kb(
    members: Iterable, selected_user_ids: set[int]
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for m in members:
        mark = "✅" if m.user.id in selected_user_ids else "☐"
        name = m.user.full_name or m.user.username or "User"
        kb.button(
            text=f"{mark} {name}",
            callback_data=MemberCD(action="toggle", user_id=m.user.id).pack(),
        )
    kb.button(
        text="✔️ Tayyor",
        callback_data=MemberCD(action="done").pack(),
    )
    kb.adjust(1)
    return kb.as_markup()


def order_items_kb(
    menu_items: Iterable, chosen_counts: dict[int, int]
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for m in menu_items:
        c = chosen_counts.get(m.id, 0)
        suffix = f"  ×{c}" if c else ""
        kb.button(
            text=f"{m.name} — {fmt_money(m.price)}{suffix}",
            callback_data=OrderCD(action="item", menu_item_id=m.id).pack(),
        )
    kb.button(
        text="✔️ Tayyor",
        callback_data=OrderCD(action="done").pack(),
    )
    kb.adjust(1)
    return kb.as_markup()


def service_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📊 Foizda", callback_data=ServiceCD(kind="percent").pack())
    kb.button(text="💵 Aniq summa", callback_data=ServiceCD(kind="fixed").pack())
    kb.button(text="🚫 Yo'q", callback_data=ServiceCD(kind="none").pack())
    kb.adjust(3)
    return kb.as_markup()


def payment_confirm_kb(session_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(
        text="✅ Ha, men to'layman",
        callback_data=PaymentCD(action="confirm", session_id=session_id).pack(),
    )
    kb.adjust(1)
    return kb.as_markup()


def profile_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="💳 Click raqam", callback_data=ProfileCD(action="click").pack())
    kb.button(text="📱 Payme username", callback_data=ProfileCD(action="payme").pack())
    kb.adjust(1)
    return kb.as_markup()


def stats_period_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📅 Bugun", callback_data=StatsCD(period="today").pack())
    kb.button(text="📆 Hafta", callback_data=StatsCD(period="week").pack())
    kb.button(text="🗓 Oy", callback_data=StatsCD(period="month").pack())
    kb.adjust(3)
    return kb.as_markup()


def skip_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="O'tkazish ⏩", callback_data="skip")]]
    )


def cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="❌ Bekor", callback_data="cancel")]]
    )
