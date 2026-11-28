import pytest
from pydantic import ValidationError
from studio.brief import Brief


def test_record_id_is_stable_and_slugged():
    brief = Brief(fiscal_year="FY2023", topic="M-PESA revenue growth")
    assert brief.record_id == "fy2023-m-pesa-revenue-growth-general"


def test_bad_fiscal_year_rejected():
    with pytest.raises(ValidationError):
        Brief(fiscal_year="2023", topic="Dividends")


def test_budget_must_be_positive():
    with pytest.raises(ValidationError):
        Brief(fiscal_year="FY2023", topic="Dividends", budget_cap_usd=0)


def test_topic_that_slugs_to_nothing_is_rejected():
    with pytest.raises(ValidationError):
        Brief(fiscal_year="FY2023", topic="!!!")
