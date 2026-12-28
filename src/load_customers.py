
import duckdb
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    database=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    port=os.getenv("DB_PORT")
)

cursor = conn.cursor()
db = duckdb.connect()

try:
    print("Preparing customers...")

    db.execute("""
        COPY (
            SELECT
                customer_id,
                CAST(age AS INTEGER) AS age,
                club_member_status,
                fashion_news_frequency,
                CASE
                    WHEN Active = TRUE THEN 1
                    WHEN Active = FALSE THEN 0
                    ELSE NULL
                END AS active
            FROM read_parquet('data/customers/*.parquet')
        )
        TO 'data/customers_clean.csv'
        (HEADER, DELIMITER ',')
    """)

    print("Importing customers...")

    with open("data/customers_clean.csv", "r", encoding="utf-8") as file:
        cursor.copy_expert(
            "COPY customers FROM STDIN WITH CSV HEADER",
            file
        )

    conn.commit()
    print("Customers loaded successfully!")

except Exception as error:
    conn.rollback()
    print("Loading failed:", error)

finally:
    cursor.close()
    conn.close()
    db.close()
