"""
Tests for metrics.py — run with:  python -m pytest

Each test feeds in numbers where we already know the right answer and
checks the function agrees. They need no internet, so they run in a
second and also run automatically on GitHub (see .github/workflows).
"""

import pytest

from metrics import (compute_metrics, dividend_yield, growth, margin, pe_ratio,
                     return_on_equity, safe_divide)


def test_safe_divide_normal():
    assert safe_divide(10, 4) == 2.5


@pytest.mark.parametrize("top, bottom", [(None, 4), (10, None), (10, 0)])
def test_safe_divide_returns_none_instead_of_crashing(top, bottom):
    assert safe_divide(top, bottom) is None


def test_pe_ratio():
    # $100 share, $5 earnings per share -> you pay 20x earnings
    assert pe_ratio(100, 5) == 20


def test_pe_ratio_is_none_when_company_loses_money():
    assert pe_ratio(100, -2) is None
    assert pe_ratio(100, 0) is None


def test_margin():
    # $30 profit on $120 of sales = 25%
    assert margin(30, 120) == 0.25


def test_margin_missing_for_banks():
    # banks report no gross profit
    assert margin(None, 120) is None


def test_growth():
    assert growth(110, 100) == pytest.approx(0.10)
    assert growth(90, 100) == pytest.approx(-0.10)


def test_growth_from_a_negative_base_points_the_right_way():
    # going from -$50 to +$50 is an improvement, so growth must be positive
    assert growth(50, -50) > 0


def test_return_on_equity():
    assert return_on_equity(15, 100) == 0.15
    assert return_on_equity(15, -100) is None  # negative equity is meaningless


def test_dividend_yield():
    assert dividend_yield(4, 100) == 0.04
    assert dividend_yield(None, 100) == 0  # pays no dividend -> 0%, not missing


def test_compute_metrics_end_to_end():
    raw = {
        "ticker": "TEST.TO", "name": "Test Co", "price": 50.0, "market_cap": 5e9,
        "fiscal_year_end": None, "eps": 2.5, "revenue": 1_000.0,
        "revenue_prior_year": 800.0, "gross_profit": 400.0, "operating_income": 200.0,
        "net_income": 100.0, "equity": 500.0, "dividend_per_share": 1.0,
        "financial_currency": "CAD",
    }
    m = compute_metrics(raw)
    assert m["P/E"] == 20
    assert m["Gross Margin"] == 0.40
    assert m["Op Margin"] == 0.20
    assert m["Net Margin"] == 0.10
    assert m["Rev Growth"] == pytest.approx(0.25)
    assert m["ROE"] == 0.20
    assert m["Div Yield"] == 0.02
    assert m["Mkt Cap ($B)"] == 5
