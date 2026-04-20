"""Simple per-user throttling via Redis."""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from redis.asyncio import Redis


class ThrottleMiddleware(BaseMiddleware):
    def __init__(self, redis: Redis, rate: float = 0.3) -> None:
        self.redis = redis
        self.rate = rate

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = None
        if isinstance(event, (Message, CallbackQuery)):
            user = event.from_user
        if user is None:
            return await handler(event, data)

        key = f"throttle:{user.id}"
        was_set = await self.redis.set(key, "1", ex=1, nx=True, px=int(self.rate * 1000))
        if not was_set:
            if isinstance(event, CallbackQuery):
                await event.answer("Biroz sekinroq 🙂", show_alert=False)
            return None
        return await handler(event, data)
