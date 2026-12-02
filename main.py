"""
main.py — the entry point. Run it with:  python main.py

Steps:
  1. Read tickers from watchlist.txt
  2. Fetch raw data for each one       (fetch_data.py)
  3. Compute ratios                    (metrics.py)
  4. Print a table and save a CSV      (output/tsx_dashboard.csv)
  5. Build charts + a web page         (build_dashboard.py)

The CSV is the hand-off point to your equity report: the report
can load that file instead of re-downloading everything.
"""

import sys
import webbrowser
from pathlib import Path

import pandas as pd

import build_dashboard
from fetch_data import get_stock_data
from metrics import compute_metrics

HERE = Path(__file__).parent
WATCHLIST_FILE = HERE / "watchlist.txt"
OUTPUT_FILE = HERE / "output" / "tsx_dashboard.csv"

PERCENT_COLUMNS = ["Gross Margin", "Op Margin", "Net Margin", "Rev Growth", "ROE", "Div Yield"]


def load_watchlist(path):
    """Return a list of tickers, skipping blank lines and # comments."""
    tickers = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            tickers.append(line.upper())
    return tickers


def format_for_screen(df):
    """Make numbers readable: 0.123 -> '12.3%', missing -> 'n/a'."""
    pretty = df.copy()
    for col in PERCENT_COLUMNS:
        pretty[col] = df[col].map(lambda x: "n/a" if pd.isna(x) else f"{x:.1%}")
    for col in ["Price", "P/E", "Mkt Cap ($B)", "Revenue ($B)"]:
        pretty[col] = df[col].map(lambda x: "n/a" if pd.isna(x) else f"{x:,.2f}")
    pretty["Name"] = df["Name"].str.slice(0, 24)  # keep the table narrow
    return pretty


def main():
    tickers = load_watchlist(WATCHLIST_FILE)
    print(f"Fetching {len(tickers)} tickers from Yahoo Finance...\n")

    rows = []
    for ticker in tickers:
        try:
            raw = get_stock_data(ticker)
            rows.append(compute_metrics(raw))
            print(f"  ok   {ticker}")
        except Exception as error:  # one bad ticker shouldn't stop the rest
            print(f"  FAIL {ticker}: {error}")

    if not rows:
        print("No data fetched. Check your internet connection and tickers.")
        return

    df = pd.DataFrame(rows)

    # Save the raw numbers (not the pretty strings) so other code can use them.
    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print()
    print(format_for_screen(df).to_markdown(index=False))
    print(f"\nSaved to {OUTPUT_FILE.relative_to(HERE)}")
    print("Note: banks don't report gross profit or operating income, so those show n/a.\n")

    # Step 5: make the charts and the web page from the CSV we just saved.
    page = build_dashboard.build()
    if "--no-browser" not in sys.argv:  # skip with: python main.py --no-browser
        webbrowser.open(page.as_uri())  # opens the page in your browser


if __name__ == "__main__":
    main()
