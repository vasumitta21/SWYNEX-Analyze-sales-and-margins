"""
SWYNEX Data Analyst Internship - Task 01: Clean transaction records
(Simulated retail profitability project - all data is synthetic practice data.)

What this script does
---------------------
1. Reads the raw file WITHOUT changing it (raw data stays untouched).
2. Removes exact duplicate rows (keeps the first copy).
3. Trims spaces and fixes letter case in the `category` labels ("home " -> "Home").
4. Parses dates strictly (must be YYYY-MM-DD). Invalid dates are quarantined.
5. Quarantines rows with a missing / non-numeric unit_price.
6. Quarantines rows that break other documented constraints
   (quantity must be a whole number >= 1, unit_price > 0, unit_cost >= 0,
   returned must be 0 or 1, region/category must be from the allowed list).
7. Calculates revenue = quantity x unit_price for valid, non-returned rows.
8. Reconciles: raw rows = accepted + duplicates removed + quarantined.
9. Writes: clean CSV, quarantine CSV, quality log (CSV + Markdown).

Usage
-----
    python src/clean_transactions.py                       # uses data/raw/retail-sales-raw.csv
    python src/clean_transactions.py <input.csv> <output_folder>
"""

import sys
from pathlib import Path

import pandas as pd

EXPECTED_COLUMNS = ["order_id", "date", "region", "category",
                    "quantity", "unit_price", "unit_cost", "returned"]
ALLOWED_REGIONS = {"North", "South", "East", "West"}
ALLOWED_CATEGORIES = {"Office", "Electronics", "Home", "Accessories"}


