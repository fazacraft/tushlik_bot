"""Ranking helpers for /stats."""
from __future__ import annotations

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from ..database import crud


PERIOD_LABELS = {
    "today": "Bugun",
    "week": "Bu hafta",
    "month": "Bu oy",
}


async def build_leaderboard_data(
    session: AsyncSession, workspace_id: int, period: str
) -> dict:
    since = crud.period_since(period)
    rows = await crud.stats_rows(session, workspace_id=workspace_id, since=since)
    total = sum(r["amount"] for r in rows)

    ochofat = max(rows, key=lambda r: r["count"], default=None) if rows else None
    harajatchi = rows[0] if rows else None  # already sorted desc by amount
    tejamkor = (
        min((r for r in rows if r["amount"] > 0), key=lambda r: r["amount"], default=None)
        if rows
        else None
    )
    ishtahasiz = (
        min((r for r in rows if r["count"] > 0), key=lambda r: r["count"], default=None)
        if rows
        else None
    )

    return {
        "period_label": PERIOD_LABELS.get(period, period),
        "rows": rows,
        "total": total,
        "ochofat": ochofat,
        "harajatchi": harajatchi,
        "tejamkor": tejamkor,
        "ishtahasiz": ishtahasiz,
    }
