import sqlite3
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

DB_PATH = "data/nifty100.db"
FEATURES = [
    "return_on_equity_pct", "debt_to_equity",
    "net_profit_margin_pct", "asset_turnover"
]
N_CLUSTERS = 5

CLUSTER_NAME_HINTS = {
    # Filled in after inspecting cluster centers - see build_cluster_profiles()
}


def winsorize(series, lower_pct=0.05, upper_pct=0.95):
    """Cap extreme values at given percentiles so outliers (likely data
    anomalies, e.g. near-zero equity blowing up a ROE ratio) don't dominate
    the distance-based clustering.
    """
    lower = series.quantile(lower_pct)
    upper = series.quantile(upper_pct)
    return series.clip(lower, upper)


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
    df = df.dropna(subset=FEATURES).drop_duplicates(subset="company_id")

    for col in FEATURES:
        df[col] = winsorize(df[col])

    return df


def run_clustering(df, n_clusters=N_CLUSTERS):
    X = df[FEATURES]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X_scaled)

    distances = kmeans.transform(X_scaled)
    dist_from_centroid = distances[range(len(labels)), labels]

    return labels, dist_from_centroid, kmeans, scaler


def build_cluster_profiles(df, labels):
    df = df.copy()
    df["cluster_id"] = labels
    profile = df.groupby("cluster_id")[FEATURES].mean().round(2)
    return profile


def name_clusters(profile):
    """Assign a descriptive name based on each cluster's average ROE and D/E."""
    names = {}
    for cluster_id, row in profile.iterrows():
        if row["return_on_equity_pct"] > 20 and row["debt_to_equity"] < 0.5:
            names[cluster_id] = "High-Quality Growth"
        elif row["debt_to_equity"] > 2:
            names[cluster_id] = "Leveraged"
        elif row["net_profit_margin_pct"] < 5:
            names[cluster_id] = "Thin-Margin"
        elif row["return_on_equity_pct"] < 8:
            names[cluster_id] = "Defensive / Low-Growth"
        else:
            names[cluster_id] = "Balanced Performer"
    return names


if __name__ == "__main__":
    df = load_latest_ratios()
    print(f"Companies with complete data for clustering: {len(df)}")

    labels, distances, model, scaler = run_clustering(df)
    profile = build_cluster_profiles(df, labels)
    cluster_names = name_clusters(profile)

    print("\nCluster profiles (average values):")
    print(profile)
    print("\nCluster names:", cluster_names)

    result = pd.DataFrame({
        "company_id": df["company_id"],
        "cluster_id": labels,
        "cluster_name": [cluster_names[l] for l in labels],
        "distance_from_centroid": distances.round(3),
    })

    print(f"\nCluster size distribution:")
    print(result["cluster_name"].value_counts())

    result.to_csv("output/cluster_labels.csv", index=False)
    print("\nSaved output/cluster_labels.csv")