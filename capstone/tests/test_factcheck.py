import pytest
from studio.factcheck import check_numbers, numbers_in


def test_numbers_are_normalized():
    assert numbers_in("Revenue was 1,234.50 and 2,000") == ["1234.5", "2000"]


def test_supported_numbers_pass():
    evidence = ["M-PESA revenue reached 128.5 billion shillings, up 12 percent."]
    script = "M-PESA revenue hit 128.5 billion, growing 12 percent."
    assert check_numbers(script, evidence).ok


def test_unsupported_number_is_reported():
    evidence = ["Revenue reached 128.5 billion."]
    script = "Revenue reached 130 billion."
    result = check_numbers(script, evidence)
    assert not result.ok
    assert result.unsupported == ["130 billion"]


def test_trailing_zeros_and_separators_match():
    assert check_numbers("Profit was 1,200.0", ["Profit: 1200"]).ok


def test_allowed_text_covers_fiscal_year():
    result = check_numbers("In FY2023 revenue was 5", ["Revenue 5"], allowed=["FY2023"])
    assert result.ok


def test_duplicates_reported_once():
    result = check_numbers("7 and 7 and 7", ["nothing here"])
    assert result.unsupported == ["7"]


@pytest.mark.parametrize(
    ("script", "evidence"),
    [
        ("Revenue was 1.2 million.", "Revenue was 1.2 billion."),
        ("Growth was 12 percent.", "Revenue was 12 billion."),
        ("Margin rose 3 percentage points.", "Margin rose 3 percent."),
        ("Revenue was 128.5 billion.", "revenue: 128.5"),
    ],
)
def test_wrong_or_missing_unit_is_rejected(script, evidence):
    assert not check_numbers(script, [evidence]).ok


@pytest.mark.parametrize(
    ("script", "evidence"),
    [
        ("Up 12%.", "Up 12 percent."),
        ("Up 12 per cent.", "Up 12%."),
        ("KES 128.5 billion", "KES 128.5bn"),
        ("It reached 128.5.", "It reached 128.5 billion."),
    ],
)
def test_equivalent_unit_spellings_pass(script, evidence):
    assert check_numbers(script, [evidence]).ok
