"""
Validation tests for Task 02 (analyze_sales.py).
Fills output/validation-results.csv (columns of validation-template.csv) and saves
evidence in output/evidence/. Extra test inputs are SYNTHETIC and are created in
tests/synthetic/ (or ./synthetic/ when run from a flat Colab folder).

Usage:  python tests/run_validation.py
"""

import csv
import datetime
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if (HERE.parent / "src").exists() else HERE
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
from analyze_sales import run  # noqa: E402

RAW = next(p for p in [ROOT / "data/raw/retail-sales-raw.csv", HERE / "retail-sales-raw.csv"] if p.exists())
TPL = next((p for p in [ROOT / "data/raw/analysis-template.xlsx", HERE / "analysis-template.xlsx"]
            if p.exists()), None)
OUT = ROOT / "output"
SYN = (ROOT / "tests" / "synthetic") if (ROOT / "tests").exists() else HERE / "synthetic"
EVID = OUT / "evidence"
SYN.mkdir(parents=True, exist_ok=True)
EVID.mkdir(parents=True, exist_ok=True)
HEADER = "order_id,date,region,category,quantity,unit_price,unit_cost,returned\n"
results = []


def record(tid, case, expected, observed, passed, evidence):
    results.append({"test_id": tid, "test_case": case, "expected": expected, "observed": observed,
                    "pass_fail": "PASS" if passed else "FAIL", "evidence": evidence})


def close(a, b, tol=0.01):
    return abs(float(a) - float(b)) <= tol


# ======================= T01 normal input =======================
# Independent re-calculation with plain Python (no pandas, no analysis code)
rows = list(csv.DictReader(open(RAW)))
seen, valid = set(), []
for r in rows:
    key = tuple(r.values())
    if key in seen:
        continue
    seen.add(key)
    try:
        datetime.date.fromisoformat(r["date"])
        float(r["unit_price"])
    except ValueError:
        continue
    valid.append(r)
exp_ns = exp_cost = 0.0
exp_month = {}
for r in valid:
    if r["returned"] == "0":
        q = int(r["quantity"])
        ns, cost = q * float(r["unit_price"]), q * float(r["unit_cost"])
        exp_ns += ns
        exp_cost += cost
        m = exp_month.setdefault(r["date"][:7], [0.0, 0.0])
        m[0] += ns
        m[1] += ns - cost
exp_gp = round(exp_ns - exp_cost, 2)
exp_rr = sum(r["returned"] == "1" for r in valid) / len(valid)

res = run(RAW, EVID / "T01", TPL)
t = res["total"]
bm = res["by_month"].set_index("month")
mc = res["by_month_category"]
month_ok = all(close(bm.loc[k, "net_sales"], v[0]) and close(bm.loc[k, "gross_profit"], v[1])
               for k, v in exp_month.items())
grid_ok = close(mc["net_sales"].sum(), t["net_sales"]) and close(mc["gross_profit"].sum(), t["gross_profit"])
na_rows = res["by_month_region_category"]
na_rows = na_rows[na_rows["margin_pct"] == "N/A"]
passed = (len(valid) == t["valid_transactions"] == 483 and close(exp_ns, t["net_sales"])
          and close(exp_gp, t["gross_profit"]) and close(exp_rr, t["return_rate"], 1e-4)
          and month_ok and grid_ok and (EVID / "T01" / "sales-margin-analysis.xlsx").exists())
record("T01", "Normal input: retail-sales-raw.csv (525 rows)",
       f"Independent recalculation: {len(valid)} valid rows, net sales {exp_ns:,.2f}, gross profit "
       f"{exp_gp:,.2f}, return rate {exp_rr:.4f}; each month matches; month x category grid sums to "
       f"the overall total; workbook created",
       f"valid={t['valid_transactions']}, net sales={t['net_sales']:,.2f}, gross profit="
       f"{t['gross_profit']:,.2f}, margin={t['margin_pct']}, return rate={t['return_rate']}, "
       f"months match={month_ok}, grid total matches={grid_ok}, zero-sales groups shown as N/A="
       f"{len(na_rows)} ({', '.join(na_rows.month + ' ' + na_rows.region + ' ' + na_rows.category)})",
       passed, "output/evidence/T01/ (CSVs + workbook); workbook Reconciliation sheet shows PASS checks")

# ======================= T02 missing or empty input =======================
obs, ok = [], True
(SYN / "synthetic-header-only.csv").write_text(HEADER)
r2 = run(SYN / "synthetic-header-only.csv", EVID / "T02_header_only", TPL)
t2 = r2["total"]
obs.append(f"header-only -> valid={t2['valid_transactions']}, net sales={t2['net_sales']}, "
           f"margin={t2['margin_pct']}, return rate={t2['return_rate']}, workbook created="
           f"{(EVID / 'T02_header_only' / 'sales-margin-analysis.xlsx').exists()}")
