"""Payment queue: pick who should pay next."""
from __future__ import annotations

from datetime import date
from typing import Sequence

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database.models import User, WorkspaceMember


async def pick_next_payer(
    session: AsyncSession,
    workspace_id: int,
    participant_user_ids: Sequence[int],
    exclude_user_ids: set[int] | None = None,
) -> WorkspaceMember | None:
    """Lowest pay_count among today's participants wins; ties broken by oldest
    last_paid (NULLs first)."""
    exclude = exclude_user_ids or set()
    if not participant_user_ids:
        return None

    q = (
        select(WorkspaceMember)
        .where(
            and_(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id.in_(
                    [uid for uid in participant_user_ids if uid not in exclude]
                ),
            )
        )
        .options(selectinload(WorkspaceMember.user))
        .order_by(
            WorkspaceMember.pay_count.asc(),
            WorkspaceMember.last_paid.asc().nulls_first(),
            WorkspaceMember.joined_at.asc(),
        )
    )
    res = await session.execute(q)
    return res.scalars().first()


def payment_info_line(user: User) -> str:
    parts = []
    if user.click_number:
        parts.append(f"💳 Click: <code>{user.click_number}</code>")
    if user.payme_username:
        parts.append(f"📱 Payme: <code>{user.payme_username}</code>")
    if not parts:
        return "⚠️ To'lov ma'lumotlari ko'rsatilmagan. /profile orqali qo'shing."
    return "\n".join(parts)
