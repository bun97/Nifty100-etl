import sqlite3
import os
import pandas as pd
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

DB_PATH = "data/nifty100.db"
OUTPUT_DIR = "reports/portfolio"


def trend_arrow(sales_series):
    """Simple 3yr direction arrow based on the last 3 available sales figures."""
    if len(sales_series) < 3:
        return "-"
    recent = sales_series.tail(3).tolist()
    if recent[-1] > recent[0] * 1.05:
        return "\u2191"  # up
    elif recent[-1] < recent[0] * 0.95:
        return "\u2193"  # down
    return "\u2192"  # flat


def load_portfolio_data(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    companies = pd.read_sql(
        """SELECT c.id, c.company_name, s.broad_sector,
                  r.return_on_equity_pct, r.debt_to_equity, r.net_profit_margin_pct
           FROM companies c
           LEFT JOIN sectors s ON c.id = s.company_id
           LEFT JOIN financial_ratios r ON c.id = r.company_id
             AND r.year = (SELECT MAX(year) FROM financial_ratios
                            WHERE company_id = c.id
                            AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]')
           ORDER BY c.id""",
        conn,
    )

    trends = {}
    for ticker in companies["id"]:
        sales = pd.read_sql(
            """SELECT sales FROM profitandloss WHERE company_id = ?
               AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]' ORDER BY year""",
            conn, params=(ticker,),
        )["sales"]
        trends[ticker] = trend_arrow(sales)

    conn.close()
    companies["trend"] = companies["id"].map(trends)
    return companies


def build_portfolio_summary(output_dir=OUTPUT_DIR):
    df = load_portfolio_data()
    os.makedirs(output_dir, exist_ok=True)
    filename = f"portfolio_summary_{date.today().strftime('%Y%m%d')}.pdf"
    filepath = os.path.join(output_dir, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4,
                             topMargin=1.5*cm, bottomMargin=1.5*cm,
                             leftMargin=1.5*cm, rightMargin=1.5*cm)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("Nifty 100 Portfolio Summary", styles["Title"]),
        Paragraph(f"Generated {date.today().isoformat()} - {len(df)} companies", styles["Normal"]),
        Spacer(1, 0.5*cm),
    ]

    table_data = [["Ticker", "Sector", "ROE %", "D/E", "NPM %", "Trend"]]
    for _, r in df.iterrows():
        table_data.append([
            r["id"],
            str(r["broad_sector"])[:18] if pd.notna(r["broad_sector"]) else "-",
            f"{r['return_on_equity_pct']:.1f}" if pd.notna(r["return_on_equity_pct"]) else "-",
            f"{r['debt_to_equity']:.2f}" if pd.notna(r["debt_to_equity"]) else "-",
            f"{r['net_profit_margin_pct']:.1f}" if pd.notna(r["net_profit_margin_pct"]) else "-",
            r["trend"],
        ])

    table = Table(table_data, colWidths=[2.2*cm, 4*cm, 2*cm, 2*cm, 2*cm, 1.5*cm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
    ]))
    elements.append(table)

    doc.build(elements)
    return filepath


if __name__ == "__main__":
    path = build_portfolio_summary()
    print(f"Generated: {path}")