from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import crud
from ..database.models import User
from ..keyboards.callback_data import ProfileCD
from ..keyboards.inline import profile_kb
from ..utils import messages as msg

router = Router(name="profile")


class ProfileFSM(StatesGroup):
    click = State()
    payme = State()


def _render(user: User) -> str:
    return msg.PROFILE_MENU.format(
        name=user.full_name or "—",
        username=user.username or "—",
        click=user.click_number or "—",
        payme=user.payme_username or "—",
    )


@router.message(Command("profile"))
async def cmd_profile(message: Message, user: User | None) -> None:
    if not user:
        await message.answer(msg.NOT_REGISTERED)
        return
    await message.answer(_render(user), reply_markup=profile_kb())


@router.callback_query(ProfileCD.filter(F.action == "click"))
async def profile_click(cb: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProfileFSM.click)
    await cb.message.answer(msg.PROFILE_CLICK_ASK)
    await cb.answer()


@router.callback_query(ProfileCD.filter(F.action == "payme"))
async def profile_payme(cb: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProfileFSM.payme)
    await cb.message.answer(msg.PROFILE_PAYME_ASK)
    await cb.answer()


@router.message(ProfileFSM.click, F.text, ~F.text.startswith("/"))
async def profile_save_click(
    message: Message, state: FSMContext, db: AsyncSession, user: User
) -> None:
    click = (message.text or "").strip()
    if not click:
        await message.answer(msg.PROFILE_CLICK_ASK)
        return
    await crud.update_user_click(db, user.id, click)
    await state.clear()
    await message.answer(msg.PROFILE_SAVED)


@router.message(ProfileFSM.payme, F.text, ~F.text.startswith("/"))
async def profile_save_payme(
    message: Message, state: FSMContext, db: AsyncSession, user: User
) -> None:
    payme = (message.text or "").strip().lstrip("@")
    if not payme:
        await message.answer(msg.PROFILE_PAYME_ASK)
        return
    await crud.update_user_payme(db, user.id, payme)
    await state.clear()
    await message.answer(msg.PROFILE_SAVED)
