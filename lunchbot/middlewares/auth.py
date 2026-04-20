"""Inject DB session, user, workspace, and membership into handlers."""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import (
    CallbackQuery,
    Chat,
    ChatMemberUpdated,
    Message,
    TelegramObject,
    Update,
    User as TgUser,
)

from ..database import crud
from ..database.connection import AsyncSessionLocal


def _extract_chat_and_user(event: TelegramObject) -> tuple[Chat | None, TgUser | None]:
    if isinstance(event, Update):
        inner = (
            event.message
            or event.edited_message
            or event.callback_query
            or event.my_chat_member
            or event.chat_member
        )
        if inner is None:
            return None, None
        return _extract_chat_and_user(inner)
    if isinstance(event, Message):
        return event.chat, event.from_user
    if isinstance(event, CallbackQuery):
        chat = event.message.chat if event.message else None
        return chat, event.from_user
    if isinstance(event, ChatMemberUpdated):
        return event.chat, event.from_user
    return None, None


class AuthMiddleware(BaseMiddleware):
    """Opens a DB session per update and attaches workspace/user/membership."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        chat, tg_user = _extract_chat_and_user(event)

        async with AsyncSessionLocal() as session:
            data["db"] = session

            workspace = None
            user = None
            membership = None

            if tg_user and not tg_user.is_bot:
                user = await crud.get_or_create_user(
                    session,
                    telegram_user_id=tg_user.id,
                    username=tg_user.username,
                    full_name=tg_user.full_name,
                )

            if chat and chat.type in {"group", "supergroup"}:
                workspace = await crud.get_or_create_workspace(
                    session,
                    telegram_chat_id=chat.id,
                    name=chat.title,
                )
                if user:
                    membership = await crud.get_membership(
                        session, workspace.id, user.id
                    )

            if chat and chat.type == "private" and user:
                # Find the most recent workspace the user is member of, for
                # private-chat continuations of inline flows.
                workspace = None  # resolved inside handlers via FSM state if needed

            data["workspace"] = workspace
            data["user"] = user
            data["membership"] = membership

            return await handler(event, data)
