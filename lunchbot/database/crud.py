"""Repository-pattern CRUD operations."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Sequence

from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import (
    MenuItem,
    Order,
    OrderItem,
    Payment,
    Restaurant,
    Session as LunchSession,
    User,
    Workspace,
    WorkspaceMember,
)


# ---------- Workspace ----------

async def get_or_create_workspace(
    session: AsyncSession, telegram_chat_id: int, name: str | None = None
) -> Workspace:
    res = await session.execute(
        select(Workspace).where(Workspace.telegram_chat_id == telegram_chat_id)
    )
    ws = res.scalar_one_or_none()
    if ws:
        if name and ws.name != name:
            ws.name = name
            await session.commit()
        return ws
    ws = Workspace(telegram_chat_id=telegram_chat_id, name=name)
    session.add(ws)
    await session.commit()
    await session.refresh(ws)
    return ws


async def get_workspace_by_chat(
    session: AsyncSession, telegram_chat_id: int
) -> Workspace | None:
    res = await session.execute(
        select(Workspace).where(Workspace.telegram_chat_id == telegram_chat_id)
    )
    return res.scalar_one_or_none()


# ---------- User ----------

async def get_or_create_user(
    session: AsyncSession,
    telegram_user_id: int,
    username: str | None,
    full_name: str | None,
) -> User:
    res = await session.execute(
        select(User).where(User.telegram_user_id == telegram_user_id)
    )
    user = res.scalar_one_or_none()
    if user:
        updated = False
        if username and user.username != username:
            user.username = username
            updated = True
        if full_name and user.full_name != full_name:
            user.full_name = full_name
            updated = True
        if updated:
            await session.commit()
        return user
    user = User(
        telegram_user_id=telegram_user_id,
        username=username,
        full_name=full_name,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def get_user_by_tg_id(session: AsyncSession, telegram_user_id: int) -> User | None:
    res = await session.execute(
        select(User).where(User.telegram_user_id == telegram_user_id)
    )
    return res.scalar_one_or_none()


async def get_user_by_username(session: AsyncSession, username: str) -> User | None:
    res = await session.execute(
        select(User).where(func.lower(User.username) == username.lower())
    )
    return res.scalars().first()


async def update_user_click(session: AsyncSession, user_id: int, click: str) -> None:
    await session.execute(
        update(User).where(User.id == user_id).values(click_number=click)
    )
    await session.commit()


async def update_user_payme(session: AsyncSession, user_id: int, payme: str) -> None:
    await session.execute(
        update(User).where(User.id == user_id).values(payme_username=payme)
    )
    await session.commit()


# ---------- Membership ----------

async def get_membership(
    session: AsyncSession, workspace_id: int, user_id: int
) -> WorkspaceMember | None:
    res = await session.execute(
        select(WorkspaceMember).where(
            and_(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user_id,
            )
        )
    )
    return res.scalar_one_or_none()


async def add_member(
    session: AsyncSession,
    workspace_id: int,
    user_id: int,
    role: str = "member",
) -> WorkspaceMember:
    member = WorkspaceMember(
        workspace_id=workspace_id, user_id=user_id, role=role
    )
    session.add(member)
    await session.commit()
    await session.refresh(member)
    return member


async def get_current_leader(
    session: AsyncSession, workspace_id: int
) -> WorkspaceMember | None:
    res = await session.execute(
        select(WorkspaceMember)
        .where(
            and_(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.role == "leader",
            )
        )
        .options(selectinload(WorkspaceMember.user))
    )
    return res.scalars().first()


async def transfer_leadership(
    session: AsyncSession,
    workspace_id: int,
    to_user_id: int,
) -> None:
    """Demote all current leaders in the workspace, promote target."""
    await session.execute(
        update(WorkspaceMember)
        .where(
            and_(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.role == "leader",
            )
        )
        .values(role="member")
    )
    await session.execute(
        update(WorkspaceMember)
        .where(
            and_(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == to_user_id,
            )
        )
        .values(role="leader")
    )
    await session.commit()


async def count_members(session: AsyncSession, workspace_id: int) -> int:
    res = await session.execute(
        select(func.count(WorkspaceMember.id)).where(
            WorkspaceMember.workspace_id == workspace_id
        )
    )
    return int(res.scalar_one())


async def list_members_with_users(
    session: AsyncSession, workspace_id: int
) -> Sequence[WorkspaceMember]:
    res = await session.execute(
        select(WorkspaceMember)
        .where(WorkspaceMember.workspace_id == workspace_id)
        .options(selectinload(WorkspaceMember.user))
        .order_by(WorkspaceMember.joined_at)
    )
    return res.scalars().all()


# ---------- Restaurant & Menu ----------

async def list_restaurants(
    session: AsyncSession, workspace_id: int
) -> Sequence[Restaurant]:
    res = await session.execute(
        select(Restaurant)
        .where(Restaurant.workspace_id == workspace_id)
        .order_by(Restaurant.created_at)
    )
    return res.scalars().all()


async def get_restaurant(session: AsyncSession, restaurant_id: int) -> Restaurant | None:
    res = await session.execute(
        select(Restaurant).where(Restaurant.id == restaurant_id)
    )
    return res.scalar_one_or_none()


async def create_restaurant(
    session: AsyncSession,
    workspace_id: int,
    name: str,
    address: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
) -> Restaurant:
    r = Restaurant(
        workspace_id=workspace_id,
        name=name,
        address=address,
        latitude=latitude,
        longitude=longitude,
    )
    session.add(r)
    await session.commit()
    await session.refresh(r)
    return r


async def delete_restaurant(session: AsyncSession, restaurant_id: int) -> None:
    await session.execute(delete(Restaurant).where(Restaurant.id == restaurant_id))
    await session.commit()


async def list_menu_items(
    session: AsyncSession, restaurant_id: int, only_available: bool = False
) -> Sequence[MenuItem]:
    q = select(MenuItem).where(MenuItem.restaurant_id == restaurant_id)
    if only_available:
        q = q.where(MenuItem.is_available.is_(True))
    q = q.order_by(MenuItem.created_at)
    res = await session.execute(q)
    return res.scalars().all()


async def get_menu_item(session: AsyncSession, item_id: int) -> MenuItem | None:
    res = await session.execute(select(MenuItem).where(MenuItem.id == item_id))
    return res.scalar_one_or_none()


async def create_menu_item(
    session: AsyncSession, restaurant_id: int, name: str, price: int
) -> MenuItem:
    m = MenuItem(restaurant_id=restaurant_id, name=name, price=price)
    session.add(m)
    await session.commit()
    await session.refresh(m)
    return m


async def update_menu_item_price(session: AsyncSession, item_id: int, price: int) -> None:
    await session.execute(
        update(MenuItem).where(MenuItem.id == item_id).values(price=price)
    )
    await session.commit()


async def set_menu_item_availability(
    session: AsyncSession, item_id: int, available: bool
) -> None:
    await session.execute(
        update(MenuItem).where(MenuItem.id == item_id).values(is_available=available)
    )
    await session.commit()


async def delete_menu_item(session: AsyncSession, item_id: int) -> None:
    await session.execute(delete(MenuItem).where(MenuItem.id == item_id))
    await session.commit()


# ---------- Sessions ----------

async def create_session(
    session: AsyncSession,
    workspace_id: int,
    restaurant_id: int,
    leader_id: int,
) -> LunchSession:
    s = LunchSession(
        workspace_id=workspace_id,
        restaurant_id=restaurant_id,
        leader_id=leader_id,
    )
    session.add(s)
    await session.commit()
    await session.refresh(s)
    return s


async def get_session(session: AsyncSession, session_id: int) -> LunchSession | None:
    res = await session.execute(
        select(LunchSession).where(LunchSession.id == session_id)
    )
    return res.scalar_one_or_none()


async def get_latest_session_for_workspace(
    session: AsyncSession, workspace_id: int
) -> LunchSession | None:
    res = await session.execute(
        select(LunchSession)
        .where(LunchSession.workspace_id == workspace_id)
        .order_by(LunchSession.created_at.desc())
        .limit(1)
    )
    return res.scalar_one_or_none()


async def get_session_with_orders(
    session: AsyncSession, session_id: int
) -> LunchSession | None:
    res = await session.execute(
        select(LunchSession)
        .where(LunchSession.id == session_id)
        .options(selectinload(LunchSession.orders).selectinload(Order.items))
    )
    return res.scalar_one_or_none()


async def set_session_service(
    session: AsyncSession,
    session_id: int,
    service_type: str,
    service_charge: int,
) -> None:
    await session.execute(
        update(LunchSession)
        .where(LunchSession.id == session_id)
        .values(service_type=service_type, service_charge=service_charge)
    )
    await session.commit()


async def set_session_status(
    session: AsyncSession, session_id: int, status: str
) -> None:
    await session.execute(
        update(LunchSession)
        .where(LunchSession.id == session_id)
        .values(status=status)
    )
    await session.commit()


# ---------- Orders ----------

async def create_order(
    session: AsyncSession, session_id: int, user_id: int, items: list[dict]
) -> Order:
    """items: [{menu_item_id, name, price, quantity}]"""
    total = sum(it["price"] * it["quantity"] for it in items)
    order = Order(session_id=session_id, user_id=user_id, total_price=total)
    session.add(order)
    await session.flush()
    for it in items:
        session.add(
            OrderItem(
                order_id=order.id,
                menu_item_id=it["menu_item_id"],
                name=it["name"],
                price=it["price"],
                quantity=it["quantity"],
            )
        )
    await session.commit()
    await session.refresh(order)
    return order


async def list_orders_for_session(
    session: AsyncSession, session_id: int
) -> Sequence[Order]:
    res = await session.execute(
        select(Order)
        .where(Order.session_id == session_id)
        .options(selectinload(Order.items))
    )
    return res.scalars().all()


# ---------- Payments ----------

async def record_payment(
    session: AsyncSession, session_id: int, payer_id: int, amount: int
) -> Payment:
    p = Payment(session_id=session_id, payer_id=payer_id, amount=amount)
    session.add(p)

    await session.execute(
        update(WorkspaceMember)
        .where(WorkspaceMember.user_id == payer_id)
        .values(
            pay_count=WorkspaceMember.pay_count + 1,
            last_paid=func.current_date(),
        )
    )
    await session.commit()
    await session.refresh(p)
    return p


# ---------- Stats ----------

async def stats_rows(
    session: AsyncSession,
    workspace_id: int,
    since: date,
) -> list[dict]:
    """Total spent and item count per user in the given period."""
    q = (
        select(
            User.id,
            User.full_name,
            User.username,
            func.coalesce(func.sum(OrderItem.price * OrderItem.quantity), 0).label("amount"),
            func.coalesce(func.sum(OrderItem.quantity), 0).label("count"),
        )
        .select_from(User)
        .join(Order, Order.user_id == User.id)
        .join(LunchSession, LunchSession.id == Order.session_id)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .where(
            and_(
                LunchSession.workspace_id == workspace_id,
                LunchSession.date >= since,
            )
        )
        .group_by(User.id)
        .order_by(func.sum(OrderItem.price * OrderItem.quantity).desc())
    )
    res = await session.execute(q)
    return [
        {
            "user_id": r[0],
            "name": r[1] or (r[2] or "User"),
            "amount": int(r[3]),
            "count": int(r[4]),
        }
        for r in res.all()
    ]


def period_since(period: str) -> date:
    today = date.today()
    if period == "today":
        return today
    if period == "week":
        return today - timedelta(days=today.weekday())
    if period == "month":
        return today.replace(day=1)
    return today
