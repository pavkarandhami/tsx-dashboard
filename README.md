# TSX Stock Dashboard

[![Tests](https://github.com/pavkarandhami/tsx-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/pavkarandhami/tsx-dashboard/actions/workflows/tests.yml)

A Python tool that pulls live prices and annual financial statements for a watchlist
of Toronto Stock Exchange companies, calculates the core valuation and profitability
ratios analysts use, and produces a colour-coded web dashboard plus report-ready charts.

![Dashboard screenshot](docs/images/dashboard.png)

## What it does

- **Fetches data** for any list of TSX tickers from Yahoo Finance (`yfinance`): price,
  market cap, EPS, dividends, income statement and balance sheet.
- **Calculates the ratios itself** from the raw statements instead of copying
  pre-computed values, so every number can be traced back to a formula:

  | Metric | Formula | What it tells you |
  |---|---|---|
  | P/E | price ÷ trailing EPS | Dollars paid per $1 of yearly profit |
  | Gross margin | gross profit ÷ revenue | Profit left after the cost of the product |
  | Operating margin | operating income ÷ revenue | Profit left after running the business |
  | Net margin | net income ÷ revenue | Profit left for shareholders |
  | Revenue growth | (this FY − last FY) ÷ \|last FY\| | How fast sales are growing |
  | ROE | net income ÷ shareholders' equity | Profit per $1 shareholders invested (key for banks) |
  | Dividend yield | annual dividend ÷ price | Cash return from dividends |

- **Handles real-world messiness:** banks don't report gross profit, companies have
  different fiscal year-ends, some TSX companies report in USD, and loss-making
  companies have no meaningful P/E. Each case is handled explicitly instead of crashing
  or showing a misleading number.
- **Outputs** a terminal table, a CSV for further analysis, four PNG charts, and a
  self-contained HTML dashboard (light and dark mode).
- **Unit-tested** ratio logic, run automatically on every push with GitHub Actions.

## Charts

| | |
|---|---|
| ![P/E by stock](docs/images/pe_by_stock.png) | ![Net margin vs revenue growth](docs/images/margin_vs_growth.png) |

![Margin breakdown](docs/images/margin_breakdown.png)
![Banks side by side](docs/images/bank_comparison.png)

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/pavkarandhami/tsx-dashboard.git
cd tsx-dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

The dashboard opens in your browser. Use `python main.py --no-browser` to skip that.

To change the stocks, edit `watchlist.txt` (one ticker per line; TSX tickers end in `.TO`).

## Project structure

```
watchlist.txt ──► main.py ──► fetch_data.py       get raw numbers from Yahoo Finance
                     │
                     ├──────► metrics.py          turn raw numbers into ratios
                     │
                     ├──► output/tsx_dashboard.csv
                     │
                     └──────► build_dashboard.py  charts + HTML dashboard
                                 └──► output/charts/*.png, output/dashboard.html
```

| File | Role |
|---|---|
| `watchlist.txt` | The tickers to track. No code changes needed to add a stock. |
| `fetch_data.py` | The only module that touches the network. Returns a plain dictionary of raw values, with `None` for anything a company doesn't report. |
| `metrics.py` | Pure functions, no network. Every ratio returns `None` on missing data or divide-by-zero, so one gap never breaks the table. |
| `main.py` | Entry point: reads the watchlist, fetches each ticker (one failure doesn't stop the rest), saves the CSV, builds the dashboard. |
| `build_dashboard.py` | Draws the charts with matplotlib and writes a single-file HTML dashboard with the charts embedded. |
| `tests/test_metrics.py` | Unit tests for every ratio, including the edge cases (losses, missing data, negative equity). |

## Design decisions

- **Fetching and calculating are separate.** `metrics.py` has no network code, so it
  can be tested instantly with known inputs, and the data source could be swapped
  without touching the maths.
- **Missing beats wrong.** A bank's gross margin shows `n/a` rather than 0%, and a
  company with negative earnings gets no P/E rather than a negative one.
- **Raw numbers in the CSV.** The CSV stores `0.306`, not `"30.6%"`, so other code
  (for example, an equity research report) can load it and keep calculating.

## Running the tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Limitations

- Margins, growth and ROE use the latest **annual** report, so they update once a year
  per company. P/E uses trailing-twelve-month EPS and moves with the price daily.
- ROE uses year-end equity rather than average equity, so it can differ slightly from
  figures in company reports.
- Yahoo Finance data is free but unofficial. Verify key figures against filings on
  [SEDAR+](https://www.sedarplus.ca) before relying on them.
- This is an analysis tool, not investment advice.

## Ideas for next steps

- Multi-year revenue CAGR instead of one-year growth
- Debt-to-equity and free cash flow
- Sector averages so each stock is compared with its peers automatically
