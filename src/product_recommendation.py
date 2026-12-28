
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

PRODUCTS_PATH = BASE_DIR / "data" / "popular_products.csv"
HISTORY_PATH = BASE_DIR / "data" / "customer_history_enriched.csv"

products = pd.read_csv(PRODUCTS_PATH)
history = pd.read_csv(HISTORY_PATH)


def recommend_for_customer(customer_id, top_n=5):

    customer_history = history[
        history["customer_id"] == customer_id
    ]

    if customer_history.empty:
        print("Customer history not found.")
        return pd.DataFrame()

    # Calculate category preferences
    preferences = (
        customer_history.groupby("product_type_name")["purchase_count"]
        .sum()
        .sort_values(ascending=False)
    )

    # Exclude previously purchased products
    purchased_ids = set(customer_history["article_id"])

    candidates = products[
        products["product_type_name"].isin(preferences.index)
        & (~products["article_id"].isin(purchased_ids))
    ].copy()

    if candidates.empty:
        print("No recommendations available.")
        return pd.DataFrame()

    # Calculate category preference score
    candidates["preference_score"] = candidates[
        "product_type_name"
    ].map(preferences)

    # Normalize popularity
    max_popularity = candidates["purchase_count"].max()

    candidates["popularity_score"] = (
        candidates["purchase_count"] / max_popularity
    )

    # Calculate final recommendation score
    candidates["recommendation_score"] = (
        candidates["preference_score"] * 0.7
        + candidates["popularity_score"] * 0.3
    )

    recommendations = candidates.sort_values(
        "recommendation_score",
        ascending=False
    ).head(top_n)

    return recommendations[
        [
            "article_id",
            "prod_name",
            "product_type_name",
            "purchase_count",
            "preference_score",
            "popularity_score",
            "recommendation_score"
        ]
    ]


if __name__ == "__main__":

    customer_id = history["customer_id"].iloc[0]

    print("Personalized recommendations:")
    print(
        recommend_for_customer(customer_id, 5).to_string(index=False)
    )
