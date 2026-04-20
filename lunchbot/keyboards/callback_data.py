"""Typed callback data used across inline keyboards."""
from __future__ import annotations

from aiogram.filters.callback_data import CallbackData


class RestaurantCD(CallbackData, prefix="restaurant"):
    action: str  # select | manage | delete | new | back
    id: int = 0


class MenuCD(CallbackData, prefix="menu"):
    action: str  # add | edit | delete | toggle | back
    item_id: int = 0
    restaurant_id: int = 0


class MemberCD(CallbackData, prefix="member"):
    action: str  # toggle | done
    user_id: int = 0


class OrderCD(CallbackData, prefix="order"):
    action: str  # item | done
    menu_item_id: int = 0


class ServiceCD(CallbackData, prefix="service"):
    kind: str  # percent | fixed | none


class PaymentCD(CallbackData, prefix="payment"):
    action: str  # confirm | decline
    session_id: int
    payer_id: int = 0


class ProfileCD(CallbackData, prefix="profile"):
    action: str  # click | payme


class StatsCD(CallbackData, prefix="stats"):
    period: str  # today | week | month
