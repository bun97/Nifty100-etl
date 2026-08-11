import sqlite3
import pandas as pd
import sys
import os

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(THIS_DIR)
from cashflow_kpis import build_cashflow_kpis

DB_PATH = "data/nifty100.db"
OUTPUT_PATH = "output/cashflow_intelligence.xlsx"


def fcf_conversion_rate(fcf, operating_profit):
    if pd.isna(operating_profit) or operating_profit == 0:
        return None, None
    rate = (fcf / operating_profit) * 100
    label = "Efficient" if rate > 60 else ("CapEx Heavy" if rate < 30 else "Moderate")
    return rate, label


def is_distress_pattern(cfo, cff):
    """CFO < 0 AND CFF > 0: burning operating cash, funding gap via debt/equity raise."""
    return cfo < 0 and cff > 0


def load_full_cashflow_data(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    query = """
        SELECT c.company_id, c.year, c.operating_activity, c.investing_activity,
               c.financing_activity, p.operating_profit, p.sales, p.net_profit,
               b.borrowings
        FROM cashflow c
        JOIN profitandloss p ON c.company_id = p.company_id AND c.year = p.year
        JOIN balancesheet b ON c.company_id = b.company_id AND c.year = b.year
        ORDER BY c.company_id, c.year
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def build_cashflow_intelligence(db_path=DB_PATH):
    df = load_full_cashflow_data(db_path)
    df["borrowings_prev"] = df.groupby("company_id")["borrowings"].shift(1)
    df["deleveraging"] = (df["financing_activity"] < 0) & (df["borrowings"] < df["borrowings_prev"])

    rows = []
    for _, r in df.iterrows():
        cfo, cfi, cff = r["operating_activity"], r["investing_activity"], r["financing_activity"]
        fcf = cfo + cfi

        conv_rate, conv_label = fcf_conversion_rate(fcf, r["operating_profit"])
        distress = is_distress_pattern(cfo, cff)

        rows.append({
            "company_id": r["company_id"],
            "year": r["year"],
            "free_cash_flow": fcf,
            "fcf_conversion_rate_pct": conv_rate,
            "fcf_conversion_label": conv_label,
            "distress_flag": distress,
            "deleveraging_flag": bool(r["deleveraging"]) if pd.notna(r["deleveraging"]) else False,
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    intel = build_cashflow_intelligence()
    print(intel.head(10).to_string(index=False))
    print(f"\nTotal rows: {len(intel)}")
    print(f"Distress pattern flagged: {intel['distress_flag'].sum()}")
    print(f"Deleveraging flagged: {intel['deleveraging_flag'].sum()}")

    distress_companies = intel[intel["distress_flag"]]
    distress_companies.to_csv("output/distress_alerts.csv", index=False)
    print(f"\nSaved output/distress_alerts.csv ({len(distress_companies)} rows)")

    intel.to_excel(OUTPUT_PATH, index=False)
    print(f"Saved {OUTPUT_PATH}")