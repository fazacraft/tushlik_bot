"""LunchBot entry point."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import (
    BotCommand,
    BotCommandScopeAllGroupChats,
    BotCommandScopeAllPrivateChats,
)
from redis.asyncio import Redis

from .config import settings
from .database.connection import dispose_engine
from .handlers import build_root_router
from .middlewares.auth import AuthMiddleware
from .middlewares.throttle import ThrottleMiddleware


GROUP_COMMANDS = [
    BotCommand(command="join", description="O'zingizni ro'yxatga qo'shing"),
    BotCommand(command="add", description="Boshqa odamni qo'shish (reply yoki @username)"),
    BotCommand(command="newlunch", description="Yangi tushlik sessiyasi (leader)"),
    BotCommand(command="kimtolaydi", description="Kim to'laydi — to'lov tugmasini ko'rsatish"),
    BotCommand(command="restaurants", description="Restoran va menyu (leader)"),
    BotCommand(command="members", description="A'zolar ro'yxati (leader)"),
    BotCommand(command="stats", description="Statistika va reyting"),
    BotCommand(command="queue", description="To'lov navbati"),
    BotCommand(command="profile", description="Click / Payme raqamingiz"),
    BotCommand(
        command="menuchunmasboshbolish",
        description="Ma'suliyat egasi likni boshqaga berish",
    ),
    BotCommand(command="cancel", description="Joriy oqimni bekor qilish"),
]

PRIVATE_COMMANDS = [
    BotCommand(command="start", description="Boshlash"),
    BotCommand(command="profile", description="Click / Payme raqamingiz"),
    BotCommand(command="help", description="Buyruqlar ro'yxati"),
]


async def set_bot_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        GROUP_COMMANDS, scope=BotCommandScopeAllGroupChats()
    )
    await bot.set_my_commands(
        PRIVATE_COMMANDS, scope=BotCommandScopeAllPrivateChats()
    )


async def main() -> None:
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    redis: Redis = Redis.from_url(settings.redis_url)
    storage = RedisStorage(redis=redis)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=storage)

    dp.update.outer_middleware(AuthMiddleware())
    dp.update.middleware(ThrottleMiddleware(redis=redis))

    dp.include_router(build_root_router())

    try:
        await bot.delete_webhook(drop_pending_updates=False)
        await set_bot_commands(bot)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await redis.aclose()
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
