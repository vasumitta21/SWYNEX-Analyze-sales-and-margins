# SWYNEX-Analyze-sales-and-margins

**SWYNEX Data Analyst Internship · Task 02: Analyze sales and margins**

**Prepared by:** Vasumitta Raja · **Intern ID:** SWX-2026-005098

This is a simulated retail profitability project. All data is **synthetic practice data** supplied by SWYNEX. It is not real customer data.
Task 01 (cleaning): [SWYNEX-Clean-transaction-records](https://github.com/vasumitta21/SWYNEX-Clean-transaction-records)

![Summary](output/evidence/summary.png)

## Main deliverables

| File | What it is |
|---|---|
| **`output/sales-margin-analysis.xlsx`** | **Analysis workbook.** Built on the supplied `analysis-template.xlsx`, and every KPI cell is a live Excel formula |
| **`output/findings.md`** | **Findings:** 5 numerical findings |
| `output/validation-results.csv` | The 3 validation tests (filled template) |
| `output/by-month.csv`, `by-category.csv`, `by-month-category.csv`, `by-region.csv`, `by-month-region-category.csv` | The same results as plain CSV files |
| `output/excluded-*.csv` | Rows left out of the analysis, with reasons |

### Workbook sheets
`Findings` · `Analysis` (the SWYNEX template: month × region × category) · `By Month` · `By Category` · `By Month x Category` · `By Region` · `Reconciliation` · `Data` (483 clean rows) · `Notes`

## Results

| | Value |
|---|---|
| Valid transactions analysed | 483 (from 525 raw: 25 duplicates and 17 invalid rows removed in Task 01) |
| Returned transactions (excluded from sales & cost) | 39 |
| **Net sales** | **699,180.00** |
| **Gross profit** | **244,662.88** |
| Gross margin | 35.0% |
| Return rate | 8.1% (39 / 483) |

**By month**

| Month | Net sales | Gross profit | Margin | Return rate |
|---|---|---|---|---|
| 2026-01 | 122,380 | 43,818.59 | 35.8% | 8.3% |
| 2026-02 | 138,590 | 51,457.25 | 37.1% | 11.7% |
| 2026-03 | 150,400 | 49,831.21 | 33.1% | 6.5% |
| 2026-04 | 140,890 | 47,995.62 | 34.1% | 10.0% |
| 2026-05 | 146,920 | 51,560.21 | 35.1% | 4.0% |

**By category**

| Category | Net sales | Gross profit | Margin | Return rate |
|---|---|---|---|---|
| Home | 190,450 | 68,606.18 | 36.0% | 6.4% |
| Electronics | 180,580 | 64,139.99 | 35.5% | 10.1% |
| Office | 172,420 | 58,465.05 | 33.9% | 6.0% |
| Accessories | 155,730 | 53,451.66 | 34.3% | 9.7% |

The month × category table (20 rows) is in the workbook (`By Month x Category`) and in `output/by-month-category.csv`.

## Findings

1. **Overall margin is 35.0%.** Net sales are 699,180 and gross profit is 244,662.88, across 483 valid transactions. 39 of these were returned (8.1%).
2. **March sold the most but earned the lowest margin.** March 2026 had the highest net sales (150,400) but the lowest margin (33.1%). February had the best margin (37.1%), and January had the lowest sales (122,380).
3. **Home is the biggest category,** with 190,450 net sales (27.2% of the total) and the highest margin (36.0%). Office has the lowest margin (33.9%). All category margins are within about 2 percentage points of each other.
4. **Returns change a lot from month to month.** February had the highest return rate (11.7%, 11 of 94) and May the lowest (4.0%, 4 of 101).
5. **South is the weakest region.** West has the highest net sales (195,320). South has the lowest net sales (142,400) and also the lowest margin (33.6%).

Extra note: one group, **2026-02 / East / Accessories**, has net sales of 0 because all its transactions were returned. Its margin is shown as **N/A** instead of a divide-by-zero error.

## Tools and setup

- Python 3.10+, **pandas**, **openpyxl** (Excel workbook), **matplotlib** (summary picture)
- `pip install -r requirements.txt`
- Also run in **Google Colab** (notebook: `run_analysis.ipynb`)

## How to reproduce

```bash
python src/analyze_sales.py          # cleans the raw file, writes the workbook, CSVs and findings to output/
python tests/run_validation.py       # runs T01-T03, writes output/validation-results.csv + evidence
python src/make_summary_image.py     # creates output/evidence/summary.png
```

## Original-to-output workflow

1. **Input.** `data/raw/retail-sales-raw.csv` (525 rows, never modified).
2. **Clean (Task 01 rules, `src/clean_transactions.py`).** Remove 25 exact duplicates (first copy kept). Exclude 17 rows: 10 invalid dates, 8 missing unit_price (1 row had both). That leaves 483 valid rows.
3. **Add KPIs per row.** `month = YYYY-MM`; `net_sales = quantity × unit_price`; `cost = quantity × unit_cost`; `gross_profit = net_sales − cost`. All three are 0 when `returned = 1`.
4. **Group** by month, region and category, and by month × category, month, category and region:
   - `margin_pct = gross_profit / net_sales`, shown as **N/A** if net sales = 0
   - `return_rate = returned valid transactions / all valid transactions` (counts)
5. **Workbook.** The 483 rows go to the `Data` sheet. Every summary cell is a `SUMIFS`/`COUNTIFS` formula over that sheet, so the workbook recalculates if the data changes.
6. **Reconcile.** The `Reconciliation` sheet checks that valid + duplicates + quarantined = 525, and that the net sales and gross profit totals agree across the Data, Analysis and Month × Category sheets. Every check shows **PASS**.

## Assumptions

| # | Assumption | Why |
|---|---|---|
| A1 | The Task 01 clean rows are the input (483 rows) | Required by the KPI sheet: "Use cleaned rows from Task 01" |
| A2 | Returned rows (`returned = 1`) count as 0 sales and 0 cost, but are still counted in the return rate | Learning guide step 1 and the KPI definitions |
| A3 | Return rate is based on **transaction counts**, not values | KPI definition |
| A4 | Margin is N/A when net sales = 0 | KPI definition (zero-denominator handling) |
| A5 | Month = calendar month taken from the ISO date | The data covers Jan–May 2026 only |
| A6 | The Analysis sheet lists only month/region/category groups that have at least one valid transaction (79 of 80) | An empty group has no transactions to report |
| A7 | No currency is stated, so amounts are plain numbers | The source does not give a currency |

## Validation

| Test | Case | Expected | Observed | Result |
|---|---|---|---|---|
| T01 | Normal input (supplied raw file) | Separate plain-Python recalculation: 483 rows, net sales 699,180.00, gross profit 244,662.88, return rate 0.0807; every month matches; month × category sums to the total | Exactly as expected; 1 zero-sales group shown as N/A | PASS |
| T02 | Missing or empty input | Header-only file → 0 rows, net sales 0, margin and return rate N/A, no crash; 0-byte and missing files → clear errors | As expected | PASS |
| T03 | Constraint violation (7 synthetic rows) | 3 valid rows; Jan Office: sales 200, profit 80, margin 40%, return rate 50%; Feb Home: sales 0 → margin N/A, return rate 100% | As expected | PASS |

Full expected/observed text: `output/validation-results.csv`. Evidence: `output/evidence/`.
The workbook formulas were also recalculated with LibreOffice: **1,927 formulas, 0 errors** (`output/evidence/workbook-formula-check.json`), and every workbook value matched the Python results.
Synthetic test inputs are in `tests/synthetic/` and are named `synthetic-*`.

## Limitations

- **The 17 excluded rows are not in the totals.** True sales may be higher once the source fixes them (8 rows have no price, so their value is unknown).
- **Only 5 months of data** (Jan–May 2026), so the month findings show short-term movement, not seasonality.
- **Small groups are noisy.** Some month × region × category groups have only 2–5 transactions (32 of 79 groups), so their margins and return rates can swing a lot (for example, 2026-02 East Accessories is N/A).
- **Returns are treated as full returns** (the whole line is excluded). The data has no partial-return or refund amounts.
- If the workbook is regenerated with Python (for example, in Colab), the formulas calculate when it's opened in Excel or Google Sheets. Some file previewers show blank cells until then.
