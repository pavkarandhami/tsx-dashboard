"""
metrics.py — turns raw numbers into the ratios analysts care about.

Every function here is pure math: numbers in, number out.
If an input is missing (None) or would cause a divide-by-zero,
the function returns None so the table can show "n/a".
"""


def safe_divide(top, bottom):
    """top / bottom, or None if either is missing or bottom is zero."""
    if top is None or bottom is None or bottom == 0:
        return None
    return top / bottom


def pe_ratio(price, eps):
    """Price-to-Earnings: how many dollars you pay per $1 of yearly profit.

    P/E = share price / earnings per share
    A negative EPS (a loss) makes P/E meaningless, so we skip it.
    """
    if eps is None or eps <= 0:
        return None
    return safe_divide(price, eps)


def margin(profit, revenue):
    """Any margin = some kind of profit / revenue.

    Gross margin     = gross profit     / revenue  (after cost of goods)
    Operating margin = operating income / revenue  (after running the business)
    Net margin       = net income       / revenue  (what's left for shareholders)
    """
    return safe_divide(profit, revenue)


def growth(current, previous):
    """Year-over-year growth: (this year - last year) / last year."""
    if current is None or previous is None or previous == 0:
        return None
    return (current - previous) / abs(previous)


def return_on_equity(net_income, equity):
    """ROE: profit earned for every $1 shareholders have invested.

    ROE = net income / shareholders' equity
    This is THE key ratio for banks. A negative equity makes it meaningless.
    """
    if equity is None or equity <= 0:
        return None
    return safe_divide(net_income, equity)


def dividend_yield(dividend_per_share, price):
    """Yearly dividend as a % of the share price.

    A company that pays no dividend has a yield of 0%, not "missing".
    """
    if price is None or price <= 0:
        return None
    return (dividend_per_share or 0) / price


def compute_metrics(raw):
    """Take the dictionary from fetch_data.get_stock_data and add ratios."""
    return {
        "Ticker": raw["ticker"],
        "Name": raw["name"],
        "Price": raw["price"],
        "Mkt Cap ($B)": safe_divide(raw["market_cap"], 1e9),
        "P/E": pe_ratio(raw["price"], raw["eps"]),
        "Gross Margin": margin(raw["gross_profit"], raw["revenue"]),
        "Op Margin": margin(raw["operating_income"], raw["revenue"]),
        "Net Margin": margin(raw["net_income"], raw["revenue"]),
        "Rev Growth": growth(raw["revenue"], raw["revenue_prior_year"]),
        "ROE": return_on_equity(raw["net_income"], raw["equity"]),
        "Div Yield": dividend_yield(raw["dividend_per_share"], raw["price"]),
        "Revenue ($B)": safe_divide(raw["revenue"], 1e9),
        "Fin. Currency": raw["financial_currency"],
        "FY End": raw["fiscal_year_end"],
    }
