from __future__ import annotations

from aiogram import Router
from aiogram.enums import MessageEntityType
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, User as TgUser
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import crud
from ..database.models import Workspace, WorkspaceMember
from ..utils import messages as msg

router = Router(name="admin")


def _target_from_message(message: Message) -> TgUser | None:
    """Resolve target user from a reply or a text_mention entity."""
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    for ent in message.entities or []:
        if ent.type == MessageEntityType.TEXT_MENTION and ent.user:
            return ent.user
    return None


def _parse_plain_username(command: CommandObject | None) -> str | None:
    if not command or not command.args:
        return None
    arg = command.args.strip().split()[0]
    if arg.startswith("@"):
        arg = arg[1:]
    return arg or None


@router.message(Command("add"))
async def cmd_add_member(
    message: Message,
    command: CommandObject,
    db: AsyncSession,
    workspace: Workspace | None,
) -> None:
    if message.chat.type not in {"group", "supergroup"}:
        await message.answer(msg.JOIN_ONLY_IN_GROUP)
        return
    if not workspace:
        await message.answer(msg.NO_WORKSPACE)
        return

    tg_user = _target_from_message(message)
    target_db_user = None

    if tg_user is None:
        username = _parse_plain_username(command)
        if not username:
            await message.answer(msg.ADD_USAGE_HINT)
            return
        target_db_user = await crud.get_user_by_username(db, username)
        if not target_db_user:
            await message.answer(msg.ADD_UNKNOWN_USERNAME.format(username=username))
            return
    else:
        if tg_user.is_bot:
            await message.answer(msg.ADD_BOT_NOT_ALLOWED)
            return
        target_db_user = await crud.get_or_create_user(
            db,
            telegram_user_id=tg_user.id,
            username=tg_user.username,
            full_name=tg_user.full_name,
        )

    existing = await crud.get_membership(db, workspace.id, target_db_user.id)
    name = target_db_user.full_name or target_db_user.username or "Xodim"
    if existing:
        await message.answer(msg.ADD_ALREADY_MEMBER.format(name=name))
        return

    existing_count = await crud.count_members(db, workspace.id)
    role = "leader" if existing_count == 0 else "member"
    await crud.add_member(db, workspace.id, target_db_user.id, role=role)
    template = msg.ADD_SUCCESS_LEADER if role == "leader" else msg.ADD_SUCCESS_MEMBER
    await message.answer(template.format(name=name))


@router.message(Command("menuchunmasboshbolish"))
async def cmd_transfer_leadership(
    message: Message,
    command: CommandObject,
    db: AsyncSession,
    workspace: Workspace | None,
    user,
    membership: WorkspaceMember | None,
) -> None:
    if message.chat.type not in {"group", "supergroup"}:
        await message.answer(msg.JOIN_ONLY_IN_GROUP)
        return
    if not workspace or not user:
        await message.answer(msg.NO_WORKSPACE)
        return
    if not membership or membership.role != "leader":
        await message.answer(msg.NOT_LEADER)
        return

    tg_user = _target_from_message(message)
    target_db_user = None
    if tg_user is None:
        username = _parse_plain_username(command)
        if not username:
            await message.answer(msg.TRANSFER_USAGE_HINT)
            return
        target_db_user = await crud.get_user_by_username(db, username)
        if not target_db_user:
            await message.answer(msg.ADD_UNKNOWN_USERNAME.format(username=username))
            return
    else:
        if tg_user.is_bot:
            await message.answer(msg.ADD_BOT_NOT_ALLOWED)
            return
        target_db_user = await crud.get_or_create_user(
            db,
            telegram_user_id=tg_user.id,
            username=tg_user.username,
            full_name=tg_user.full_name,
        )

    if target_db_user.id == user.id:
        await message.answer(msg.TRANSFER_SELF)
        return

    target_membership = await crud.get_membership(db, workspace.id, target_db_user.id)
    target_name = target_db_user.full_name or target_db_user.username or "Xodim"
    if not target_membership:
        await message.answer(msg.TRANSFER_TARGET_NOT_MEMBER.format(name=target_name))
        return

    await crud.transfer_leadership(
        db, workspace.id, from_user_id=user.id, to_user_id=target_db_user.id
    )
    from_name = user.full_name or user.username or "Xodim"
    await message.answer(
        msg.TRANSFER_SUCCESS.format(from_name=from_name, to_name=target_name)
    )


@router.message(Command("members"))
async def cmd_members(
    message: Message,
    db: AsyncSession,
    workspace: Workspace | None,
    membership: WorkspaceMember | None,
) -> None:
    if not workspace:
        await message.answer(msg.NO_WORKSPACE)
        return
    if not membership or membership.role != "leader":
        await message.answer(msg.NOT_LEADER)
        return

    members = await crud.list_members_with_users(db, workspace.id)
    if not members:
        await message.answer("A'zolar yo'q.")
        return

    lines = ["👥 <b>A'zolar</b>"]
    for m in members:
        name = m.user.full_name or m.user.username or "User"
        role_badge = "👑" if m.role == "leader" else "👤"
        lines.append(f"{role_badge} {name} — {m.pay_count} marta to'lagan")
    await message.answer("\n".join(lines))
