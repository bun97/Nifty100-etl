import sqlite3
import pandas as pd
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from functools import lru_cache
import time

DB_PATH = "data/nifty100.db"

app = FastAPI(
    title="Nifty 100 Financial Intelligence Platform",
    version="1.0",
    description="REST API for Nifty 100 company financial data and analytics",
)

_latest_ratios_cache = {"data": None, "timestamp": 0}
CACHE_TTL_SECONDS = 600  # 10 minutes


def get_latest_ratios_cached():
    """Cache the expensive 'latest year per company' query for 10 minutes,
    since the underlying data only changes when the ETL pipeline re-runs,
    not on every API request.
    """
    now = time.time()
    if _latest_ratios_cache["data"] is None or (now - _latest_ratios_cache["timestamp"]) > CACHE_TTL_SECONDS:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql(
            """SELECT r.*, c.company_name, s.broad_sector
               FROM financial_ratios r
               JOIN companies c ON r.company_id = c.id
               LEFT JOIN sectors s ON r.company_id = s.company_id
               WHERE (r.company_id, r.year) IN (
                   SELECT company_id, MAX(year) FROM financial_ratios
                   WHERE year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'
                   GROUP BY company_id
               )""",
            conn,
        )
        conn.close()
        _latest_ratios_cache["data"] = df
        _latest_ratios_cache["timestamp"] = now
    return _latest_ratios_cache["data"]


