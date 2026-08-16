import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                  Table, TableStyle, PageBreak)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

OUTPUT_PATH = "docs/analyst_guide.pdf"


def build_guide(output_path=OUTPUT_PATH):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc = SimpleDocTemplate(output_path, pagesize=A4,
                             topMargin=2*cm, bottomMargin=2*cm,
                             leftMargin=2*cm, rightMargin=2*cm)
    styles = getSampleStyleSheet()
    h1 = styles["Title"]
    h2 = styles["Heading2"]
    body = styles["BodyText"]
    bullet = ParagraphStyle("Bullet", parent=body, leftIndent=15, spaceAfter=6)

    elements = []

    # --- Cover ---
    elements.append(Paragraph("Nifty 100 Financial Intelligence Platform", h1))
    elements.append(Paragraph("Analyst Guide", styles["Heading2"]))
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph(
        "This guide covers how to set up, navigate, and use the platform's "
        "dashboard, screener, and API to analyse Nifty 100 companies.", body))
    elements.append(PageBreak())

    # --- Setup ---
    elements.append(Paragraph("1. Getting Started", h2))
    setup_steps = [
        "Activate the virtual environment: <b>venv\\Scripts\\Activate.ps1</b>",
        "Build the database: <b>python db/database.py</b>",
        "Compute financial ratios: <b>python src/analytics/populate_ratios_table.py</b>",
        "Launch the dashboard: <b>streamlit run src/dashboards/app.py</b>",
        "Launch the API (separate terminal): <b>uvicorn src.api.main:app --port 8000</b>",
    ]
    for i, step in enumerate(setup_steps, 1):
        elements.append(Paragraph(f"{i}. {step}", bullet))
    elements.append(Spacer(1, 0.5*cm))

    # --- Dashboard screens ---
    elements.append(Paragraph("2. Dashboard Screens", h2))
    screens = [
        ("Home", "Market-level overview: average ROE, D/E, NPM across all "
                  "companies (uses median, not mean, to avoid outlier distortion), "
                  "plus a sector breakdown chart."),
        ("Company Profile", "Search any company by ticker. Shows its latest KPI "
                  "tiles (ROE, ROCE, D/E, NPM) and a 10-year revenue/profit chart."),
        ("Screener", "Adjust sliders in the sidebar (Min ROE, Max D/E, Min NPM) "
                  "to filter the universe live. Results update instantly and can "
                  "be downloaded as CSV."),
        ("Peer Comparison", "Select a peer group (e.g. Private Banks, IT Services) "
                  "to see all member companies ranked by percentile on 4 metrics, "
                  "with colour-coded cells and the benchmark company flagged."),
        ("Trend Analysis", "Pick a company and overlay multiple metrics (sales, "
                  "net profit, operating profit) on one chart to see growth "
                  "trajectory over time."),
        ("Sector Analysis", "Median KPIs for each of the 11 broad sectors, useful "
                  "for sector-relative comparisons rather than universal thresholds."),
        ("Capital Allocation Map", "Shows the distribution of the 8 cash-flow "
                  "behaviour patterns (e.g. Reinvestor, Distress) across the "
                  "universe, with drill-down to see which companies fall in each."),
        ("Annual Reports", "Browse a company's historical annual report links "
                  "by year, direct from BSE India."),
    ]
    for name, desc in screens:
        elements.append(Paragraph(f"<b>{name}</b>", body))
        elements.append(Paragraph(desc, bullet))
    elements.append(PageBreak())

    # --- Screener presets ---
    elements.append(Paragraph("3. Screener Presets", h2))
    elements.append(Paragraph(
        "Six pre-built screens are available (defined in config/screener_config.yaml, "
        "editable without touching code):", body))
    presets = [
        ("Quality Compounder", "ROE > 15%, D/E < 1.0, positive FCF"),
        ("Value Pick", "P/E < 20, P/B < 3.0, D/E < 2.0"),
        ("Growth Accelerator", "OPM > 15%, D/E < 2.0"),
        ("Dividend Champion", "Dividend yield > 2%, positive FCF"),
        ("Debt-Free Blue Chip", "D/E near 0, ROE > 12%"),
        ("Turnaround Watch", "Improving margins, positive FCF"),
    ]
    table_data = [["Preset", "Criteria"]] + presets
    t = Table(table_data, colWidths=[5*cm, 10*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 0.5*cm))

    # --- API ---
    elements.append(Paragraph("4. API Reference", h2))
    elements.append(Paragraph(
        "The REST API exposes the same data programmatically. Interactive docs "
        "are available at <b>http://localhost:8000/docs</b> once the server is running.", body))
    api_endpoints = [
        "GET /api/v1/health - server status and DB row counts",
        "GET /api/v1/companies?search=&sector= - list/search companies",
        "GET /api/v1/companies/{ticker} - full company profile",
        "GET /api/v1/companies/{ticker}/ratios - historical KPIs",
        "GET /api/v1/screener?min_roe=&max_de=&sector= - filtered company list",
        "GET /api/v1/sectors - sector-level summary",
        "GET /api/v1/peers/{group_name} - peer group percentile ranks",
        "GET /api/v1/companies/{ticker}/tearsheet - download PDF tearsheet",
    ]
    for ep in api_endpoints:
        elements.append(Paragraph(ep, bullet))
    elements.append(Spacer(1, 0.5*cm))

    # --- Known limitations ---
    elements.append(Paragraph("5. Known Limitations", h2))
    limitations = [
        "8 companies present in financial statements lack a matching entry in "
        "the master companies table (documented in validation_failures.csv).",
        "Stock price and market cap data are simulated, not live market feeds.",
        "Some source values (e.g. companies.roe_percentage) are known snapshot "
        "anomalies - use the computed financial_ratios table for analysis instead.",
        "A small number of extreme outlier ratios (e.g. near-zero equity causing "
        "very high ROE) can distort simple averages; the dashboard uses medians "
        "and winsorization where this matters (e.g. clustering).",
    ]
    for lim in limitations:
        elements.append(Paragraph(lim, bullet))

    doc.build(elements)
    return output_path


if __name__ == "__main__":
    path = build_guide()
    print(f"Saved: {path}")