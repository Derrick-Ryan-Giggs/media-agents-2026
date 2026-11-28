"""Deterministic number check: every figure in a script must appear in the evidence.

Runs before any GPU spend. Thousands separators and trailing zeros are ignored
("1,234.50" matches "1234.5"). A unit written after a script number (percent,
percentage points, thousand, million, billion, trillion, or a short form such as "bn")
must also follow that number in the evidence, so "1.2 million" does not pass against
"1.2 billion". A script number without a unit only needs the same number.

Not checked: unit conversion, signs, direction words ("rose", "fell"), number words
("two million"), or whether a number is attached to the right year or metric.
"""

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

_FIGURE = re.compile(
    r"(?P<number>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?P<unit>\s*%"
    r"|[\s-]*(?:percentage\s+points?|per\s?cent|thousand|million|billion|trillion)\b"
    r"|(?:bn|mn|tn|k|m|b)\b)?",
    re.IGNORECASE,
)

_UNITS = {
    "%": "%",
    "percent": "%",
    "percentagepoint": "points",
    "percentagepoints": "points",
    "k": "thousand",
    "thousand": "thousand",
    "m": "million",
    "mn": "million",
    "million": "million",
    "b": "billion",
    "bn": "billion",
    "billion": "billion",
    "tn": "trillion",
    "trillion": "trillion",
}


def _normalize(token: str) -> str | None:
    try:
        value = Decimal(token.replace(",", ""))
    except InvalidOperation:
        return None
    return format(value.normalize(), "f")


def figures_in(text: str) -> list[tuple[str, str]]:
    """(normalized number, unit) pairs in order of appearance. Unit may be empty."""
    figures = []
    for match in _FIGURE.finditer(text):
        number = _normalize(match["number"])
        if number is None:
            continue
        unit = re.sub(r"[\s-]", "", (match["unit"] or "").lower())
        figures.append((number, _UNITS.get(unit, "")))
    return figures


def numbers_in(text: str) -> list[str]:
    """Normalized numbers in order of appearance."""
    return [number for number, _ in figures_in(text)]


@dataclass
class FactCheckResult:
    ok: bool
    unsupported: list[str] = field(default_factory=list)


def check_numbers(
    script: str,
    evidence: list[str],
    allowed: list[str] | tuple[str, ...] = (),
) -> FactCheckResult:
    """Return the figures in `script` that no evidence text (or allowed text) supports.

    `allowed` is for text that may be spoken without evidence, such as the fiscal year
    from the brief.
    """
    figures: set[tuple[str, str]] = set()
    for text in [*evidence, *allowed]:
        figures.update(figures_in(text))
    numbers = {number for number, _ in figures}

    unsupported: list[str] = []
    for number, unit in figures_in(script):
        supported = (number, unit) in figures if unit else number in numbers
        label = f"{number}%" if unit == "%" else f"{number} {unit}".strip()
        if not supported and label not in unsupported:
            unsupported.append(label)
    return FactCheckResult(ok=not unsupported, unsupported=unsupported)
