import sqlite3
import os
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

DB_PATH = "data/nifty100.db"
OUTPUT_DIR = "reports/tearsheets"


def load_company_data(ticker, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)

    info = pd.read_sql("SELECT * FROM companies WHERE id = ?", conn, params=(ticker,))
    ratios = pd.read_sql(
        """SELECT * FROM financial_ratios WHERE company_id = ?
           AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]' ORDER BY year DESC LIMIT 1""",
        conn, params=(ticker,),
    )
    history = pd.read_sql(
        """SELECT year, sales, net_profit FROM profitandloss WHERE company_id = ?
           AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]' ORDER BY year DESC LIMIT 5""",
        conn, params=(ticker,),
    )
    conn.close()
    return info, ratios, history


def fmt(value, suffix="", decimals=1):
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value:.{decimals}f}{suffix}"


def build_tearsheet(ticker, output_dir=OUTPUT_DIR):
    info, ratios, history = load_company_data(ticker)
    if info.empty:
        return None

    company = info.iloc[0]
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, f"{ticker}_tearsheet.pdf")

    doc = SimpleDocTemplate(filepath, pagesize=A4,
                             topMargin=2*cm, bottomMargin=2*cm,
                             leftMargin=2*cm, rightMargin=2*cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCustom", parent=styles["Title"], fontSize=18)
    body_style = styles["BodyText"]

    elements = [
        Paragraph(f"{company['company_name']} ({ticker})", title_style),
        Spacer(1, 0.3*cm),
    ]

    about = company.get("about_company")
    if pd.notna(about):
        elements.append(Paragraph(str(about)[:400], body_style))
    elements.append(Spacer(1, 0.5*cm))

    if not ratios.empty:
        r = ratios.iloc[0]
        kpi_data = [
            ["ROE", "ROCE", "D/E", "NPM"],
            [fmt(r["return_on_equity_pct"], "%"), fmt(r["return_on_capital_pct"], "%"),
             fmt(r["debt_to_equity"], "", 2), fmt(r["net_profit_margin_pct"], "%")],
        ]
        kpi_table = Table(kpi_data, colWidths=[3.5*cm]*4)
        kpi_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(kpi_table)
    elements.append(Spacer(1, 0.7*cm))

    elements.append(Paragraph("Recent Financial History (Cr)", styles["Heading2"]))
    if not history.empty:
        hist_data = [["Year", "Sales", "Net Profit"]] + [
            [row["year"], f"{row['sales']:,.0f}", f"{row['net_profit']:,.0f}"]
            for _, row in history.iterrows()
        ]
        hist_table = Table(hist_data, colWidths=[4*cm, 4*cm, 4*cm])
        hist_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ]))
        elements.append(hist_table)
    else:
        elements.append(Paragraph("No historical data available.", body_style))

    doc.build(elements)
    return filepath


def build_all_tearsheets(db_path=DB_PATH, output_dir=OUTPUT_DIR):
    conn = sqlite3.connect(db_path)
    tickers = pd.read_sql("SELECT id FROM companies", conn)["id"].tolist()
    conn.close()

    generated, failed = 0, []
    for ticker in tickers:
        try:
            path = build_tearsheet(ticker, output_dir)
            if path:
                generated += 1
        except Exception as e:
            failed.append((ticker, str(e)))

    return generated, failed


if __name__ == "__main__":
    print("Generating tearsheets for all companies...")
    generated, failed = build_all_tearsheets()
    print(f"\nGenerated: {generated} tearsheets")
    print(f"Failed: {len(failed)}")
    if failed:
        for ticker, error in failed[:5]:
            print(f"  {ticker}: {error}")