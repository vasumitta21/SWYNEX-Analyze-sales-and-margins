"""Creates output/evidence/summary.png: net sales & gross profit by month, margin % by category,
and the validation results. Run after analyze_sales.py and tests/run_validation.py."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
m = pd.read_csv(OUT / "by-month.csv")
c = pd.read_csv(OUT / "by-category.csv")
val = pd.read_csv(OUT / "validation-results.csv") if (OUT / "validation-results.csv").exists() else None

BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": GRID})

fig = plt.figure(figsize=(12, 6.4), dpi=150)
fig.suptitle("Task 02 - Sales & margins by month and category (synthetic practice data)",
             fontsize=14, fontweight="bold", x=0.04, ha="left", y=0.97)
ns, gp = m.net_sales.sum(), m.gross_profit.sum()
fig.text(0.04, 0.905, f"Net sales {ns:,.0f}   |   Gross profit {gp:,.0f}   |   Margin {gp / ns:.1%}   |   "
         f"{m.valid_transactions.sum()} valid transactions, {m.returned_transactions.sum()} returned "
         f"(return rate {m.returned_transactions.sum() / m.valid_transactions.sum():.1%})", fontsize=10.5, color=INK2)


def tidy(ax):
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


# 1) month: net sales vs gross profit (same unit, one axis)
ax = fig.add_axes([0.06, 0.38, 0.50, 0.44])
x = range(len(m))
w = 0.38
b1 = ax.bar([i - w / 2 - 0.01 for i in x], m.net_sales, w, color=BLUE, label="Net sales")
b2 = ax.bar([i + w / 2 + 0.01 for i in x], m.gross_profit, w, color=ORANGE, label="Gross profit")
for i, r in m.iterrows():
    ax.text(i + w / 2 + 0.01, r.gross_profit + 2500, f"{r.gross_profit / r.net_sales:.1%}",
            ha="center", fontsize=8.5, color=INK2)
ax.set_xticks(list(x), m.month)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:.0f}k"))
ax.set_title("Net sales and gross profit by month (label = margin %)", loc="left", fontsize=11)
ax.legend(frameon=False, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.0))
ax.set_ylim(0, m.net_sales.max() * 1.18)
tidy(ax)

# 2) category: net sales with margin labels
ax2 = fig.add_axes([0.64, 0.38, 0.32, 0.44])
c = c.sort_values("net_sales")
ax2.barh(c.category, c.net_sales, color=BLUE, height=0.55)
for i, r in enumerate(c.itertuples()):
    ax2.text(r.net_sales + 3000, i, f"{r.net_sales / 1000:.0f}k  ·  margin {r.margin_pct:.1%}",
             va="center", fontsize=9, color=INK)
ax2.set_xlim(0, c.net_sales.max() * 1.75)
ax2.set_xticks([])
ax2.set_title("Net sales by category", loc="left", fontsize=11)
for s in ["top", "right", "bottom"]:
    ax2.spines[s].set_visible(False)
ax2.tick_params(length=0)

# 3) validation table
if val is not None:
    tax = fig.add_axes([0.06, 0.03, 0.88, 0.25])
    tax.axis("off")
    tax.set_title("Validation tests", loc="left", fontsize=11, fontweight="bold")
    cells = [[r.test_id, r.test_case.split(" (")[0], r.pass_fail] for r in val.itertuples()]
    t = tax.table(cellText=cells, colLabels=["Test", "Case", "Result"], loc="upper left",
                  colWidths=[0.08, 0.77, 0.15], cellLoc="left")
    t.auto_set_font_size(False)
    t.set_fontsize(10)
    t.scale(1, 1.6)
    for (r, col), cell in t.get_celld().items():
        cell.set_edgecolor(GRID)
        cell.PAD = 0.02
        if r == 0:
            cell.set_text_props(fontweight="bold")
        elif col == 2:
            cell.set_text_props(fontweight="bold", color="#008a17" if cell.get_text().get_text() == "PASS"
                                else "#ec4647")
(OUT / "evidence").mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "evidence" / "summary.png")
print("saved", OUT / "evidence" / "summary.png")
