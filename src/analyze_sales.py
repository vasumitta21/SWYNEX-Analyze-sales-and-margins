"""
SWYNEX Data Analyst Internship - Task 02: Analyze sales and margins
(Simulated retail profitability project - all data is synthetic practice data.)

Workflow (original -> output)
-----------------------------
1. Read data/raw/retail-sales-raw.csv (never modified).
2. Clean it with the Task 01 rules (clean_transactions.py): remove exact duplicates,
   quarantine invalid dates / missing prices / other constraint failures.
3. Add month (YYYY-MM) and the KPI columns for each valid row:
       net_sales    = quantity x unit_price   (0 when returned = 1)
       cost         = quantity x unit_cost    (0 when returned = 1)
       gross_profit = net_sales - cost
4. Group by month, region and category:
       margin_pct  = gross_profit / net_sales   ("N/A" when net_sales = 0)
       return_rate = returned valid transactions / all valid transactions
5. Write the analysis workbook (Excel, with live formulas), summary CSVs and findings.

Usage
-----
    python src/analyze_sales.py                         # default paths
    python src/analyze_sales.py <input.csv> <output_folder>
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_transactions import clean  # noqa: E402  (Task 01 cleaning rules)


# ----------------------------------------------------------------------------- KPIs
def add_kpis(clean_df: pd.DataFrame) -> pd.DataFrame:
    df = clean_df[["order_id", "date", "region", "category", "quantity",
                   "unit_price", "unit_cost", "returned"]].copy()
    df.insert(2, "month", df["date"].str[:7])
    kept = df["returned"] == 0
    df["net_sales"] = (df["quantity"] * df["unit_price"]).where(kept, 0.0)
    df["cost"] = (df["quantity"] * df["unit_cost"]).where(kept, 0.0).round(2)
    df["gross_profit"] = (df["net_sales"] - df["cost"]).round(2)
    return df


def summarise(df: pd.DataFrame, keys):
    """Net sales, cost, gross profit, margin %, transaction counts and return rate per group."""
    if isinstance(keys, str):
        keys = [keys]
    g = df.groupby(keys).agg(net_sales=("net_sales", "sum"), cost=("cost", "sum"),
                             gross_profit=("gross_profit", "sum"),
                             valid_transactions=("order_id", "count"),
                             returned_transactions=("returned", "sum")).reset_index()
    g["cost"] = g["cost"].round(2)
    g["gross_profit"] = g["gross_profit"].round(2)
    g["margin_pct"] = [round(gp / ns, 4) if ns != 0 else "N/A"
                       for gp, ns in zip(g["gross_profit"], g["net_sales"])]
    g["return_rate"] = [round(r / n, 4) if n != 0 else "N/A"
                        for r, n in zip(g["returned_transactions"], g["valid_transactions"])]
    return g


def totals(df: pd.DataFrame) -> dict:
    ns, gp = float(df["net_sales"].sum()), round(float(df["gross_profit"].sum()), 2)
    n, r = len(df), int(df["returned"].sum())
    return {"net_sales": ns, "cost": round(float(df["cost"].sum()), 2), "gross_profit": gp,
            "margin_pct": round(gp / ns, 4) if ns else "N/A",
            "valid_transactions": n, "returned_transactions": r,
            "return_rate": round(r / n, 4) if n else "N/A"}


def analyse(raw: pd.DataFrame) -> dict:
    clean_df, quarantine, duplicates, log = clean(raw)
    df = add_kpis(clean_df)
    return {
        "rows": df, "quarantine": quarantine, "duplicates": duplicates,
        "clean_log": pd.DataFrame(log, columns=["check", "value", "details"]),
        "raw_rows": len(raw),
        "total": totals(df),
        "by_month": summarise(df, "month"),
        "by_category": summarise(df, "category"),
        "by_region": summarise(df, "region"),
        "by_month_category": summarise(df, ["month", "category"]),
        "by_month_region_category": summarise(df, ["month", "region", "category"]),
    }


# ----------------------------------------------------------------------------- findings
def findings(res: dict) -> list:
    t, m, c, r = res["total"], res["by_month"], res["by_category"], res["by_region"]
    if t["valid_transactions"] == 0:
        return ["No valid transactions in the input, so there are no findings."]
    num = lambda s: s[s["margin_pct"] != "N/A"]  # noqa: E731
    best_m, worst_m = m.loc[m.net_sales.idxmax()], m.loc[m.net_sales.idxmin()]
    best_c = c.loc[c.net_sales.idxmax()]
    mc = num(c).astype({"margin_pct": float})
    hi_mc, lo_mc = mc.loc[mc.margin_pct.idxmax()], mc.loc[mc.margin_pct.idxmin()]
    rr = m.astype({"return_rate": float})
    hi_rr, lo_rr = rr.loc[rr.return_rate.idxmax()], rr.loc[rr.return_rate.idxmin()]
    mm = num(m).astype({"margin_pct": float})
    hi_mm, lo_mm = mm.loc[mm.margin_pct.idxmax()], mm.loc[mm.margin_pct.idxmin()]
    rg = num(r).astype({"margin_pct": float})
    lo_rg = rg.loc[rg.margin_pct.idxmin()]
    pct = lambda x: f"{float(x) * 100:.1f}%"  # noqa: E731
    return [
        f"Overall: net sales {t['net_sales']:,.0f}, gross profit {t['gross_profit']:,.2f}, "
        f"gross margin {pct(t['margin_pct'])}, across {t['valid_transactions']} valid transactions "
        f"({t['returned_transactions']} returned, return rate {pct(t['return_rate'])}).",
        f"Best month for sales was {best_m.month} ({best_m.net_sales:,.0f}); the weakest was "
        f"{worst_m.month} ({worst_m.net_sales:,.0f}). Highest margin month: {hi_mm.month} "
        f"({pct(hi_mm.margin_pct)}); lowest: {lo_mm.month} ({pct(lo_mm.margin_pct)})"
        + (" - so the best sales month was also the lowest-margin month." if lo_mm.month == best_m.month
           else "."),
        f"{best_c.category} is the largest category ({best_c.net_sales:,.0f} net sales, "
        f"{pct(best_c.net_sales / t['net_sales'])} of total). Category margins are close: "
        f"{hi_mc.category} highest at {pct(hi_mc.margin_pct)}, {lo_mc.category} lowest at "
        f"{pct(lo_mc.margin_pct)}.",
        f"Return rate was highest in {hi_rr.month} ({pct(hi_rr.return_rate)}, "
        f"{int(hi_rr.returned_transactions)} of {int(hi_rr.valid_transactions)}) and lowest in "
        f"{lo_rr.month} ({pct(lo_rr.return_rate)}, {int(lo_rr.returned_transactions)} of "
        f"{int(lo_rr.valid_transactions)}).",
        f"By region, {r.loc[r.net_sales.idxmax()].region} has the highest net sales "
        f"({r.net_sales.max():,.0f}) and {r.loc[r.net_sales.idxmin()].region} the lowest "
        f"({r.net_sales.min():,.0f}); {lo_rg.region} also has the lowest regional margin "
        f"({pct(lo_rg.margin_pct)})." if lo_rg.region == r.loc[r.net_sales.idxmin()].region else
        f"By region, {r.loc[r.net_sales.idxmax()].region} has the highest net sales "
        f"({r.net_sales.max():,.0f}) and {r.loc[r.net_sales.idxmin()].region} the lowest "
        f"({r.net_sales.min():,.0f}); the lowest regional margin is {lo_rg.region} ({pct(lo_rg.margin_pct)}).",
    ]


# ----------------------------------------------------------------------------- workbook
def write_workbook(res: dict, template: Path, out_path: Path):
    from openpyxl import load_workbook, Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    F = "Arial"
    bold, normal = Font(name=F, bold=True), Font(name=F)
    head_fill = PatternFill("solid", start_color="DDE6F2")
    title_font = Font(name=F, bold=True, size=13)
    MONEY, PCT, INT = "#,##0.00", "0.0%", "0"

    wb = load_workbook(template) if template and template.exists() else Workbook()
    df = res["rows"]
    n = len(df)
    last = max(n + 1, 2)  # last data row on the Data sheet

    # ---------- Data sheet: one row per valid transaction, KPI columns are formulas
    ds = wb.create_sheet("Data")
    cols = ["order_id", "date", "month", "region", "category", "quantity", "unit_price",
            "unit_cost", "returned", "net_sales", "cost", "gross_profit"]
    ds.append(cols)
    for i, row in enumerate(df.itertuples(index=False), start=2):
        ds.append([row.order_id, row.date, row.month, row.region, row.category,
                   int(row.quantity), float(row.unit_price), float(row.unit_cost), int(row.returned),
                   f"=IF(I{i}=0,F{i}*G{i},0)", f"=ROUND(IF(I{i}=0,F{i}*H{i},0),2)", f"=J{i}-K{i}"])
        for col in "GHJKL":
            ds[f"{col}{i}"].number_format = MONEY
    rng = lambda c: f"Data!${c}$2:${c}${last}"  # noqa: E731

    def style_header(ws, row, ncols):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=row, column=c)
            cell.font, cell.fill = bold, head_fill

    style_header(ds, 1, len(cols))
    ds.freeze_panes = "A2"

    def kpi_row(ws, r, crit, first_kpi_col):
        """Writes net_sales, gross_profit, margin_pct, return_rate formulas starting at first_kpi_col.
        crit = list of (Data column letter, cell holding the value)."""
        c = "".join(f",{rng(col)},{ref}" for col, ref in crit)
        L = [get_column_letter(first_kpi_col + k) for k in range(4)]
        ws[f"{L[0]}{r}"] = f"=SUMIFS({rng('J')}{c})"
        ws[f"{L[1]}{r}"] = f"=SUMIFS({rng('L')}{c})"
        ws[f"{L[2]}{r}"] = f'=IF({L[0]}{r}=0,"N/A",{L[1]}{r}/{L[0]}{r})'
        cnt = f"COUNTIFS({rng('A')},\"<>\"{c})" if crit else f"COUNTA({rng('A')})"
        ret = f"COUNTIFS({rng('I')},1{c})"
        ws[f"{L[3]}{r}"] = f'=IF({cnt}=0,"N/A",{ret}/{cnt})'
        for k, fmt in zip(L, [MONEY, MONEY, PCT, PCT]):
            ws[f"{k}{r}"].number_format = fmt
            ws[f"{k}{r}"].font = normal

    # ---------- Template sheet -> "Analysis" (month x region x category), template layout kept
    an = wb["Template"] if "Template" in wb.sheetnames else wb.active
    an.title = "Analysis"
    an["A1"] = "SWYNEX TECHNOLOGIES | ANALYSIS TEMPLATE"
    an["A1"].font = title_font
    an["A2"] = ("Net sales & gross profit by month, region and category (synthetic practice data). "
                "All KPI cells are formulas over the Data sheet.")
    an["A2"].font = Font(name=F, italic=True, size=9)
    hdr = ["month", "region", "category", "net_sales", "gross_profit", "margin_pct", "return_rate"]
    for j, h in enumerate(hdr, 1):
        an.cell(row=3, column=j, value=h)
    style_header(an, 3, 7)
    g = res["by_month_region_category"]
    r = 4
    for row in g.itertuples(index=False):
        an[f"A{r}"], an[f"B{r}"], an[f"C{r}"] = row.month, row.region, row.category
        for c in "ABC":
            an[f"{c}{r}"].font = normal
        kpi_row(an, r, [("C", f"A{r}"), ("D", f"B{r}"), ("E", f"C{r}")], 4)
        r += 1
    an[f"A{r}"], an[f"A{r}"].font = "TOTAL", bold
    an[f"D{r}"] = f"=SUM(D4:D{r - 1})" if r > 4 else 0
    an[f"E{r}"] = f"=SUM(E4:E{r - 1})" if r > 4 else 0
    an[f"F{r}"] = f'=IF(D{r}=0,"N/A",E{r}/D{r})'
    an[f"G{r}"] = f'=IF(COUNTA({rng("A")})=0,"N/A",COUNTIFS({rng("I")},1)/COUNTA({rng("A")}))'
    for c, fmt in zip("DEFG", [MONEY, MONEY, PCT, PCT]):
        an[f"{c}{r}"].number_format, an[f"{c}{r}"].font = fmt, bold
    an_total_row = r
    an.freeze_panes = "A4"

    # ---------- simple summary sheets
    def summary_sheet(title, key_cols, data, data_cols):
        ws = wb.create_sheet(title)
        ws["A1"], ws["A1"].font = title, title_font
        h = key_cols + ["net_sales", "gross_profit", "margin_pct", "return_rate"]
        for j, x in enumerate(h, 1):
            ws.cell(row=3, column=j, value=x)
        style_header(ws, 3, len(h))
        rr = 4
        for row in data[key_cols].itertuples(index=False):
            for j, v in enumerate(row, 1):
                ws.cell(row=rr, column=j, value=v).font = normal
            crit = [(dc, f"{get_column_letter(j)}{rr}") for j, dc in enumerate(data_cols, 1)]
            kpi_row(ws, rr, crit, len(key_cols) + 1)
            rr += 1
        ws.cell(row=rr, column=1, value="TOTAL").font = bold
        k = len(key_cols)
        a, b, cpct, d = (get_column_letter(k + i) for i in range(1, 5))
        ws[f"{a}{rr}"] = f"=SUM({a}4:{a}{rr - 1})" if rr > 4 else 0
        ws[f"{b}{rr}"] = f"=SUM({b}4:{b}{rr - 1})" if rr > 4 else 0
        ws[f"{cpct}{rr}"] = f'=IF({a}{rr}=0,"N/A",{b}{rr}/{a}{rr})'
        ws[f"{d}{rr}"] = f'=IF(COUNTA({rng("A")})=0,"N/A",COUNTIFS({rng("I")},1)/COUNTA({rng("A")}))'
        for c, fmt in zip([a, b, cpct, d], [MONEY, MONEY, PCT, PCT]):
            ws[f"{c}{rr}"].number_format, ws[f"{c}{rr}"].font = fmt, bold
        for j in range(1, len(h) + 1):
            ws.column_dimensions[get_column_letter(j)].width = 16
        return ws

    summary_sheet("By Month", ["month"], res["by_month"], ["C"])
    summary_sheet("By Category", ["category"], res["by_category"], ["E"])
    summary_sheet("By Month x Category", ["month", "category"], res["by_month_category"], ["C", "E"])
    summary_sheet("By Region", ["region"], res["by_region"], ["D"])

    # ---------- Reconciliation
    rc = wb.create_sheet("Reconciliation")
    rc["A1"], rc["A1"].font = "Reconciliation (raw -> clean -> analysis)", title_font
    log = dict(zip(res["clean_log"]["check"], res["clean_log"]["value"]))
    rows = [
        ("Raw rows in retail-sales-raw.csv", res["raw_rows"], "From Task 01 cleaning (input)"),
        ("Exact duplicates removed", len(res["duplicates"]), "Task 01 rule: first copy kept"),
        ("Rows quarantined (invalid date / missing price / other rule)", len(res["quarantine"]),
         "Task 01 rule: excluded from analysis"),
        ("Valid transactions on Data sheet", f"=COUNTA({rng('A')})", "Formula"),
        ("Check: valid + duplicates + quarantined = raw", '=IF(B5+B3+B4=B2,"PASS","FAIL")', "Formula"),
        ("Returned valid transactions (excluded from sales & cost)", f"=COUNTIFS({rng('I')},1)", "Formula"),
        ("Net sales: Data sheet total", f"=SUM({rng('J')})", "Formula"),
        ("Net sales: Analysis sheet total", f"=Analysis!D{an_total_row}", "Formula"),
        ("Net sales: By Month x Category total", "='By Month x Category'!C"
         + str(4 + len(res["by_month_category"])), "Formula"),
        ("Check: all net sales totals match", '=IF(AND(ROUND(B8-B9,2)=0,ROUND(B8-B10,2)=0),"PASS","FAIL")',
         "Formula"),
        ("Gross profit: Data sheet total", f"=SUM({rng('L')})", "Formula"),
        ("Gross profit: Analysis sheet total", f"=Analysis!E{an_total_row}", "Formula"),
        ("Check: gross profit totals match", '=IF(ROUND(B12-B13,2)=0,"PASS","FAIL")', "Formula"),
    ]
    for i, (a, b, c) in enumerate(rows, 2):
        rc[f"A{i}"], rc[f"B{i}"], rc[f"C{i}"] = a, b, c
        for col in "ABC":
            rc[f"{col}{i}"].font = normal
        if i in (8, 9, 10, 12, 13):
            rc[f"B{i}"].number_format = MONEY
    for i in (2, 3, 4):
        rc[f"B{i}"].font = Font(name=F, color="0000FF")  # hardcoded inputs from Task 01 step
    rc.column_dimensions["A"].width = 58
    rc.column_dimensions["B"].width = 16
    rc.column_dimensions["C"].width = 34

    # ---------- Findings & Notes
    fs = wb.create_sheet("Findings")
    fs["A1"], fs["A1"].font = "Findings", title_font
    for i, text in enumerate(findings(res), 3):
        fs[f"A{i}"] = f"{i - 2}. {text}"
        fs[f"A{i}"].font = normal
        fs[f"A{i}"].alignment = Alignment(wrap_text=True, vertical="top")
    fs.column_dimensions["A"].width = 120

    nt = wb.create_sheet("Notes")
    notes = [
        ("Notes & definitions", None),
        ("Data", "Synthetic practice data supplied by SWYNEX (retail-sales-raw.csv). Not real customers."),
        ("Clean rows", "Task 01 rules: exact duplicates removed (first kept); rows with invalid date, missing "
                       "unit_price or other rule failures quarantined. See Reconciliation."),
        ("Net sales", "SUM(quantity x unit_price) for valid rows with returned = 0."),
        ("Gross profit", "Net sales minus SUM(quantity x unit_cost) for the same rows."),
        ("Margin %", "Gross profit / net sales; shows N/A when net sales = 0."),
        ("Return rate", "Returned valid transactions / all valid transactions (counts, not values)."),
        ("Month", "First 7 characters of the ISO date (YYYY-MM)."),
        ("Analysis sheet", "Lists only month/region/category combinations that have at least one valid "
                           "transaction (79 of 80 possible in this file)."),
        ("Currency", "Not stated in the source, so amounts are plain numbers."),
        ("Colours", "Blue numbers = values typed in from the Task 01 cleaning step; black = formulas."),
    ]
    for i, (a, b) in enumerate(notes, 1):
        nt[f"A{i}"] = a
        nt[f"A{i}"].font = title_font if i == 1 else bold
        if b:
            nt[f"B{i}"], nt[f"B{i}"].font = b, normal
            nt[f"B{i}"].alignment = Alignment(wrap_text=True)
    nt.column_dimensions["A"].width = 16
    nt.column_dimensions["B"].width = 100

    for ws, widths in ((an, [11, 10, 14, 14, 14, 12, 12]),
                       (ds, [11, 12, 9, 9, 13, 9, 11, 11, 9, 12, 12, 13])):
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w

    order = ["Findings", "Analysis", "By Month", "By Category", "By Month x Category",
             "By Region", "Reconciliation", "Data", "Notes"]
    wb._sheets = [wb[s] for s in order]
    wb.active = 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)


# ----------------------------------------------------------------------------- run
def run(input_path: Path, out_dir: Path, template: Path = None) -> dict:
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if input_path.stat().st_size == 0:
        raise ValueError(f"Input file is empty (0 bytes): {input_path}")
    raw = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    res = analyse(raw)

    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ["by_month", "by_category", "by_region", "by_month_category", "by_month_region_category"]:
        res[name].to_csv(out_dir / f"{name.replace('_', '-')}.csv", index=False)
    res["rows"].to_csv(out_dir / "clean-rows-with-kpis.csv", index=False)
    res["quarantine"].to_csv(out_dir / "excluded-quarantined-rows.csv", index=False)
    res["duplicates"].to_csv(out_dir / "excluded-duplicate-rows.csv", index=False)
    with open(out_dir / "findings.md", "w") as f:
        f.write("# Findings\n\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(findings(res), 1)) + "\n")
    write_workbook(res, template, out_dir / "sales-margin-analysis.xlsx")
    return res


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    root = here.parent
    inp = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data/raw/retail-sales-raw.csv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "output"
    # template: next to the input file, or in data/raw
    tpl = next((p for p in [inp.parent / "analysis-template.xlsx", root / "data/raw/analysis-template.xlsx"]
                if p.exists()), None)
    res = run(inp, out, tpl)
    t = res["total"]
    print("=== Task 02: Analyze sales and margins ===")
    print(f"Raw rows: {res['raw_rows']} | duplicates removed: {len(res['duplicates'])} | "
          f"quarantined: {len(res['quarantine'])} | valid rows analysed: {t['valid_transactions']}")
    print(f"Net sales: {t['net_sales']:,.2f} | Gross profit: {t['gross_profit']:,.2f} | "
          f"Margin: {t['margin_pct']} | Return rate: {t['return_rate']}\n")
    show = res["by_month"].drop(columns=["cost"])
    print("By month:\n" + show.to_string(index=False) + "\n")
    print("By category:\n" + res["by_category"].drop(columns=["cost"]).to_string(index=False) + "\n")
    print("Findings:")
    for i, x in enumerate(findings(res), 1):
        print(f" {i}. {x}")
    print(f"\nWorkbook saved: {out / 'sales-margin-analysis.xlsx'}")
