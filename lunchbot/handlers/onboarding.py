from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import ChatMemberUpdatedFilter, Command, CommandStart, IS_NOT_MEMBER, MEMBER
from aiogram.types import ChatMemberUpdated, Message
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import crud
from ..database.models import User, Workspace, WorkspaceMember
from ..utils import messages as msg

router = Router(name="onboarding")


@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=IS_NOT_MEMBER >> MEMBER))
async def bot_added_to_group(event: ChatMemberUpdated, db: AsyncSession) -> None:
    chat = event.chat
    if chat.type not in {"group", "supergroup"}:
        return
    await crud.get_or_create_workspace(db, telegram_chat_id=chat.id, name=chat.title)
    await event.bot.send_message(chat.id, msg.WELCOME_GROUP)


@router.message(CommandStart())
async def start_cmd(
    message: Message, workspace: Workspace | None, user: User | None
) -> None:
    if message.chat.type in {"group", "supergroup"}:
        await message.answer(msg.WELCOME_GROUP)
    else:
        await message.answer(msg.WELCOME_PRIVATE)


@router.message(Command("help"))
async def help_cmd(message: Message) -> None:
    await message.answer(msg.HELP)


@router.message(Command("join"))
async def join_cmd(
    message: Message,
    db: AsyncSession,
    workspace: Workspace | None,
    user: User | None,
    membership: WorkspaceMember | None,
) -> None:
    if message.chat.type not in {"group", "supergroup"}:
        await message.answer(msg.JOIN_ONLY_IN_GROUP)
        return
    if not workspace or not user:
        await message.answer(msg.NO_WORKSPACE)
        return
    if membership:
        await message.answer(msg.JOIN_ALREADY)
        return

    existing = await crud.count_members(db, workspace.id)
    role = "leader" if existing == 0 else "member"
    await crud.add_member(db, workspace.id, user.id, role=role)

    name = user.full_name or (user.username or "Xodim")
    template = msg.JOIN_WELCOME_LEADER if role == "leader" else msg.JOIN_WELCOME_MEMBER
    await message.answer(template.format(name=name))