def clean(raw: pd.DataFrame):
    """Return (clean_df, quarantine_df, duplicates_df, log_rows)."""
    log = []

    missing_cols = [c for c in EXPECTED_COLUMNS if c not in raw.columns]
    if missing_cols:
        raise ValueError(f"Input is missing required columns: {missing_cols}")

    df = raw[EXPECTED_COLUMNS].copy()
    df.insert(0, "source_row", range(2, len(df) + 2))  # row number in the raw file (header = row 1)
    n_raw = len(df)
    log.append(("raw_rows_read", n_raw, "Rows in the input file (excluding header)"))

    # ---- Step 1: exact duplicates -------------------------------------------------
    dup_mask = df.duplicated(subset=EXPECTED_COLUMNS, keep="first")
    duplicates = df[dup_mask].copy()
    duplicates["reason"] = "exact_duplicate (first copy kept)"
    df = df[~dup_mask].copy()
    log.append(("exact_duplicates_removed", len(duplicates),
                "Rows identical in all 8 fields to an earlier row; first copy kept. IDs: "
                + ", ".join(sorted(duplicates["order_id"].unique()))))

    # Same order_id but different values = NOT removed, only flagged for review
    conflict_ids = df[df.duplicated("order_id", keep=False)]["order_id"].unique()
    log.append(("order_id_conflicts_after_dedup", len(conflict_ids),
                "Same order_id with different values (kept, flagged for review): "
                + (", ".join(sorted(conflict_ids)) if len(conflict_ids) else "none")))

    # ---- Step 2: standardise text labels ------------------------------------------
    for col in ["order_id", "region", "category"]:
        df[col] = df[col].astype(str).str.strip()
    before = raw.loc[df.index, "category"].astype(str)
    df["category"] = df["category"].str.title()
    n_fixed = int((before != df["category"]).sum())
    log.append(("category_labels_standardised", n_fixed,
                "Trimmed spaces / fixed case, e.g. 'home ' -> 'Home'"))

    # ---- Step 3: strict parsing ---------------------------------------------------
    df["date_parsed"] = pd.to_datetime(df["date"].str.strip(), format="%Y-%m-%d", errors="coerce")
    df["unit_price_num"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["unit_cost_num"] = pd.to_numeric(df["unit_cost"], errors="coerce")
    df["quantity_num"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["returned_num"] = pd.to_numeric(df["returned"], errors="coerce")

    # ---- Step 4: quarantine rules (a row can fail several) ------------------------
    rules = {
        "invalid_date": df["date_parsed"].isna(),
        "missing_unit_price": df["unit_price_num"].isna(),
        "non_positive_unit_price": df["unit_price_num"].notna() & (df["unit_price_num"] <= 0),
        "invalid_unit_cost": df["unit_cost_num"].isna() | (df["unit_cost_num"] < 0),
        "invalid_quantity": df["quantity_num"].isna() | (df["quantity_num"] < 1)
                            | (df["quantity_num"] % 1 != 0),
        "invalid_returned_flag": ~df["returned_num"].isin([0, 1]),
        "unknown_region": ~df["region"].isin(ALLOWED_REGIONS),
        "unknown_category": ~df["category"].isin(ALLOWED_CATEGORIES),
        "missing_order_id": df["order_id"].isin(["", "nan"]),
    }
    reasons = pd.Series("", index=df.index)
    for name, mask in rules.items():
        reasons[mask] = reasons[mask] + name + ";"
        ids = sorted(df.loc[mask, "order_id"])
        log.append((f"quarantine_{name}", int(mask.sum()),
                    ", ".join(ids) if ids else "none"))

    bad = reasons != ""
    quarantine = df[bad][["source_row"] + EXPECTED_COLUMNS].copy()
    quarantine["reason"] = reasons[bad].str.rstrip(";")
    good = df[~bad].copy()
    log.append(("rows_quarantined_total", len(quarantine), "Unique rows failing at least one rule"))

    # ---- Step 5: build clean output + revenue -------------------------------------
    clean_df = pd.DataFrame({
        "order_id": good["order_id"],
        "date": good["date_parsed"].dt.strftime("%Y-%m-%d"),
        "region": good["region"],
        "category": good["category"],
        "quantity": good["quantity_num"].astype(int),
        "unit_price": good["unit_price_num"],
        "unit_cost": good["unit_cost_num"],
        "returned": good["returned_num"].astype(int),
    })
    not_returned = clean_df["returned"] == 0
    clean_df["revenue"] = (clean_df["quantity"] * clean_df["unit_price"]).where(not_returned, 0.0)
    clean_df["cost"] = (clean_df["quantity"] * clean_df["unit_cost"]).where(not_returned, 0.0)
    clean_df["gross_profit"] = (clean_df["revenue"] - clean_df["cost"]).round(2)
    clean_df["cost"] = clean_df["cost"].round(2)

    log.append(("rows_accepted", len(clean_df), "Rows written to the clean CSV"))
    log.append(("accepted_returned_rows", int((~not_returned).sum()),
                "Kept in clean CSV but revenue set to 0 (returned = 1)"))
    log.append(("total_revenue_non_returned", round(float(clean_df["revenue"].sum()), 2),
                "SUM(quantity x unit_price) for valid, non-returned rows"))
    log.append(("total_gross_profit_non_returned", round(float(clean_df["gross_profit"].sum()), 2),
                "SUM(revenue - quantity x unit_cost) for valid, non-returned rows"))

    # ---- Step 6: reconciliation ---------------------------------------------------
    total = len(clean_df) + len(duplicates) + len(quarantine)
    ok = total == n_raw
    log.append(("reconciliation_check", "PASS" if ok else "FAIL",
                f"accepted {len(clean_df)} + duplicates {len(duplicates)} + "
                f"quarantined {len(quarantine)} = {total} vs raw {n_raw}"))
    if not ok:
        raise AssertionError("Reconciliation failed - rows were lost or double counted")

    return clean_df, quarantine, duplicates, log


def run(input_path: Path, out_dir: Path):
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if input_path.stat().st_size == 0:
        raise ValueError(f"Input file is empty (0 bytes): {input_path}")

    # Read everything as text so nothing is silently converted
    raw = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    clean_df, quarantine, duplicates, log = clean(raw)

    out_dir.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(out_dir / "retail-sales-clean.csv", index=False)
    quarantine.to_csv(out_dir / "quarantine-rows.csv", index=False)
    duplicates.drop(columns=[]).to_csv(out_dir / "duplicate-rows-removed.csv", index=False)
    log_df = pd.DataFrame(log, columns=["check", "value", "details"])
    log_df.to_csv(out_dir / "quality-log.csv", index=False)

    with open(out_dir / "quality-log.md", "w") as f:
        f.write(f"# Quality log\n\nInput: `{input_path.name}`\n\n")
        f.write("| Check | Value | Details |\n|---|---|---|\n")
        for c, v, d in log:
            f.write(f"| {c} | {v} | {d} |\n")
    return clean_df, quarantine, duplicates, log_df


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    inp = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data/raw/retail-sales-raw.csv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "output"
    _, _, _, log_df = run(inp, out)
    print(log_df.to_string(index=False))
