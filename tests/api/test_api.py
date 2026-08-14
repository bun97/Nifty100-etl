from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_returns_200():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_has_all_table_counts():
    response = client.get("/api/v1/health")
    counts = response.json()["db_row_counts"]
    assert "companies" in counts
    assert counts["companies"] == 92


def test_companies_returns_92():
    response = client.get("/api/v1/companies")
    assert response.status_code == 200
    assert response.json()["count"] == 92


def test_companies_search_filter():
    response = client.get("/api/v1/companies?search=TCS")
    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_get_valid_company():
    response = client.get("/api/v1/companies/TCS")
    assert response.status_code == 200
    assert response.json()["company"]["id"] == "TCS"


def test_get_invalid_company_returns_404():
    response = client.get("/api/v1/companies/INVALIDTICKER")
    assert response.status_code == 404


def test_pl_history_returns_data():
    response = client.get("/api/v1/companies/TCS/pl")
    assert response.status_code == 200
    assert response.json()["count"] > 0


def test_pl_invalid_ticker_404():
    response = client.get("/api/v1/companies/ZZZINVALID/pl")
    assert response.status_code == 404


def test_ratios_endpoint():
    response = client.get("/api/v1/companies/TCS/ratios")
    assert response.status_code == 200
    assert len(response.json()["data"]) > 0


def test_sectors_endpoint():
    response = client.get("/api/v1/sectors")
    assert response.status_code == 200
    assert len(response.json()["sectors"]) > 0


def test_sector_companies_endpoint():
    response = client.get("/api/v1/sectors/Information Technology/companies")
    assert response.status_code == 200


def test_screener_with_valid_filters():
    response = client.get("/api/v1/screener?min_roe=15&max_de=1")
    data = response.json()
    assert response.status_code == 200
    for company in data["companies"]:
        assert company["return_on_equity_pct"] >= 15
        assert company["debt_to_equity"] <= 1


def test_screener_no_filters_returns_all():
    response = client.get("/api/v1/screener")
    assert response.status_code == 200
    assert response.json()["count"] > 0


def test_portfolio_stats_returns_percentiles():
    response = client.get("/api/v1/portfolio/stats")
    assert response.status_code == 200
    stats = response.json()["portfolio_stats"]
    assert "return_on_equity_pct" in stats
    assert "p50" in stats["return_on_equity_pct"]


def test_tearsheet_download():
    response = client.get("/api/v1/companies/TCS/tearsheet")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"


def test_tearsheet_invalid_ticker_404():
    response = client.get("/api/v1/companies/ZZZINVALID/tearsheet")
    assert response.status_code == 404