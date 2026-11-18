"""Parsing of form fields and query strings, shared by the controllers.

Browsers submit an untouched <select> or <input> as an empty string, and users
can edit URLs by hand, so the raw values are normalized here before they reach
the service layer.
"""

from enum import StrEnum


def blank_to_none(value: str | None) -> str | None:
    """``None`` for a missing or empty field, otherwise the value unchanged."""
    return value or None


def to_int_or_none(value: str | None) -> int | None:
    """The field as an int, or ``None`` if it is missing, empty or not a number.

    Lets the page ignore ``?year_from=abc`` instead of failing with HTTP 422.
    """
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def to_enum_or_none[E: StrEnum](value: str | None, enum: type[E]) -> E | None:
    """The member of ``enum`` with this value, or ``None`` if the field is
    missing, empty or not one of its codes (so ``?sex=XYZ`` is ignored)."""
    try:
        return enum(value) if value else None
    except ValueError:
        return None
