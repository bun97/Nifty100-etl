import time
import sqlite3
import requests
import concurrent.futures

API_BASE = "http://localhost:8000"
DB_PATH = "data/nifty100.db"


def check_consistency():
    """Compare API's company count against a direct database query."""
    conn = sqlite3.connect(DB_PATH)
    db_count = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    conn.close()

    response = requests.get(f"{API_BASE}/api/v1/companies")
    api_count = response.json()["count"]

    print(f"Database company count: {db_count}")
    print(f"API company count:      {api_count}")
    match = db_count == api_count
    print(f"Consistent: {match}")
    return match


def single_screener_request():
    start = time.time()
    response = requests.get(f"{API_BASE}/api/v1/screener?min_roe=10&max_de=2")
    elapsed = time.time() - start
    return response.status_code, elapsed


def load_test(n_requests=10):
    print(f"\nFiring {n_requests} concurrent screener requests...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=n_requests) as executor:
        futures = [executor.submit(single_screener_request) for _ in range(n_requests)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    statuses = [r[0] for r in results]
    times = [r[1] for r in results]

    print(f"All returned 200: {all(s == 200 for s in statuses)}")
    print(f"Avg response time: {sum(times)/len(times):.3f}s")
    print(f"Max response time: {max(times):.3f}s")
    print(f"Min response time: {min(times):.3f}s")
    return times


if __name__ == "__main__":
    print("=== Consistency Check ===")
    check_consistency()

    print("\n=== Load Test ===")
    load_test(10)