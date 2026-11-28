"""Deterministic number check: every figure in a script must appear in the evidence.

Runs before any GPU spend. Numbers are compared as written, after removing thousands
separators and trailing zeros ("1,234.50" matches "1234.5"). Units are not converted,
so the script must quote a figure in the same unit as the evidence. Number words
("two million") are not checked.
"""

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")


def _normalize(token: str) -> str | None:
    try:
        value = Decimal(token.replace(",", ""))
    except InvalidOperation:
        return None
    return format(value.normalize(), "f")


def numbers_in(text: str) -> list[str]:
    """Normalized numbers in order of appearance."""
    found = (_normalize(m.group()) for m in _NUMBER.finditer(text))
    return [n for n in found if n is not None]


@dataclass
class FactCheckResult:
    ok: bool
    unsupported: list[str] = field(default_factory=list)


def check_numbers(
    script: str,
    evidence: list[str],
    allowed: list[str] | tuple[str, ...] = (),
) -> FactCheckResult:
    """Return the numbers in `script` that no evidence text (or allowed text) supports.

    `allowed` is for text that may be spoken without evidence, such as the fiscal year
    from the brief.
    """
    supported: set[str] = set()
    for text in [*evidence, *allowed]:
        supported.update(numbers_in(text))

    unsupported: list[str] = []
    for number in numbers_in(script):
        if number not in supported and number not in unsupported:
            unsupported.append(number)
    return FactCheckResult(ok=not unsupported, unsupported=unsupported)