def query_db(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.execute(sql, params)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


@app.get("/api/v1/health")
def health_check():
    """Server health check - returns DB row counts and status."""
    try:
        tables = ["companies", "profitandloss", "balancesheet", "cashflow",
                  "financial_ratios", "sectors"]
        counts = {}
        for t in tables:
            result = query_db(f"SELECT COUNT(*) as n FROM {t}")
            counts[t] = result[0]["n"]
        return {"status": "ok", "db_row_counts": counts}
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.get("/api/v1/companies")
def list_companies(sector: Optional[str] = None, search: Optional[str] = None):
    """List all companies, optionally filtered by sector or name search."""
    sql = """SELECT c.id, c.company_name, s.broad_sector, s.sub_sector,
                     c.roe_percentage, c.roce_percentage
              FROM companies c LEFT JOIN sectors s ON c.id = s.company_id
              WHERE 1=1"""
    params = []
    if sector:
        sql += " AND s.broad_sector = ?"
        params.append(sector)
    if search:
        sql += " AND (c.company_name LIKE ? OR c.id LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]

    results = query_db(sql, tuple(params))
    return {"count": len(results), "companies": results}


@app.get("/api/v1/companies/{ticker}")
def get_company(ticker: str):
    """Full company profile: info + sector + latest KPIs."""
    ticker = ticker.upper().strip()
    company = query_db("SELECT * FROM companies WHERE id = ?", (ticker,))
    if not company:
        raise HTTPException(status_code=404, detail=f"Company '{ticker}' not found")

    sector = query_db("SELECT * FROM sectors WHERE company_id = ?", (ticker,))
    ratios = query_db(
        """SELECT * FROM financial_ratios WHERE company_id = ?
           AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'
           ORDER BY year DESC LIMIT 1""", (ticker,)
    )

    return {
        "company": company[0],
        "sector": sector[0] if sector else None,
        "latest_ratios": ratios[0] if ratios else None,
    }


@app.get("/api/v1/companies/{ticker}/pl")
def get_profit_loss(ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None):
    """P&L history for a company, optionally filtered by year range."""
    ticker = ticker.upper().strip()
    sql = """SELECT * FROM profitandloss WHERE company_id = ?
             AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'"""
    params = [ticker]
    if from_year:
        sql += " AND year >= ?"
        params.append(from_year)
    if to_year:
        sql += " AND year <= ?"
        params.append(to_year)
    sql += " ORDER BY year"

    results = query_db(sql, tuple(params))
    if not results:
        raise HTTPException(status_code=404, detail=f"No P&L data for '{ticker}'")
    return {"company_id": ticker, "count": len(results), "data": results}


@app.get("/api/v1/companies/{ticker}/ratios")
def get_ratios(ticker: str, year: Optional[str] = None):
    """All computed KPIs per year for one company."""
    ticker = ticker.upper().strip()
    sql = "SELECT * FROM financial_ratios WHERE company_id = ?"
    params = [ticker]
    if year:
        sql += " AND year = ?"
        params.append(year)
    sql += " ORDER BY year"

    results = query_db(sql, tuple(params))
    if not results:
        raise HTTPException(status_code=404, detail=f"No ratio data for '{ticker}'")
    return {"company_id": ticker, "count": len(results), "data": results}


@app.get("/api/v1/sectors")
def list_sectors():
    """All sectors with company count and median KPIs."""
    sql = """
        SELECT s.broad_sector, COUNT(DISTINCT s.company_id) as company_count,
               ROUND(AVG(r.return_on_equity_pct), 2) as avg_roe,
               ROUND(AVG(r.debt_to_equity), 2) as avg_de
        FROM sectors s
        LEFT JOIN financial_ratios r ON s.company_id = r.company_id
        GROUP BY s.broad_sector
    """
    return {"sectors": query_db(sql)}


@app.get("/api/v1/sectors/{sector}/companies")
def get_sector_companies(sector: str):
    """All companies in a given sector with their latest KPIs."""
    sql = """
        SELECT s.company_id, c.company_name, r.return_on_equity_pct,
               r.debt_to_equity, r.net_profit_margin_pct
        FROM sectors s
        JOIN companies c ON s.company_id = c.id
        LEFT JOIN financial_ratios r ON s.company_id = r.company_id
          AND r.year = (SELECT MAX(year) FROM financial_ratios
                         WHERE company_id = s.company_id
                         AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]')
        WHERE s.broad_sector = ?
    """
    results = query_db(sql, (sector,))
    if not results:
        raise HTTPException(status_code=404, detail=f"Sector '{sector}' not found")
    return {"sector": sector, "count": len(results), "companies": results}


@app.get("/api/v1/companies/{ticker}/bs")
def get_balance_sheet(ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None):
    """Balance sheet history for a company."""
    ticker = ticker.upper().strip()
    sql = """SELECT * FROM balancesheet WHERE company_id = ?
             AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'"""
    params = [ticker]
    if from_year:
        sql += " AND year >= ?"; params.append(from_year)
    if to_year:
        sql += " AND year <= ?"; params.append(to_year)
    sql += " ORDER BY year"

    results = query_db(sql, tuple(params))
    if not results:
        raise HTTPException(status_code=404, detail=f"No balance sheet data for '{ticker}'")
    return {"company_id": ticker, "count": len(results), "data": results}


@app.get("/api/v1/companies/{ticker}/cashflow")
def get_cashflow(ticker: str, from_year: Optional[str] = None, to_year: Optional[str] = None):
    """Cash flow history for a company."""
    ticker = ticker.upper().strip()
    sql = """SELECT * FROM cashflow WHERE company_id = ?
             AND year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'"""
    params = [ticker]
    if from_year:
        sql += " AND year >= ?"; params.append(from_year)
    if to_year:
        sql += " AND year <= ?"; params.append(to_year)
    sql += " ORDER BY year"

    results = query_db(sql, tuple(params))
    if not results:
        raise HTTPException(status_code=404, detail=f"No cash flow data for '{ticker}'")
    return {"company_id": ticker, "count": len(results), "data": results}


@app.get("/api/v1/companies/{ticker}/documents")
def get_documents(ticker: str):
    """Annual report links for a company."""
    ticker = ticker.upper().strip()
    results = query_db(
        "SELECT Year, Annual_Report FROM documents WHERE company_id = ? ORDER BY Year DESC",
        (ticker,)
    )
    if not results:
        raise HTTPException(status_code=404, detail=f"No documents for '{ticker}'")
    return {"company_id": ticker, "count": len(results), "documents": results}


@app.get("/api/v1/market-cap/{ticker}")
def get_market_cap(ticker: str, from_year: Optional[int] = None, to_year: Optional[int] = None):
    """Historical valuation multiples for a company."""
    ticker = ticker.upper().strip()
    sql = "SELECT * FROM market_cap WHERE company_id = ?"
    params = [ticker]
    if from_year:
        sql += " AND year >= ?"; params.append(from_year)
    if to_year:
        sql += " AND year <= ?"; params.append(to_year)
    sql += " ORDER BY year"

    results = query_db(sql, tuple(params))
    if not results:
        raise HTTPException(status_code=404, detail=f"No market cap data for '{ticker}'")
    return {"company_id": ticker, "count": len(results), "data": results}


@app.get("/api/v1/peers/{group_name}")
def get_peer_group(group_name: str, year: Optional[str] = None):
    """All companies in a peer group with percentile ranks."""
    sql = "SELECT * FROM peer_percentiles WHERE peer_group_name = ?"
    params = [group_name]
    if year:
        sql += " AND year = ?"; params.append(year)

    results = query_db(sql, tuple(params))
    if not results:
        raise HTTPException(status_code=404, detail=f"Peer group '{group_name}' not found")
    return {"peer_group_name": group_name, "count": len(results), "companies": results}


@app.get("/api/v1/portfolio/stats")
def portfolio_stats():
    """Portfolio-level percentile distribution (P10-P90) for key KPIs."""
    sql = """SELECT return_on_equity_pct, debt_to_equity, net_profit_margin_pct
             FROM financial_ratios
             WHERE (company_id, year) IN (
                 SELECT company_id, MAX(year) FROM financial_ratios
                 WHERE year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'
                 GROUP BY company_id
             )"""
    rows = query_db(sql)
    df = pd.DataFrame(rows)

    stats = {}
    for col in ["return_on_equity_pct", "debt_to_equity", "net_profit_margin_pct"]:
        series = df[col].dropna()
        stats[col] = {
            "p10": round(series.quantile(0.10), 2),
            "p25": round(series.quantile(0.25), 2),
            "p50": round(series.quantile(0.50), 2),
            "p75": round(series.quantile(0.75), 2),
            "p90": round(series.quantile(0.90), 2),
        }
    return {"portfolio_stats": stats}


@app.get("/api/v1/screener")
def screener(min_roe: Optional[float] = None, max_de: Optional[float] = None,
             sector: Optional[str] = None):
    """Screener: filter companies by ROE, D/E, and sector. Uses a cached
    snapshot of the latest ratios (refreshed every 10 min) instead of
    re-running the expensive subquery on every request.
    """
    df = get_latest_ratios_cached()

    if min_roe is not None:
        df = df[df["return_on_equity_pct"] >= min_roe]
    if max_de is not None:
        df = df[df["debt_to_equity"] <= max_de]
    if sector:
        df = df[df["broad_sector"] == sector]

    df = df.sort_values("return_on_equity_pct", ascending=False)
    cols = ["company_id", "company_name", "broad_sector", "return_on_equity_pct", "debt_to_equity"]
    results = df[cols].to_dict(orient="records")
    return {"count": len(results), "companies": results}


@app.get("/api/v1/companies/{ticker}/tearsheet")
def get_tearsheet(ticker: str):
    """Returns the pre-generated tearsheet PDF for download."""
    import os
    from fastapi.responses import FileResponse

    ticker = ticker.upper().strip()
    filepath = f"reports/tearsheets/{ticker}_tearsheet.pdf"
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail=f"No tearsheet found for '{ticker}'")
    return FileResponse(filepath, media_type="application/pdf",
                         filename=f"{ticker}_tearsheet.pdf")


@app.get("/api/v1/companies/{ticker}/peers/compare")
def compare_to_peers(ticker: str):
    """Radar data: this company's percentiles vs its peer group average."""
    ticker = ticker.upper().strip()
    row = query_db("SELECT * FROM peer_percentiles WHERE company_id = ?", (ticker,))
    if not row:
        raise HTTPException(status_code=404, detail=f"'{ticker}' is not in any peer group")

    peer_group = row[0]["peer_group_name"]
    group_rows = query_db(
        "SELECT * FROM peer_percentiles WHERE peer_group_name = ?", (peer_group,)
    )
    df = pd.DataFrame(group_rows)

    metric_cols = [c for c in df.columns if c.endswith("_pctile")]
    group_avg = {c: round(df[c].mean(skipna=True), 1) for c in metric_cols}
    company_values = {c: row[0][c] for c in metric_cols}

    return {
        "company_id": ticker,
        "peer_group_name": peer_group,
        "company_values": company_values,
        "peer_group_average": group_avg,
    }