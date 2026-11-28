import pytest

from studio.cost import BudgetExceeded, CostLedger


def test_totals_and_breakdowns():
    ledger = CostLedger(cap_usd=1.0)
    ledger.add("script", "llm", 0.01)
    ledger.add("narrate", "gpu", 0.10, "cold start")
    ledger.add("images", "gpu", 0.20)
    assert ledger.total == pytest.approx(0.31)
    assert ledger.by_kind() == pytest.approx({"llm": 0.01, "gpu": 0.30})
    assert ledger.by_step()["images"] == pytest.approx(0.20)
    assert ledger.remaining == pytest.approx(0.69)


def test_check_blocks_step_that_would_exceed_cap():
    ledger = CostLedger(cap_usd=0.50)
    ledger.add("images", "gpu", 0.40)
    ledger.check(0.05)  # fits
    with pytest.raises(BudgetExceeded):
        ledger.check(0.20)
