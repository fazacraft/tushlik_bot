"""DB-backed session context — shared by all participants clicking payment."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database.models import Order, Restaurant, Session as LunchSession, User
from .calculator import compute_shares


@dataclass
class ParticipantRow:
    user_id: int
    tg_user_id: int
    username: str | None
    name: str
    food_total: int


@dataclass
class SessionContext:
    session: LunchSession
    restaurant: Restaurant | None
    participants: list[ParticipantRow]
    shares: dict[int, int]
    food_total: int
    service_amount: int
    grand_total: int


async def load_session_context(
    db: AsyncSession, session_id: int
) -> SessionContext | None:
    res = await db.execute(
        select(LunchSession)
        .where(LunchSession.id == session_id)
        .options(selectinload(LunchSession.orders).selectinload(Order.items))
    )
    sess = res.scalar_one_or_none()
    if sess is None:
        return None

    restaurant = (
        await db.execute(
            select(Restaurant).where(Restaurant.id == sess.restaurant_id)
        )
    ).scalar_one_or_none()

    user_food_totals: dict[int, int] = {}
    for order in sess.orders:
        user_food_totals[order.user_id] = sum(
            it.price * it.quantity for it in order.items
        )

    user_rows: dict[int, User] = {}
    if user_food_totals:
        res2 = await db.execute(
            select(User).where(User.id.in_(list(user_food_totals.keys())))
        )
        for u in res2.scalars().all():
            user_rows[u.id] = u

    shares = compute_shares(
        user_food_totals=user_food_totals,
        service_type=sess.service_type,
        service_charge=sess.service_charge,
    )

    participants: list[ParticipantRow] = []
    for uid, total in user_food_totals.items():
        u = user_rows.get(uid)
        if not u:
            continue
        participants.append(
            ParticipantRow(
                user_id=uid,
                tg_user_id=u.telegram_user_id,
                username=u.username,
                name=u.full_name or u.username or "User",
                food_total=total,
            )
        )

    return SessionContext(
        session=sess,
        restaurant=restaurant,
        participants=participants,
        shares=shares.per_person,
        food_total=shares.food_total,
        service_amount=shares.service_amount,
        grand_total=shares.grand_total,
    )
