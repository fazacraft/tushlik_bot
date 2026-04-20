"""/newlunch — the main session flow."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import crud
from ..database.models import User, Workspace, WorkspaceMember
from ..keyboards.callback_data import (
    MemberCD,
    OrderCD,
    PaymentCD,
    RestaurantCD,
    ServiceCD,
)
from ..keyboards.inline import (
    members_pick_kb,
    order_items_kb,
    payment_confirm_kb,
    restaurants_kb,
    service_kb,
)
from ..services.calculator import compute_shares
from ..services.payment_queue import payment_info_line
from ..services.session_context import SessionContext, load_session_context
from ..utils import messages as msg, parse_money
from ..utils.formatters import build_session_summary, fmt_money

router = Router(name="lunch")


class LunchFSM(StatesGroup):
    pick_restaurant = State()
    pick_members = State()
    ordering_for = State()
    service_kind = State()
    service_value = State()
    payment = State()
    awaiting_payer_card = State()


def _is_leader(membership: WorkspaceMember | None) -> bool:
    return bool(membership and membership.role == "leader")


@router.message(Command("newlunch"))
async def cmd_newlunch(
    message: Message,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace | None,
    user: User | None,
    membership: WorkspaceMember | None,
) -> None:
    if not workspace:
        await message.answer(msg.NO_WORKSPACE)
        return
    if not _is_leader(membership):
        await message.answer(msg.NOT_LEADER)
        return

    restaurants = await crud.list_restaurants(db, workspace.id)
    if not restaurants:
        await message.answer(
            "🏪 Avval restoran qo'shing — /restaurants"
        )
        return

    await state.clear()
    await state.set_state(LunchFSM.pick_restaurant)
    await message.answer(
        msg.NEW_LUNCH_PICK_RESTAURANT,
        reply_markup=restaurants_kb(restaurants, with_new=False),
    )


# ---------- Pick restaurant ----------

@router.callback_query(RestaurantCD.filter(F.action == "select"), LunchFSM.pick_restaurant)
async def lunch_pick_restaurant(
    cb: CallbackQuery,
    callback_data: RestaurantCD,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
) -> None:
    restaurant = await crud.get_restaurant(db, callback_data.id)
    if not restaurant:
        await cb.answer("Topilmadi", show_alert=True)
        return
    members = await crud.list_members_with_users(db, workspace.id)
    await state.update_data(
        restaurant_id=restaurant.id,
        selected_user_ids=[],
    )
    await state.set_state(LunchFSM.pick_members)
    await cb.message.edit_text(
        f"🏪 <b>{restaurant.name}</b>\n\n{msg.NEW_LUNCH_PICK_MEMBERS}",
        reply_markup=members_pick_kb(members, set()),
    )
    await cb.answer()


# ---------- Pick members ----------

@router.callback_query(MemberCD.filter(F.action == "toggle"), LunchFSM.pick_members)
async def lunch_toggle_member(
    cb: CallbackQuery,
    callback_data: MemberCD,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
) -> None:
    data = await state.get_data()
    selected: list[int] = list(data.get("selected_user_ids", []))
    uid = callback_data.user_id
    if uid in selected:
        selected.remove(uid)
    else:
        selected.append(uid)
    await state.update_data(selected_user_ids=selected)

    members = await crud.list_members_with_users(db, workspace.id)
    await cb.message.edit_reply_markup(
        reply_markup=members_pick_kb(members, set(selected))
    )
    await cb.answer()


@router.callback_query(MemberCD.filter(F.action == "done"), LunchFSM.pick_members)
async def lunch_members_done(
    cb: CallbackQuery,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
) -> None:
    data = await state.get_data()
    selected: list[int] = list(data.get("selected_user_ids", []))
    if not selected:
        await cb.answer(msg.NEW_LUNCH_NO_MEMBERS, show_alert=True)
        return

    members = await crud.list_members_with_users(db, workspace.id)
    members_map = {m.user.id: m.user for m in members}
    participants = [members_map[uid] for uid in selected if uid in members_map]

    await state.update_data(
        participants=[
            {
                "user_id": u.id,
                "tg_user_id": u.telegram_user_id,
                "username": u.username,
                "name": u.full_name or u.username or "User",
            }
            for u in participants
        ],
        orders={},  # user_id (str) -> {menu_item_id: qty}
        current_idx=0,
    )
    await _ask_order_for_next(cb, state, db)


async def _ask_order_for_next(
    cb: CallbackQuery,
    state: FSMContext,
    db: AsyncSession,
) -> None:
    data = await state.get_data()
    idx = data["current_idx"]
    participants = data["participants"]

    if idx >= len(participants):
        # move on to service
        await state.set_state(LunchFSM.service_kind)
        await cb.message.edit_text(msg.NEW_LUNCH_SERVICE_ASK, reply_markup=service_kb())
        return

    current = participants[idx]
    menu = await crud.list_menu_items(db, data["restaurant_id"], only_available=True)
    chosen = data.get("orders", {}).get(str(current["user_id"]), {})
    # chosen keys are str due to JSON-ish storage in Redis FSM; normalize to int
    chosen_int = {int(k): v for k, v in chosen.items()}
    await state.set_state(LunchFSM.ordering_for)
    await cb.message.edit_text(
        msg.NEW_LUNCH_ORDER_FOR.format(name=current["name"]),
        reply_markup=order_items_kb(menu, chosen_int),
    )


@router.callback_query(OrderCD.filter(F.action == "item"), LunchFSM.ordering_for)
async def lunch_pick_item(
    cb: CallbackQuery,
    callback_data: OrderCD,
    state: FSMContext,
    db: AsyncSession,
) -> None:
    data = await state.get_data()
    orders = dict(data.get("orders", {}))
    participants = data["participants"]
    current = participants[data["current_idx"]]
    uid_key = str(current["user_id"])
    user_orders = dict(orders.get(uid_key, {}))

    item_id = callback_data.menu_item_id
    item_key = str(item_id)
    user_orders[item_key] = user_orders.get(item_key, 0) + 1
    orders[uid_key] = user_orders
    await state.update_data(orders=orders)

    menu = await crud.list_menu_items(db, data["restaurant_id"], only_available=True)
    chosen_int = {int(k): v for k, v in user_orders.items()}
    await cb.message.edit_reply_markup(
        reply_markup=order_items_kb(menu, chosen_int)
    )
    await cb.answer(f"+1 {_item_name(menu, item_id)}")


def _item_name(menu, item_id: int) -> str:
    for m in menu:
        if m.id == item_id:
            return m.name
    return ""


@router.callback_query(OrderCD.filter(F.action == "done"), LunchFSM.ordering_for)
async def lunch_order_done(
    cb: CallbackQuery,
    state: FSMContext,
    db: AsyncSession,
) -> None:
    data = await state.get_data()
    await state.update_data(current_idx=data["current_idx"] + 1)
    await _ask_order_for_next(cb, state, db)
    await cb.answer()


# ---------- Service ----------

@router.callback_query(ServiceCD.filter(), LunchFSM.service_kind)
async def lunch_service_pick(
    cb: CallbackQuery,
    callback_data: ServiceCD,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
    user: User,
) -> None:
    if callback_data.kind == "none":
        await state.update_data(service_type="fixed", service_value=0)
        await _finalize_and_show(cb, state, db, workspace, user)
        await cb.answer()
        return

    await state.update_data(service_type=callback_data.kind)
    await state.set_state(LunchFSM.service_value)
    prompt = (
        msg.NEW_LUNCH_SERVICE_PERCENT_ASK
        if callback_data.kind == "percent"
        else msg.NEW_LUNCH_SERVICE_FIXED_ASK
    )
    await cb.message.answer(prompt)
    await cb.answer()


@router.message(LunchFSM.service_value, F.text, ~F.text.startswith("/"))
async def lunch_service_value(
    message: Message,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
    user: User,
) -> None:
    value = parse_money(message.text)
    if value is None:
        await message.answer(msg.INVALID_NUMBER)
        return
    await state.update_data(service_value=value)
    await _finalize_and_show_from_message(message, state, db, workspace, user)


async def _finalize_and_show(
    cb: CallbackQuery,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
    user: User,
) -> None:
    summary_text, session_id = await _build_and_save_session(
        state, db, workspace_id=workspace.id, leader_id=user.id
    )
    await cb.message.edit_text(summary_text)
    await _prompt_payment(cb.message, state, db, workspace.id, session_id)


async def _finalize_and_show_from_message(
    message: Message,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
    user: User,
) -> None:
    summary_text, session_id = await _build_and_save_session(
        state, db, workspace_id=workspace.id, leader_id=user.id
    )
    await message.answer(summary_text)
    await _prompt_payment(message, state, db, workspace.id, session_id)


async def _build_and_save_session(
    state: FSMContext,
    db: AsyncSession,
    *,
    workspace_id: int,
    leader_id: int,
) -> tuple[str, int]:
    data = await state.get_data()

    restaurant = await crud.get_restaurant(db, data["restaurant_id"])
    menu = await crud.list_menu_items(db, data["restaurant_id"])
    menu_by_id = {m.id: m for m in menu}

    participants = data["participants"]
    orders_data: dict[str, dict[str, int]] = data.get("orders", {})

    service_type = data.get("service_type", "fixed")
    service_value = int(data.get("service_value", 0))

    user_food_totals: dict[int, int] = {}
    persisted_rows: list[dict] = []

    # Create session row
    sess = await crud.create_session(
        db,
        workspace_id=workspace_id,
        restaurant_id=restaurant.id,
        leader_id=leader_id,
    )
    await crud.set_session_service(
        db, sess.id, service_type=service_type, service_charge=service_value
    )

    for p in participants:
        uid = p["user_id"]
        ob = orders_data.get(str(uid), {})
        items_payload = []
        food_total = 0
        item_names: list[str] = []
        for item_id_str, qty in ob.items():
            item_id = int(item_id_str)
            m = menu_by_id.get(item_id)
            if not m:
                continue
            items_payload.append(
                {
                    "menu_item_id": m.id,
                    "name": m.name,
                    "price": m.price,
                    "quantity": qty,
                }
            )
            food_total += m.price * qty
            label = m.name if qty == 1 else f"{m.name}×{qty}"
            item_names.append(label)
        if items_payload:
            await crud.create_order(
                db, session_id=sess.id, user_id=uid, items=items_payload
            )
        user_food_totals[uid] = food_total
        persisted_rows.append(
            {
                "user_id": uid,
                "name": p["name"],
                "total": food_total,
                "items": item_names,
            }
        )

    shares = compute_shares(
        user_food_totals=user_food_totals,
        service_type=service_type,
        service_charge=service_value,
    )

    members_by_id = {p["user_id"]: p["name"] for p in participants}
    summary = build_session_summary(
        restaurant=restaurant.name,
        date_=sess.date,
        rows=persisted_rows,
        service_amount=shares.service_amount,
        service_type=service_type,
        service_charge=service_value,
        food_total=shares.food_total,
        shares=shares.per_person,
        members_by_id=members_by_id,
    )

    await state.update_data(
        session_id=sess.id,
        participant_user_ids=list(user_food_totals.keys()),
        shares=shares.per_person,
    )
    return summary, sess.id


# ---------- Payment ----------

async def _prompt_payment(
    message: Message,
    state: FSMContext,
    db: AsyncSession,
    workspace_id: int,
    session_id: int,
    exclude: set[int] | None = None,
) -> None:
    """Open the payment prompt — whichever participant presses the button first
    becomes the payer. No pre-picked candidate."""
    await state.set_state(LunchFSM.payment)
    await message.answer(
        msg.PAYMENT_WHO_PAYS,
        reply_markup=payment_confirm_kb(session_id=session_id),
    )


@router.message(Command("kimtolaydi"))
async def cmd_kim_tolaydi(
    message: Message,
    db: AsyncSession,
    workspace: Workspace | None,
) -> None:
    if not workspace:
        await message.answer(msg.NO_WORKSPACE)
        return

    sess = await crud.get_latest_session_for_workspace(db, workspace.id)
    if sess is None:
        await message.answer("ℹ️ Hali bironta tushlik sessiyasi yo'q. /newlunch bilan boshlang.")
        return

    if sess.status == "paid":
        await message.answer("✅ Oxirgi sessiya uchun to'lov allaqachon amalga oshgan.")
        return
    if sess.status == "paying":
        await message.answer("⏳ Kimdir hozir karta ma'lumotlarini kiritmoqda.")
        return
    if sess.status != "open":
        await message.answer("ℹ️ Aktiv sessiya yo'q.")
        return

    await message.answer(
        msg.PAYMENT_WHO_PAYS,
        reply_markup=payment_confirm_kb(session_id=sess.id),
    )


def _mention(user: User) -> str:
    name = user.full_name or user.username or "User"
    if user.username:
        return f"@{user.username}"
    return f'<a href="tg://user?id={user.telegram_user_id}">{name}</a>'


def _has_payment_details(user: User) -> bool:
    return bool(user.click_number or user.payme_username)


@router.callback_query(PaymentCD.filter(F.action == "confirm"))
async def lunch_payment_confirm(
    cb: CallbackQuery,
    callback_data: PaymentCD,
    state: FSMContext,
    db: AsyncSession,
    user: User,
) -> None:
    session_id = callback_data.session_id
    sess = await crud.get_session(db, session_id)
    if sess is None or sess.status == "paid":
        await cb.answer(msg.PAYMENT_ALREADY_PAID, show_alert=True)
        return
    if sess.status == "paying":
        await cb.answer(msg.PAYER_CARD_LOCKED, show_alert=True)
        return

    ctx = await load_session_context(db, session_id)
    if ctx is None:
        await cb.answer("Sessiya topilmadi.", show_alert=True)
        return

    if user.id not in {p.user_id for p in ctx.participants}:
        await cb.answer(msg.PAYMENT_NOT_PARTICIPANT, show_alert=True)
        return

    # Payer has no card yet → reserve session, ask them for card
    if not _has_payment_details(user):
        await crud.set_session_status(db, session_id, "paying")
        await state.set_state(LunchFSM.awaiting_payer_card)
        await state.update_data(
            session_id=session_id,
            prompt_chat_id=cb.message.chat.id,
            prompt_message_id=cb.message.message_id,
        )
        await cb.message.edit_text(
            msg.PAYER_WAITING_FOR_CARD.format(mention=_mention(user))
        )
        await cb.message.answer(
            msg.PAYER_CARD_REQUEST.format(mention=_mention(user))
        )
        await cb.answer()
        return

    await _finalize_payment_from_ctx(
        bot=cb.bot,
        chat_id=cb.message.chat.id,
        message_id_to_edit=cb.message.message_id,
        db=db,
        state=state,
        user=user,
        ctx=ctx,
    )
    await cb.answer("Rahmat!")


@router.message(
    LunchFSM.awaiting_payer_card, F.text, ~F.text.startswith("/")
)
async def lunch_payer_card_received(
    message: Message,
    state: FSMContext,
    db: AsyncSession,
    user: User,
) -> None:
    raw = (message.text or "").strip()
    if not raw:
        await message.answer(msg.PAYER_CARD_REQUEST.format(mention=_mention(user)))
        return

    if raw.startswith("@"):
        await crud.update_user_payme(db, user.id, raw.lstrip("@"))
        user.payme_username = raw.lstrip("@")
    else:
        await crud.update_user_click(db, user.id, raw)
        user.click_number = raw

    await message.answer(msg.PAYER_CARD_SAVED)

    data = await state.get_data()
    session_id = int(data.get("session_id", 0))
    if not session_id:
        await state.clear()
        return

    ctx = await load_session_context(db, session_id)
    if ctx is None:
        await state.clear()
        return

    await _finalize_payment_from_ctx(
        bot=message.bot,
        chat_id=int(data.get("prompt_chat_id", message.chat.id)),
        message_id_to_edit=int(data.get("prompt_message_id"))
        if data.get("prompt_message_id")
        else None,
        db=db,
        state=state,
        user=user,
        ctx=ctx,
    )


async def _finalize_payment_from_ctx(
    *,
    bot,
    chat_id: int,
    message_id_to_edit: int | None,
    db: AsyncSession,
    state: FSMContext,
    user: User,
    ctx: SessionContext,
) -> None:
    total_amount = ctx.grand_total

    await crud.record_payment(
        db, session_id=ctx.session.id, payer_id=user.id, amount=total_amount
    )
    await crud.set_session_status(db, ctx.session.id, "paid")

    name = user.full_name or user.username or "Siz"
    info = payment_info_line(user)

    shares_lines: list[str] = []
    for p in ctx.participants:
        if p.user_id == user.id:
            continue
        share = ctx.shares.get(p.user_id, 0)
        if share <= 0:
            continue
        if p.username:
            mention = f"@{p.username}"
        elif p.tg_user_id:
            mention = f'<a href="tg://user?id={p.tg_user_id}">{p.name}</a>'
        else:
            mention = p.name
        shares_lines.append(f"• {mention} — <b>{fmt_money(share)}</b> so'm")

    shares_block = (
        "\n".join(shares_lines)
        if shares_lines
        else "<i>(to'lovchi o'zi yakka yedi)</i>"
    )
    final_text = msg.PAYMENT_CONFIRM_SELF.format(
        name=name,
        payment_info=info,
        shares_list=shares_block,
        grand_total=fmt_money(total_amount),
    )

    try:
        if message_id_to_edit:
            await bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id_to_edit,
                text=final_text,
                disable_web_page_preview=True,
            )
        else:
            await bot.send_message(
                chat_id=chat_id, text=final_text, disable_web_page_preview=True
            )
    except Exception:
        await bot.send_message(
            chat_id=chat_id, text=final_text, disable_web_page_preview=True
        )

    await state.clear()
