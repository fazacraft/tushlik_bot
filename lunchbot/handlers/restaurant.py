from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import crud
from ..database.models import User, Workspace, WorkspaceMember
from ..keyboards.callback_data import MenuCD, RestaurantCD
from ..keyboards.inline import (
    menu_item_actions_kb,
    restaurant_detail_kb,
    restaurants_manage_kb,
    skip_kb,
)
from ..utils import messages as msg, parse_money
from ..utils.formatters import fmt_money

router = Router(name="restaurant")


class RestaurantFSM(StatesGroup):
    name = State()
    address = State()
    menu_name = State()
    menu_price = State()
    price_edit = State()


def _is_leader(membership: WorkspaceMember | None) -> bool:
    return bool(membership and membership.role == "leader")


async def _send_restaurant_list(
    target: Message, db: AsyncSession, workspace_id: int
) -> None:
    restaurants = await crud.list_restaurants(db, workspace_id)
    if not restaurants:
        await target.answer(
            msg.NO_RESTAURANTS,
            reply_markup=restaurants_manage_kb([]),
        )
        return
    await target.answer(
        "🏪 <b>Restoranlar</b>:",
        reply_markup=restaurants_manage_kb(restaurants),
    )


@router.message(Command("restaurants"))
async def cmd_restaurants(
    message: Message,
    db: AsyncSession,
    workspace: Workspace | None,
    membership: WorkspaceMember | None,
) -> None:
    if not workspace:
        await message.answer(msg.NO_WORKSPACE)
        return
    if not _is_leader(membership):
        await message.answer(msg.NOT_LEADER)
        return
    await _send_restaurant_list(message, db, workspace.id)


# ----- Add restaurant -----

@router.callback_query(RestaurantCD.filter(F.action == "new"))
async def restaurant_new(
    cb: CallbackQuery,
    state: FSMContext,
    membership: WorkspaceMember | None,
) -> None:
    if not _is_leader(membership):
        await cb.answer(msg.NOT_LEADER, show_alert=True)
        return
    await state.set_state(RestaurantFSM.name)
    await cb.message.answer(msg.RESTAURANT_NAME_ASK)
    await cb.answer()