ok &= (t2["valid_transactions"] == 0 and t2["net_sales"] == 0 and t2["margin_pct"] == "N/A"
       and t2["return_rate"] == "N/A")
(SYN / "synthetic-empty-0-bytes.csv").write_text("")
for label, p, exc in [("0-byte file", SYN / "synthetic-empty-0-bytes.csv", ValueError),
                      ("missing file", SYN / "does-not-exist.csv", FileNotFoundError)]:
    try:
        run(p, EVID / "T02_should_not_exist", TPL)
        obs.append(f"{label} -> no error (unexpected)")
        ok = False
    except exc as e:
        obs.append(f"{label} -> {type(e).__name__}: {e.args[0].split(':')[0]}")
ok &= not (EVID / "T02_should_not_exist").exists()
(EVID / "T02-observed.txt").write_text("\n".join(obs) + "\n")
record("T02", "Missing or empty input (header-only, 0-byte file, file not found)",
       "Header-only: 0 valid rows, net sales 0, margin N/A and return rate N/A (no divide-by-zero crash). "
       "0-byte: clear ValueError. Missing: clear FileNotFoundError. No output for failed runs",
       "; ".join(obs), ok, "output/evidence/T02-observed.txt; tests/synthetic/synthetic-header-only.csv")

# ======================= T03 constraint violation =======================
syn = [
    "SYN-01,2026-01-05,North,Office,2,100,60,0",   # valid: net sales 200, profit 80
    "SYN-01,2026-01-05,North,Office,2,100,60,0",   # exact duplicate -> removed
    "SYN-02,2026-01-10,North,Office,1,100,70,1",   # returned -> 0 sales, counts in return rate
    "SYN-03,2026-02-01,South,Home,3,50,20,1",      # only Feb/Home row and returned -> sales 0 -> margin N/A
    "SYN-04,2026-02-30,South,Home,2,50,20,0",      # impossible date -> excluded
    "SYN-05,2026-02-03,South,Home,2,,20,0",        # missing price -> excluded
    "SYN-06,2026-01-15,West,Office,-1,100,60,0",   # negative quantity -> excluded
]
(SYN / "synthetic-constraint-violations.csv").write_text(HEADER + "\n".join(syn) + "\n")
r3 = run(SYN / "synthetic-constraint-violations.csv", EVID / "T03", TPL)
g = r3["by_month_category"].set_index(["month", "category"])
jan, feb = g.loc[("2026-01", "Office")], g.loc[("2026-02", "Home")]
t3 = r3["total"]
ok = (t3["valid_transactions"] == 3 and len(r3["duplicates"]) == 1 and len(r3["quarantine"]) == 3
      and close(jan.net_sales, 200) and close(jan.gross_profit, 80) and close(jan.margin_pct, 0.4, 1e-4)
      and close(jan.return_rate, 0.5, 1e-4) and feb.net_sales == 0 and feb.margin_pct == "N/A"
      and close(feb.return_rate, 1.0, 1e-4) and close(t3["net_sales"], 200)
      and close(t3["return_rate"], 0.6667, 1e-4))
record("T03", "Constraint violation (7 synthetic rows: duplicate, returned, bad date, missing price, "
              "negative quantity, zero net sales)",
       "valid=3, duplicates=1, excluded=3; 2026-01 Office: net sales 200, gross profit 80, margin 40.0%, "
       "return rate 50% (1 of 2); 2026-02 Home: net sales 0, margin N/A, return rate 100%; "
       "total net sales 200, return rate 66.7%",
       f"valid={t3['valid_transactions']}, duplicates={len(r3['duplicates'])}, excluded="
       f"{len(r3['quarantine'])} ({', '.join(r3['quarantine'].order_id + ': ' + r3['quarantine'].reason)}); "
       f"2026-01 Office: net sales {jan.net_sales}, gross profit {jan.gross_profit}, margin {jan.margin_pct}, "
       f"return rate {jan.return_rate}; 2026-02 Home: net sales {feb.net_sales}, margin {feb.margin_pct}, "
       f"return rate {feb.return_rate}; total net sales {t3['net_sales']}, return rate {t3['return_rate']}",
       ok, "output/evidence/T03/by-month-category.csv; tests/synthetic/synthetic-constraint-violations.csv")

out = pd.DataFrame(results)
out.to_csv(OUT / "validation-results.csv", index=False)
for r in results:
    print(f"{r['test_id']}  {r['pass_fail']}  {r['test_case']}\n    observed: {r['observed']}\n")
