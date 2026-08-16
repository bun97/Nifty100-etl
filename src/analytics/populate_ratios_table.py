import sqlite3
import sys
sys.path.append('src/analytics')

import pandas as pd
from ratios_clean import build_profitability_ratios
from leverage_ratios_clean import build_leverage_ratios
from cashflow_kpis import build_cashflow_kpis

DB_PATH = "data/nifty100.db"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS financial_ratios (
    company_id TEXT,
    year TEXT,
    net_profit_margin_pct REAL,
    operating_profit_margin_pct REAL,
    return_on_equity_pct REAL,
    return_on_capital_pct REAL,
    debt_to_equity REAL,
    interest_coverage REAL,
    asset_turnover REAL,
    free_cash_flow REAL,
    cfo_pat_ratio REAL,
    capex_intensity_pct REAL,
    PRIMARY KEY (company_id, year)
);
"""


def get_valid_company_ids(db_path=DB_PATH):
    """Only companies actually present in the master companies table.
    Excludes known orphan companies (data exists in P&L/BS/CF but no
    matching companies.xlsx entry - see Day 3 validation findings)."""
    conn = sqlite3.connect(db_path)
    ids = set(pd.read_sql("SELECT id FROM companies", conn)["id"])
    conn.close()
    return ids


def build_combined_ratios_table():
    """Merge profitability, leverage, and cash flow ratios on (company_id, year).
    Filters to only valid companies (present in the companies master table)
    to avoid orphan company data inflating downstream counts.
    """
    profitability = build_profitability_ratios()
    leverage = build_leverage_ratios()
    cashflow = build_cashflow_kpis()

    merged = profitability.merge(
        leverage[["company_id", "year", "debt_to_equity", "interest_coverage", "asset_turnover"]],
        on=["company_id", "year"], how="outer"
    )
    merged = merged.merge(
        cashflow[["company_id", "year", "free_cash_flow", "cfo_pat_ratio", "capex_intensity_pct"]],
        on=["company_id", "year"], how="outer"
    )

    valid_ids = get_valid_company_ids()
    before = merged["company_id"].nunique()
    merged = merged[merged["company_id"].isin(valid_ids)]
    after = merged["company_id"].nunique()
    if before != after:
        print(f"Filtered out {before - after} orphan companies not in the master companies table")

    return merged


def save_to_database(df, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.execute(CREATE_TABLE_SQL)
    conn.commit()

    conn.execute("DELETE FROM financial_ratios")
    conn.commit()

    df.to_sql("financial_ratios", conn, if_exists="append", index=False)
    count = conn.execute("SELECT COUNT(*) FROM financial_ratios").fetchone()[0]
    unique_companies = conn.execute("SELECT COUNT(DISTINCT company_id) FROM financial_ratios").fetchone()[0]
    conn.close()
    return count, unique_companies


if __name__ == "__main__":
    print("Building combined ratios table...")
    ratios = build_combined_ratios_table()
    print(f"Combined rows: {len(ratios)}")

    row_count, unique_companies = save_to_database(ratios)
    print(f"Saved {row_count} rows to financial_ratios table in {DB_PATH}")
    print(f"Unique companies: {unique_companies} (should be 92)")