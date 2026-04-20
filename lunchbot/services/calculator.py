"""Session total & per-person share calculation."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ShareResult:
    food_total: int
    service_amount: int
    grand_total: int
    per_person: dict[int, int]  # user_id -> share (food + service portion)


def compute_shares(
    *,
    user_food_totals: dict[int, int],
    service_type: str,
    service_charge: int,
) -> ShareResult:
    """Split food costs per person and add a service share.

    Rules (from spec):
      - percent: service_amount = food_total * pct/100, split *proportionally*
        in practice the spec just shows `service_per_person = service_charge / n`
        for the fixed case and a percent example — we go with a proportional
        share for percent (fairer when portions differ) and equal split for fixed.
    """
    food_total = sum(user_food_totals.values())
    n = len(user_food_totals)

    if n == 0:
        return ShareResult(0, 0, 0, {})

    if service_type == "percent":
        service_amount = round(food_total * (service_charge / 100))
    elif service_type == "fixed":
        service_amount = int(service_charge)
    else:
        service_amount = 0

    per_person: dict[int, int] = {}
    if service_amount == 0:
        for uid, food in user_food_totals.items():
            per_person[uid] = food
    elif service_type == "percent":
        # proportional to food
        if food_total > 0:
            allocated = 0
            uids = list(user_food_totals.keys())
            for i, uid in enumerate(uids):
                share = round(user_food_totals[uid] * service_amount / food_total)
                if i == len(uids) - 1:
                    share = service_amount - allocated  # absorb rounding
                allocated += share
                per_person[uid] = user_food_totals[uid] + share
        else:
            for uid in user_food_totals:
                per_person[uid] = 0
    else:  # fixed -> equal split
        base = service_amount // n
        remainder = service_amount - base * n
        uids = list(user_food_totals.keys())
        for i, uid in enumerate(uids):
            extra = 1 if i < remainder else 0
            per_person[uid] = user_food_totals[uid] + base + extra

    grand_total = food_total + service_amount
    return ShareResult(
        food_total=food_total,
        service_amount=service_amount,
        grand_total=grand_total,
        per_person=per_person,
    )
