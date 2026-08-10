import re
import sqlite3
import pandas as pd

DB_PATH = "data/nifty100.db"
PATTERN = re.compile(r'(\d+)\s*Years?:?\s*([\d.]+)%')

TEXT_COLUMNS = [
    "compounded_sales_growth",
    "compounded_profit_growth",
    "stock_price_cagr",
    "roe",
]


def parse_growth_text(text):
    """Extract (period_years, value_pct) from a string like '10 Years: 21%'.
    Returns (None, None) if the pattern doesn't match (e.g. 'TTM: 43%').
    """
    if pd.isna(text):
        return None, None
    match = PATTERN.search(str(text))
    if not match:
        return None, None
    period_years = int(match.group(1))
    value_pct = float(match.group(2))
    return period_years, value_pct


def build_analysis_parsed(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql("SELECT * FROM analysis", conn)
    conn.close()

    records = []
    for _, row in df.iterrows():
        for col in TEXT_COLUMNS:
            period, value = parse_growth_text(row[col])
            records.append({
                "company_id": row["company_id"],
                "metric_type": col,
                "period_years": period,
                "value_pct": value,
                "raw_text": row[col],
            })

    return pd.DataFrame(records)


if __name__ == "__main__":
    parsed = build_analysis_parsed()
    print(parsed.head(15).to_string(index=False))

    parsed_ok = parsed.dropna(subset=["value_pct"])
    parse_failures = parsed[parsed["value_pct"].isna() & parsed["raw_text"].notna()]

    print(f"\nTotal rows: {len(parsed)}")
    print(f"Successfully parsed: {len(parsed_ok)}")
    print(f"Parse failures (non-standard format, e.g. 'TTM'): {len(parse_failures)}")
    if len(parse_failures) > 0:
        print("\nSample failures:")
        print(parse_failures[["company_id", "metric_type", "raw_text"]].head(5).to_string(index=False))

    parsed.to_csv("output/analysis_parsed.csv", index=False)
    print("\nSaved output/analysis_parsed.csv")