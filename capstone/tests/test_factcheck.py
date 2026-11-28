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
    assert result.unsupported == ["130"]


def test_trailing_zeros_and_separators_match():
    assert check_numbers("Profit was 1,200.0", ["Profit: 1200"]).ok


def test_allowed_text_covers_fiscal_year():
    result = check_numbers("In FY2023 revenue was 5", ["Revenue 5"], allowed=["FY2023"])
    assert result.ok


def test_duplicates_reported_once():
    result = check_numbers("7 and 7 and 7", ["nothing here"])
    assert result.unsupported == ["7"]
