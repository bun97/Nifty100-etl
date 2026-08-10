import sqlite3
import pandas as pd

DB_PATH = "data/nifty100.db"

PRO_RULES = [
    ("return_on_equity_pct", lambda r: r > 20, "Strong Return on Equity (>20%), indicating efficient use of shareholder capital"),
    ("return_on_capital_pct", lambda r: r > 25, "Excellent Return on Capital Employed (>25%)"),
    ("debt_to_equity", lambda r: r == 0, "Debt-free balance sheet"),
    ("debt_to_equity", lambda r: 0 < r < 0.3, "Low leverage (D/E under 0.3), conservative capital structure"),
    ("free_cash_flow", lambda r: r > 0, "Generates positive free cash flow"),
    ("net_profit_margin_pct", lambda r: r > 20, "High net profit margin (>20%)"),
    ("operating_profit_margin_pct", lambda r: r > 25, "Strong operating margin (>25%), efficient core operations"),
    ("interest_coverage", lambda r: r > 5, "Very comfortable interest coverage (>5x), low default risk"),
    ("cfo_pat_ratio", lambda r: r > 1.0, "High quality earnings - cash flow exceeds reported profit"),
    ("asset_turnover", lambda r: r > 1.5, "Efficient asset utilisation (asset turnover >1.5x)"),
    ("net_profit_margin_pct", lambda r: r > 10, "Consistently profitable with healthy margins"),
    ("return_on_equity_pct", lambda r: r > 15, "Above-average Return on Equity (>15%)"),
]

CON_RULES = [
    ("return_on_equity_pct", lambda r: r < 0, "Negative Return on Equity - shareholders currently losing value"),
    ("debt_to_equity", lambda r: r > 2, "High leverage (D/E over 2), elevated financial risk"),
    ("free_cash_flow", lambda r: r < 0, "Negative free cash flow - burning cash"),
    ("net_profit_margin_pct", lambda r: r < 0, "Currently loss-making at the net level"),
    ("interest_coverage", lambda r: pd.notna(r) and r < 1.5, "Weak interest coverage (<1.5x), limited buffer to service debt"),
    ("cfo_pat_ratio", lambda r: pd.notna(r) and r < 0.5, "Accrual risk - cash flow well below reported profit"),
    ("return_on_capital_pct", lambda r: r < 5, "Low Return on Capital Employed (<5%)"),
    ("asset_turnover", lambda r: pd.notna(r) and r < 0.3, "Low asset turnover, potentially inefficient asset use"),
    ("net_profit_margin_pct", lambda r: 0 <= r < 3, "Thin net profit margins (<3%), limited pricing power"),
    ("debt_to_equity", lambda r: 1 < r <= 2, "Moderately high leverage (D/E between 1-2), worth monitoring"),
    ("return_on_equity_pct", lambda r: 0 <= r < 8, "Below-average Return on Equity (<8%)"),
    ("operating_profit_margin_pct", lambda r: r < 5, "Low operating margin (<5%), thin operational buffer"),
]


def load_latest_ratios(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql(
        """SELECT * FROM financial_ratios
           WHERE (company_id, year) IN (
               SELECT company_id, MAX(year) FROM financial_ratios
               WHERE year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'
               GROUP BY company_id
           )""",
        conn,
    )
    conn.close()
    return df


def apply_rules(df, rules, rule_type):
    results = []
    for _, row in df.iterrows():
        triggered = 0
        for column, condition, text in rules:
            value = row.get(column)
            if pd.isna(value):
                continue
            try:
                if condition(value):
                    results.append({
                        "company_id": row["company_id"],
                        "type": rule_type,
                        "rule_triggered": f"{column} rule",
                        "text": text,
                    })
                    triggered += 1
            except Exception:
                continue
            if triggered >= 3:  # cap at 3 pros / 3 cons per company for readability
                break
    return results


def build_pros_cons(db_path=DB_PATH):
    df = load_latest_ratios(db_path)
    pros = apply_rules(df, PRO_RULES, "pro")
    cons = apply_rules(df, CON_RULES, "con")
    return pd.DataFrame(pros + cons)


if __name__ == "__main__":
    result = build_pros_cons()
    print(result.head(15).to_string(index=False))
    print(f"\nTotal generated: {len(result)}")

    companies_covered = result["company_id"].nunique()
    print(f"Companies with at least one pro/con: {companies_covered}")

    result.to_csv("output/pros_cons_generated.csv", index=False)
    print("\nSaved output/pros_cons_generated.csv")