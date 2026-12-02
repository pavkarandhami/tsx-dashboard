"""
build_dashboard.py — turns the CSV into charts and a web page.

Reads:   output/tsx_dashboard.csv   (made by main.py)
Writes:  output/charts/*.png        (images to paste into your report)
         output/dashboard.html      (open in any browser)

You can run it on its own:   python build_dashboard.py
but main.py also runs it automatically at the end.
"""

import base64
import html
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files, not a pop-up window
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).parent
CSV_FILE = HERE / "output" / "tsx_dashboard.csv"
CHART_DIR = HERE / "output" / "charts"
HTML_FILE = HERE / "output" / "dashboard.html"

# ---- Colours (picked to be readable for colour-blind viewers) ----
BLUE = "#2a78d6"     # banks
ORANGE = "#eb6834"   # everyone else
AQUA = "#1baf7a"
INK = "#0b0b0b"
MUTED = "#52514e"
GRID = "#e4e3df"

plt.rcParams.update({
    "font.size": 10,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "figure.dpi": 150,
})


def short(ticker):
    """RY.TO -> RY  (shorter labels on charts)."""
    return ticker.replace(".TO", "")


def is_bank(row):
    """Banks don't report gross profit, so their gross margin is blank."""
    return pd.isna(row["Gross Margin"])


def save(fig, name):
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    path = CHART_DIR / name
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def legend_banks_vs_others(ax):
    from matplotlib.patches import Patch
    ax.legend(
        handles=[Patch(color=BLUE, label="Banks"), Patch(color=ORANGE, label="Other companies")],
        frameon=False, loc="lower right",
    )


# ---------------------------------------------------------------- charts

def chart_pe(df):
    """Horizontal bars: P/E for every stock, highest at the top."""
    data = df.dropna(subset=["P/E"]).sort_values("P/E")
    colours = [BLUE if is_bank(r) else ORANGE for _, r in data.iterrows()]

    fig, ax = plt.subplots(figsize=(7, 0.45 * len(data) + 1))
    bars = ax.barh(data["Ticker"].map(short), data["P/E"], color=colours, height=0.6)
    ax.bar_label(bars, fmt="%.1f", padding=4, color=INK, fontsize=9)
    ax.set_title("P/E ratio (price ÷ trailing earnings)", loc="left", color=INK, fontweight="bold")
    ax.set_xlabel("Times earnings")
    ax.grid(axis="y", visible=False)
    legend_banks_vs_others(ax)
    return save(fig, "pe_by_stock.png")


def chart_margin_vs_growth(df):
    """Scatter: profitability (x) against growth (y). Top-right = best of both."""
    data = df.dropna(subset=["Net Margin", "Rev Growth"])
    fig, ax = plt.subplots(figsize=(7, 5))
    placed = []  # points already labelled, so close neighbours don't overlap
    for _, r in data.iterrows():
        x, y = r["Net Margin"] * 100, r["Rev Growth"] * 100
        colour = BLUE if is_bank(r) else ORANGE
        ax.scatter(x, y, s=70, color=colour, edgecolor="white", linewidth=1.5, zorder=3)
        crowded = any(abs(x - px) < 3 and abs(y - py) < 3 for px, py in placed)
        offset = (7, -12) if crowded else (7, 4)  # put the label below if crowded
        ax.annotate(short(r["Ticker"]), (x, y), textcoords="offset points",
                    xytext=offset, fontsize=9, color=INK)
        placed.append((x, y))
    ax.set_title("Net margin vs revenue growth", loc="left", color=INK, fontweight="bold")
    ax.set_xlabel("Net margin (%)  →  more profitable")
    ax.set_ylabel("Revenue growth (%)  →  growing faster")
    legend_banks_vs_others(ax)
    ax.legend_.set_loc("upper right")  # the empty corner of this chart
    return save(fig, "margin_vs_growth.png")


def chart_margin_breakdown(df):
    """Grouped bars: gross / operating / net margin for non-bank companies."""
    data = df[~df.apply(is_bank, axis=1)].sort_values("Net Margin", ascending=False)
    labels = data["Ticker"].map(short).tolist()
    x = range(len(labels))
    width = 0.26

    fig, ax = plt.subplots(figsize=(10, 4))
    series = [("Gross Margin", "Gross", BLUE), ("Op Margin", "Operating", ORANGE),
              ("Net Margin", "Net", AQUA)]
    for i, (col, label, colour) in enumerate(series):
        ax.bar([p + (i - 1) * (width + 0.02) for p in x], data[col] * 100,
               width=width, color=colour, label=label)
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("% of revenue")
    ax.set_title("Where each dollar of revenue goes (non-banks)", loc="left",
                 color=INK, fontweight="bold")
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, ncol=3, loc="upper right")
    return save(fig, "margin_breakdown.png")


def chart_banks(df):
    """Three small side-by-side panels comparing just the banks."""
    banks = df[df.apply(is_bank, axis=1)]
    if banks.empty:
        return None
    labels = banks["Ticker"].map(short)
    panels = [("P/E", "P/E", "%.1f", 1), ("ROE", "ROE (%)", "%.1f%%", 100),
              ("Net Margin", "Net margin (%)", "%.1f%%", 100),
              ("Rev Growth", "Revenue growth (%)", "%.1f%%", 100)]

    fig, axes = plt.subplots(2, 2, figsize=(10, 6))
    axes = axes.flatten()
    for ax, (col, title, fmt, scale) in zip(axes, panels):
        bars = ax.bar(labels, banks[col] * scale, color=BLUE, width=0.55)
        ax.bar_label(bars, fmt=fmt, padding=3, fontsize=9, color=INK)
        ax.set_title(title, loc="left", color=INK, fontsize=10, fontweight="bold")
        ax.grid(axis="x", visible=False)
        ax.margins(y=0.18)
    fig.suptitle("Banks side by side", x=0.01, ha="left", fontweight="bold", color=INK)
    fig.tight_layout()
    return save(fig, "bank_comparison.png")


