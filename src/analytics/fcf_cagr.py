import sqlite3
import pandas as pd
import sys
import os

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(THIS_DIR)
from cagr import calc_cagr

DB_PATH = "data/nifty100.db"
WINDOWS = [5, 10]


def load_fcf_series(conn, company_id):
    query = """
        SELECT year, operating_activity, investing_activity
        FROM cashflow
        WHERE company_id = ? AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'
        ORDER BY year
    """
    df = pd.read_sql(query, conn, params=(company_id,))
    df["fcf"] = df["operating_activity"] + df["investing_activity"]
    return df


def compute_fcf_cagr_for_company(conn, company_id):
    series = load_fcf_series(conn, company_id)
    results = []

    for n in WINDOWS:
        if len(series) <= n:
            results.append({"company_id": company_id, "window": f"{n}yr",
                             "fcf_cagr_pct": None, "flag": "INSUFFICIENT"})
            continue

        base = series.iloc[-(n + 1)]["fcf"]
        end = series.iloc[-1]["fcf"]
        cagr, flag = calc_cagr(base, end, n)
        results.append({"company_id": company_id, "window": f"{n}yr",
                         "fcf_cagr_pct": cagr, "flag": flag})

    return results


def build_fcf_cagr_table(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    companies = pd.read_sql("SELECT id FROM companies", conn)["id"].tolist()

    all_results = []
    for company_id in companies:
        all_results.extend(compute_fcf_cagr_for_company(conn, company_id))

    conn.close()
    return pd.DataFrame(all_results)


if __name__ == "__main__":
    fcf_cagr_df = build_fcf_cagr_table()
    print(fcf_cagr_df.head(15).to_string(index=False))
    print(f"\nTotal rows: {len(fcf_cagr_df)}")
    print("\nFlag distribution:")
    print(fcf_cagr_df["flag"].value_counts(dropna=False))

    fcf_cagr_df.to_csv("output/fcf_cagr.csv", index=False)
    print("\nSaved output/fcf_cagr.csv")