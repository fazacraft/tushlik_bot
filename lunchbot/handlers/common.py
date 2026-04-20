"""Cross-cutting commands that must interrupt any FSM flow."""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import crud
from ..utils import messages as msg

router = Router(name="common")


@router.message(Command("cancel"))
async def cancel(
    message: Message, state: FSMContext, db: AsyncSession
) -> None:
    current = await state.get_state()
    data = await state.get_data()
    session_id = data.get("session_id")

    closed_db_session = False
    if session_id:
        sess = await crud.get_session(db, int(session_id))
        if sess and sess.status == "open":
            await crud.set_session_status(db, int(session_id), "closed")
            closed_db_session = True
        elif sess and sess.status == "paying":
            # Payer abandoned card entry — reopen so others can pay
            await crud.set_session_status(db, int(session_id), "open")
            closed_db_session = True

    await state.clear()

    if current is None and not closed_db_session:
        await message.answer("ℹ️ Bekor qilinadigan oqim yo'q.")
        return
    await message.answer(msg.SESSION_CANCELLED)