@router.message(RestaurantFSM.name, F.text, ~F.text.startswith("/"))
async def restaurant_name_entered(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer(msg.RESTAURANT_NAME_ASK)
        return
    await state.update_data(name=name)
    await state.set_state(RestaurantFSM.address)
    await message.answer(msg.RESTAURANT_ADDRESS_ASK, reply_markup=skip_kb())


@router.callback_query(F.data == "skip", RestaurantFSM.address)
async def restaurant_skip_address(
    cb: CallbackQuery,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
) -> None:
    data = await state.get_data()
    r = await crud.create_restaurant(db, workspace.id, name=data["name"])
    await state.clear()
    await cb.message.answer(msg.RESTAURANT_ADDED.format(name=r.name))
    await _prompt_add_menu(cb.message, state, r.id)
    await cb.answer()


@router.message(RestaurantFSM.address, F.location)
async def restaurant_address_location(
    message: Message,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
) -> None:
    data = await state.get_data()
    r = await crud.create_restaurant(
        db,
        workspace.id,
        name=data["name"],
        latitude=message.location.latitude,
        longitude=message.location.longitude,
    )
    await state.clear()
    await message.answer(msg.RESTAURANT_ADDED.format(name=r.name))
    await _prompt_add_menu(message, state, r.id)


@router.message(RestaurantFSM.address, F.text, ~F.text.startswith("/"))
async def restaurant_address_text(
    message: Message,
    state: FSMContext,
    db: AsyncSession,
    workspace: Workspace,
) -> None:
    data = await state.get_data()
    address = (message.text or "").strip()
    r = await crud.create_restaurant(
        db,
        workspace.id,
        name=data["name"],
        address=address or None,
    )
    await state.clear()
    await message.answer(msg.RESTAURANT_ADDED.format(name=r.name))
    await _prompt_add_menu(message, state, r.id)


async def _prompt_add_menu(message: Message, state: FSMContext, restaurant_id: int) -> None:
    await state.update_data(restaurant_id=restaurant_id)
    await state.set_state(RestaurantFSM.menu_name)
    await message.answer(msg.MENU_ITEM_NAME_ASK)


# ----- Menu add (loop) -----

@router.message(RestaurantFSM.menu_name, F.text, ~F.text.startswith("/"))
async def menu_item_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer(msg.MENU_ITEM_NAME_ASK)
        return
    await state.update_data(item_name=name)
    await state.set_state(RestaurantFSM.menu_price)
    await message.answer(msg.MENU_ITEM_PRICE_ASK.format(name=name))


@router.message(RestaurantFSM.menu_price, F.text, ~F.text.startswith("/"))
async def menu_item_price(
    message: Message, state: FSMContext, db: AsyncSession
) -> None:
    price = parse_money(message.text)
    if price is None or price <= 0:
        await message.answer(msg.INVALID_PRICE)
        return
    data = await state.get_data()
    r_id = data["restaurant_id"]
    name = data["item_name"]
    await crud.create_menu_item(db, r_id, name=name, price=price)
    await message.answer(msg.MENU_ITEM_ADDED.format(name=name, price=price))
    await state.set_state(RestaurantFSM.menu_name)
    await message.answer(
        f"{msg.MENU_ITEM_NAME_ASK}\n(yoki /done bosing)",
    )


@router.message(Command("done"), RestaurantFSM.menu_name)
async def menu_done(
    message: Message, state: FSMContext, db: AsyncSession, workspace: Workspace
) -> None:
    await state.clear()
    await _send_restaurant_list(message, db, workspace.id)


# ----- Restaurant detail / manage -----

@router.callback_query(RestaurantCD.filter(F.action == "manage"))
async def restaurant_manage(
    cb: CallbackQuery,
    callback_data: RestaurantCD,
    db: AsyncSession,
    membership: WorkspaceMember | None,
) -> None:
    if not _is_leader(membership):
        await cb.answer(msg.NOT_LEADER, show_alert=True)
        return
    r = await crud.get_restaurant(db, callback_data.id)
    if not r:
        await cb.answer("Topilmadi", show_alert=True)
        return
    items = await crud.list_menu_items(db, r.id)
    text = f"🏪 <b>{r.name}</b>"
    if r.address:
        text += f"\n📍 {r.address}"
    if not items:
        text += f"\n\n{msg.MENU_EMPTY}"
    await cb.message.edit_text(
        text, reply_markup=restaurant_detail_kb(r.id, items)
    )
    await cb.answer()


@router.callback_query(RestaurantCD.filter(F.action == "back"))
async def restaurant_back(
    cb: CallbackQuery, db: AsyncSession, workspace: Workspace
) -> None:
    restaurants = await crud.list_restaurants(db, workspace.id)
    await cb.message.edit_text(
        "🏪 <b>Restoranlar</b>:" if restaurants else msg.NO_RESTAURANTS,
        reply_markup=restaurants_manage_kb(restaurants),
    )
    await cb.answer()


@router.callback_query(RestaurantCD.filter(F.action == "delete"))
async def restaurant_delete(
    cb: CallbackQuery,
    callback_data: RestaurantCD,
    db: AsyncSession,
    workspace: Workspace,
    membership: WorkspaceMember | None,
) -> None:
    if not _is_leader(membership):
        await cb.answer(msg.NOT_LEADER, show_alert=True)
        return
    await crud.delete_restaurant(db, callback_data.id)
    restaurants = await crud.list_restaurants(db, workspace.id)
    await cb.message.edit_text(
        "🏪 <b>Restoranlar</b>:" if restaurants else msg.NO_RESTAURANTS,
        reply_markup=restaurants_manage_kb(restaurants),
    )
    await cb.answer("O'chirildi")


# ----- Menu item actions -----

@router.callback_query(MenuCD.filter(F.action == "add"))
async def menu_add(
    cb: CallbackQuery,
    callback_data: MenuCD,
    state: FSMContext,
    membership: WorkspaceMember | None,
) -> None:
    if not _is_leader(membership):
        await cb.answer(msg.NOT_LEADER, show_alert=True)
        return
    await state.update_data(restaurant_id=callback_data.restaurant_id)
    await state.set_state(RestaurantFSM.menu_name)
    await cb.message.answer(msg.MENU_ITEM_NAME_ASK)
    await cb.answer()


@router.callback_query(MenuCD.filter(F.action == "edit"))
async def menu_edit(
    cb: CallbackQuery,
    callback_data: MenuCD,
    db: AsyncSession,
) -> None:
    item = await crud.get_menu_item(db, callback_data.item_id)
    if not item:
        await cb.answer("Topilmadi", show_alert=True)
        return
    text = (
        f"🍽 <b>{item.name}</b>\n"
        f"💰 {fmt_money(item.price)} so'm\n"
        f"{'✅ Mavjud' if item.is_available else '🚫 Mavjud emas'}"
    )
    await cb.message.edit_text(
        text,
        reply_markup=menu_item_actions_kb(
            item.id, callback_data.restaurant_id, item.is_available
        ),
    )
    await cb.answer()


@router.callback_query(MenuCD.filter(F.action == "price"))
async def menu_price_edit(
    cb: CallbackQuery,
    callback_data: MenuCD,
    state: FSMContext,
    membership: WorkspaceMember | None,
) -> None:
    if not _is_leader(membership):
        await cb.answer(msg.NOT_LEADER, show_alert=True)
        return
    await state.set_state(RestaurantFSM.price_edit)
    await state.update_data(
        edit_item_id=callback_data.item_id,
        edit_restaurant_id=callback_data.restaurant_id,
    )
    await cb.message.answer("💰 Yangi narxni yuboring (so'mda):")
    await cb.answer()


@router.message(RestaurantFSM.price_edit, F.text, ~F.text.startswith("/"))
async def menu_price_save(
    message: Message, state: FSMContext, db: AsyncSession
) -> None:
    price = parse_money(message.text)
    if price is None or price <= 0:
        await message.answer(msg.INVALID_PRICE)
        return
    data = await state.get_data()
    await crud.update_menu_item_price(db, data["edit_item_id"], price)
    await state.clear()
    await message.answer("✅ Narx yangilandi.")


@router.callback_query(MenuCD.filter(F.action == "toggle"))
async def menu_toggle(
    cb: CallbackQuery,
    callback_data: MenuCD,
    db: AsyncSession,
) -> None:
    item = await crud.get_menu_item(db, callback_data.item_id)
    if not item:
        await cb.answer("Topilmadi", show_alert=True)
        return
    await crud.set_menu_item_availability(db, item.id, not item.is_available)
    await menu_edit(cb, callback_data, db)  # refresh


@router.callback_query(MenuCD.filter(F.action == "delete"))
async def menu_delete(
    cb: CallbackQuery,
    callback_data: MenuCD,
    db: AsyncSession,
) -> None:
    await crud.delete_menu_item(db, callback_data.item_id)
    r = await crud.get_restaurant(db, callback_data.restaurant_id)
    items = await crud.list_menu_items(db, callback_data.restaurant_id)
    await cb.message.edit_text(
        f"🏪 <b>{r.name}</b>",
        reply_markup=restaurant_detail_kb(callback_data.restaurant_id, items),
    )
    await cb.answer("O'chirildi")


@router.callback_query(MenuCD.filter(F.action == "back"))
async def menu_back(
    cb: CallbackQuery,
    callback_data: MenuCD,
    db: AsyncSession,
) -> None:
    r = await crud.get_restaurant(db, callback_data.restaurant_id)
    items = await crud.list_menu_items(db, callback_data.restaurant_id)
    text = f"🏪 <b>{r.name}</b>"
    if r.address:
        text += f"\n📍 {r.address}"
    if not items:
        text += f"\n\n{msg.MENU_EMPTY}"
    await cb.message.edit_text(
        text, reply_markup=restaurant_detail_kb(r.id, items)
    )
    await cb.answer()
