from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import crud
from ..database.models import Workspace
from ..keyboards.callback_data import StatsCD
from ..keyboards.inline import stats_period_kb
from ..services.leaderboard import build_leaderboard_data
from ..services.payment_queue import pick_next_payer
from ..utils import messages as msg
from ..utils.formatters import build_leaderboard

router = Router(name="stats")


@router.message(Command("stats"))
async def cmd_stats(message: Message, workspace: Workspace | None) -> None:
    if not workspace:
        await message.answer(msg.NO_WORKSPACE)
        return
    await message.answer(msg.STATS_PICK_PERIOD, reply_markup=stats_period_kb())


@router.callback_query(StatsCD.filter())
async def stats_period(
    cb: CallbackQuery,
    callback_data: StatsCD,
    db: AsyncSession,
    workspace: Workspace | None,
) -> None:
    if not workspace:
        await cb.answer(msg.NO_WORKSPACE, show_alert=True)
        return

    data = await build_leaderboard_data(db, workspace.id, callback_data.period)
    if not data["rows"]:
        await cb.message.edit_text(msg.STATS_EMPTY, reply_markup=stats_period_kb())
        await cb.answer()
        return

    text = build_leaderboard(**data)
    await cb.message.edit_text(text, reply_markup=stats_period_kb())
    await cb.answer()


@router.message(Command("queue"))
async def cmd_queue(
    message: Message, db: AsyncSession, workspace: Workspace | None
) -> None:
    if not workspace:
        await message.answer(msg.NO_WORKSPACE)
        return
    members = await crud.list_members_with_users(db, workspace.id)
    if not members:
        await message.answer("A'zolar hali ro'yxatda yo'q.")
        return

    members.sort(
        key=lambda m: (m.pay_count, m.last_paid or __import__("datetime").date.min)
    )
    lines = ["💳 <b>To'lov navbati</b>"]
    for i, m in enumerate(members, 1):
        name = m.user.full_name or m.user.username or "User"
        lines.append(
            f"{i}. {name} — {m.pay_count} marta"
            + (f" (oxirgi: {m.last_paid})" if m.last_paid else "")
        )
    await message.answer("\n".join(lines))
