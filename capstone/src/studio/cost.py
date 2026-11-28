"""Cost ledger with a per-record budget cap."""

from collections import defaultdict
from dataclasses import dataclass


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class CostEntry:
    step: str
    kind: str  # "llm", "gpu" or "storage"
    usd: float
    detail: str = ""


class CostLedger:
    def __init__(self, cap_usd: float):
        self.cap_usd = cap_usd
        self.entries: list[CostEntry] = []

    def add(self, step: str, kind: str, usd: float, detail: str = "") -> None:
        self.entries.append(CostEntry(step, kind, usd, detail))

    @property
    def total(self) -> float:
        return sum(e.usd for e in self.entries)

    @property
    def remaining(self) -> float:
        return self.cap_usd - self.total

    def by_kind(self) -> dict[str, float]:
        totals: dict[str, float] = defaultdict(float)
        for e in self.entries:
            totals[e.kind] += e.usd
        return dict(totals)

    def by_step(self) -> dict[str, float]:
        totals: dict[str, float] = defaultdict(float)
        for e in self.entries:
            totals[e.step] += e.usd
        return dict(totals)

    def check(self, estimate_usd: float = 0.0) -> None:
        """Call before an expensive step. Raises if it would push past the cap."""
        if self.total + estimate_usd > self.cap_usd:
            raise BudgetExceeded(
                f"spent {self.total:.4f} + estimate {estimate_usd:.4f} "
                f"exceeds cap {self.cap_usd:.4f} USD"
            )