# ---------------------------------------------------------------- web page

COLUMNS = [  # (column, how to show it, shade the cell?)
    ("Ticker", "{}", False),
    ("Name", "{}", False),
    ("Price", "${:,.2f}", False),
    ("Mkt Cap ($B)", "{:,.1f}", True),
    ("P/E", "{:.1f}", True),
    ("Gross Margin", "{:.1%}", True),
    ("Op Margin", "{:.1%}", True),
    ("Net Margin", "{:.1%}", True),
    ("Rev Growth", "{:.1%}", True),
    ("ROE", "{:.1%}", True),
    ("Div Yield", "{:.1%}", True),
    ("Revenue ($B)", "{:,.1f}", True),
    ("Fin. Currency", "{}", False),
    ("FY End", "{}", False),
]


def cell_shade(value, low, high):
    """0 (lowest in column) .. 1 (highest) -> how dark the blue tint is."""
    if pd.isna(value) or high == low:
        return 0
    return (value - low) / (high - low)


def build_table(df):
    head = "".join(f"<th>{html.escape(c)}</th>" for c, _, _ in COLUMNS)
    rows = []
    for _, r in df.iterrows():
        cells = []
        for col, fmt, shade in COLUMNS:
            v = r[col]
            text = "n/a" if pd.isna(v) else fmt.format(v)
            style = ""
            if shade and not pd.isna(v):
                level = cell_shade(v, df[col].min(), df[col].max())
                style = f' style="--level:{level:.2f}"'
            cls = "num shade" if shade else ("num" if col == "Price" else "")
            cells.append(f'<td class="{cls}"{style}>{html.escape(str(text))}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def embed(path):
    """Put the PNG inside the HTML so the page is one portable file."""
    data = base64.b64encode(path.read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{path.stem.replace("_", " ")}">'


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TSX Dashboard</title>
<style>
:root {{ --bg:#fcfcfb; --card:#ffffff; --ink:#0b0b0b; --muted:#52514e; --line:#e4e3df; --tint:42,120,214; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg:#1a1a19; --card:#232322; --ink:#f0efec; --muted:#c3c2b7; --line:#3a3a38; --tint:57,135,229; }}
}}
body {{ margin:0; background:var(--bg); color:var(--ink);
       font:14px/1.5 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }}
main {{ max-width:1100px; margin:0 auto; padding:24px 16px 48px; }}
h1 {{ margin:0 0 4px; font-size:24px; }}
h2 {{ font-size:16px; margin:32px 0 8px; }}
p.sub {{ margin:0 0 20px; color:var(--muted); }}
.scroll {{ overflow-x:auto; background:var(--card); border:1px solid var(--line); border-radius:8px; }}
table {{ border-collapse:collapse; width:100%; min-width:1100px; }}
th, td {{ padding:8px 10px; border-bottom:1px solid var(--line); text-align:left; white-space:nowrap; }}
th {{ font-size:12px; color:var(--muted); font-weight:600; }}
td.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
td.shade {{ background:rgba(var(--tint), calc(var(--level) * 0.35)); }}
tr:last-child td {{ border-bottom:0; }}
.charts {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(420px, 1fr)); gap:16px; }}
.charts figure {{ margin:0; background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px; }}
.charts img {{ width:100%; height:auto; display:block; }}
.charts figure.wide {{ grid-column:1 / -1; }}
.charts figure.wide img {{ max-width:900px; margin:0 auto; }}
@media (max-width:500px) {{ .charts {{ grid-template-columns:1fr; }} }}
ul.notes {{ color:var(--muted); padding-left:18px; }}
</style></head>
<body><main>
<h1>TSX Dashboard</h1>
<p class="sub">{count} stocks · data from Yahoo Finance · darker blue = higher value within that column</p>
<div class="scroll">{table}</div>
<h2>Charts</h2>
<div class="charts">{charts}</div>
<h2>Reading notes</h2>
<ul class="notes">
<li>Banks don't report gross profit or operating income, so those cells show n/a.</li>
<li>Fiscal years end on different dates; see the FY End column.</li>
<li>Prices are CAD. Some companies (e.g. Shopify) report financials in USD; see Fin. Currency. Ratios are unaffected.</li>
<li>ROE = net income ÷ shareholders' equity (latest fiscal year). Div Yield = yearly dividend ÷ price.</li>
<li>The chart images are also saved in output/charts/ for your report.</li>
</ul>
</main></body></html>
"""


def build():
    df = pd.read_csv(CSV_FILE)
    chart_paths = [chart_pe(df), chart_margin_vs_growth(df),
                   chart_margin_breakdown(df), chart_banks(df)]
    chart_paths = [p for p in chart_paths if p is not None]

    # The two wider charts get a full row each so they aren't squashed.
    wide = {"margin_breakdown", "bank_comparison"}
    charts_html = "".join(
        f'<figure class="{"wide" if p.stem in wide else ""}">{embed(p)}</figure>'
        for p in chart_paths
    )
    HTML_FILE.write_text(PAGE.format(count=len(df), table=build_table(df), charts=charts_html))

    print(f"Charts saved to {CHART_DIR.relative_to(HERE)}/")
    print(f"Web page saved to {HTML_FILE.relative_to(HERE)}  (double-click it to open)")
    return HTML_FILE


if __name__ == "__main__":
    build()
