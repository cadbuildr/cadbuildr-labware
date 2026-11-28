"""Named errors: every bad input says what was wrong and what is allowed."""

from __future__ import annotations

from typing import Any, Mapping

__all__ = [
    "FitError",
    "LabwareError",
    "OutOfRange",
    "UnknownSize",
    "UnsupportedWellShape",
    "check_range",
    "lookup",
]


class LabwareError(ValueError):
    """Base class of every labware error."""


class UnknownSize(LabwareError, KeyError):
    """A table key (format, tube, capacity...) that the table does not have."""

    def __str__(self) -> str:  # KeyError would quote the message
        return str(self.args[0]) if self.args else ""


class OutOfRange(LabwareError):
    """A number outside the range the part can be built at."""


class UnsupportedWellShape(LabwareError):
    """A well section / bottom combination the library cannot build."""


class FitError(LabwareError):
    """Two things that must fit together (tube in bore, well in pitch) do not."""


def lookup(table: Mapping[Any, Any], key: Any, what: str, owner: str) -> Any:
    """``table[key]`` or :class:`UnknownSize` naming the known keys."""
    try:
        return table[key]
    except (KeyError, TypeError):
        known = ", ".join(str(k) for k in table)
        raise UnknownSize(f"{owner}: unknown {what} {key!r}; known: {known}") from None


def check_range(value: Any, lo: float, hi: float, what: str, owner: str) -> float:
    """``float(value)`` if ``lo <= value <= hi`` else :class:`OutOfRange`."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise OutOfRange(f"{owner}: {what} must be a number, got {value!r}") from None
    if not (lo - 1e-9 <= v <= hi + 1e-9):
        raise OutOfRange(f"{owner}: {what} {v:g} is outside {lo:g} .. {hi:g}")
    return v
