"""
fetch_data.py — talks to Yahoo Finance and returns RAW numbers.

This file does NOT do any math. Its only job is: "given a ticker,
go get the price and the latest financial statement numbers."
Keeping fetching separate from calculating makes each part easier
to understand and test.
"""

import yfinance as yf


def _row(statement, row_name, column):
    """Safely read one number from a financial statement table.

    Financial statements from yfinance are pandas tables where:
      - rows are line items ("Total Revenue", "Net Income", ...)
      - columns are fiscal years (newest first)

    Some companies don't report every row (banks have no "Gross Profit"),
    so we return None instead of crashing when a value is missing.
    """
    if statement is None or row_name not in statement.index:
        return None
    if column >= len(statement.columns):
        return None
    value = statement.loc[row_name].iloc[column]
    # pandas uses NaN ("not a number") for blanks; treat it as missing.
    if value != value:  # NaN is the only value not equal to itself
        return None
    return float(value)


def get_stock_data(ticker):
    """Fetch price + annual financials for one ticker.

    Returns a plain dictionary so the rest of the app doesn't need to
    know anything about yfinance.
    """
    stock = yf.Ticker(ticker)
    info = stock.info              # company profile + current quote
    income = stock.income_stmt     # annual income statement
    balance = stock.balance_sheet  # annual balance sheet (assets, debts, equity)

    # Column 0 = most recent fiscal year, column 1 = the year before.
    fiscal_year_end = None
    if income is not None and len(income.columns) > 0:
        fiscal_year_end = income.columns[0].date()

    return {
        "ticker": ticker,
        "name": info.get("shortName", ticker),
        "currency": info.get("currency"),
        "price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "market_cap": info.get("marketCap"),
        "fiscal_year_end": fiscal_year_end,
        # Earnings per share: prefer the last 12 months (trailing),
        # fall back to the last annual report.
        "eps": info.get("trailingEps") or _row(income, "Diluted EPS", 0),
        "revenue": _row(income, "Total Revenue", 0),
        "revenue_prior_year": _row(income, "Total Revenue", 1),
        "gross_profit": _row(income, "Gross Profit", 0),
        "operating_income": _row(income, "Operating Income", 0),
        "net_income": _row(income, "Net Income", 0),
        # Shareholders' equity = what the company owns minus what it owes.
        "equity": _row(balance, "Stockholders Equity", 0),
        # Dividends paid per share over a year (None if it pays none).
        "dividend_per_share": info.get("dividendRate"),
        # Currency the financial statements are reported in (usually CAD).
        "financial_currency": info.get("financialCurrency"),
    }
