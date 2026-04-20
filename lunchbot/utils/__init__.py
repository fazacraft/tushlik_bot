import re

_DIGITS_RE = re.compile(r"\d+")


def parse_money(text: str | None) -> int | None:
    """Extract a non-negative integer from user input.

    Accepts '12000', '12 000', '12,000', '12.000', '12000 so'm', etc.
    Returns None if no digits found.
    """
    if not text:
        return None
    digits = "".join(_DIGITS_RE.findall(text))
    if not digits:
        return None
    return int(digits)
