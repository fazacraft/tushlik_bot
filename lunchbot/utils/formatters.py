"""Message formatting helpers."""
from __future__ import annotations

from datetime import date
from typing import Iterable

UZ_MONTHS = [
    "Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun",
    "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr",
]


def fmt_money(amount: int) -> str:
    return f"{int(amount):,}".replace(",", " ")


def fmt_date(d: date) -> str:
    return f"{d.day} {UZ_MONTHS[d.month - 1]} {d.year}"


def pad(text: str, width: int) -> str:
    if len(text) >= width:
        return text[: width - 1] + "…"
    return text + " " * (width - len(text))


def build_session_summary(
    *,
    restaurant: str,
    date_: date,
    rows: list[dict],
    service_amount: int,
    service_type: str,
    service_charge: int,
    food_total: int,
    shares: dict[int, int],
    members_by_id: dict[int, str],
) -> str:
    lines = [
        "━━━━━━━━━━━━━━━━━━━━━━",
        f"🍽 <b>{restaurant}</b> — {fmt_date(date_)}",
        "━━━━━━━━━━━━━━━━━━━━━━",
    ]
    for r in rows:
        items_str = ", ".join(r["items"]) or "—"
        lines.append(f"👤 <b>{r['name']}</b> — {items_str}  {fmt_money(r['total'])}")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━")
    lines.append(f"Taomlar: {fmt_money(food_total)}")
    if service_amount:
        label = (
            f"Xizmat ({service_charge}%)"
            if service_type == "percent"
            else "Xizmat"
        )
        lines.append(f"{label}: {fmt_money(service_amount)}")
    lines.append(f"<b>Jami: {fmt_money(food_total + service_amount)}</b>")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━")
    lines.append("Har kimning ulushi:")
    for uid, share in shares.items():
        lines.append(f"  • <b>{members_by_id[uid]}</b> → {fmt_money(share)} so'm")
    return "\n".join(lines)


def build_leaderboard(
    *,
    period_label: str,
    rows: Iterable[dict],
    total: int,
    ochofat: dict | None,
    harajatchi: dict | None,
    tejamkor: dict | None,
    ishtahasiz: dict | None,
) -> str:
    lines = [
        f"🏆 <b>Reyting — {period_label}</b>",
        "━━━━━━━━━━━━━━━━━━━━",
    ]
    if ochofat:
        lines.append(f"🍖 Ochofat:    <b>{ochofat['name']}</b> ({ochofat['count']} taom)")
    if harajatchi:
        lines.append(
            f"💸 Harajatchi: <b>{harajatchi['name']}</b> ({fmt_money(harajatchi['amount'])} so'm)"
        )
    if tejamkor:
        lines.append(
            f"🥦 Tejamkor:   <b>{tejamkor['name']}</b> ({fmt_money(tejamkor['amount'])} so'm)"
        )
    if ishtahasiz:
        lines.append(f"🐦 Ishtahasiz: <b>{ishtahasiz['name']}</b> ({ishtahasiz['count']} taom)")
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("📋 Batafsil:")
    medals = ["🥇", "🥈", "🥉"]
    for i, r in enumerate(rows):
        prefix = medals[i] if i < 3 else f"{i + 1}."
        lines.append(
            f"{prefix} <b>{r['name']}</b> — {fmt_money(r['amount'])} so'm ({r['count']} taom)"
        )
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append(f"💰 <b>Jami: {fmt_money(total)} so'm</b>")
    return "\n".join(lines)
