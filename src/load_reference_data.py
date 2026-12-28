
import duckdb
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT")
    )

def load_data():
    conn = get_connection()
    cursor = conn.cursor()
    db = duckdb.connect()

    try:
        # Load articles
        print("Preparing articles...")

        db.execute("""
            COPY (
                SELECT
                    article_id,
                    product_code,
                    prod_name,
                    product_type_name,
                    product_group_name,
                    colour_group_name,
                    department_name,
                    index_name,
                    index_group_name,
                    section_name,
                    garment_group_name,
                    detail_desc
                FROM read_parquet('data/articles/*.parquet')
            )
            TO 'data/articles_clean.csv'
            (HEADER, DELIMITER ',')
        """)

        print("Importing articles into PostgreSQL...")

        with open("data/articles_clean.csv", "r", encoding="utf-8") as file:
            cursor.copy_expert(
                "COPY articles FROM STDIN WITH CSV HEADER",
                file
            )

        conn.commit()
        print("Articles loaded successfully!")

        # Load customers
        print("Preparing customers...")

        db.execute("""
            COPY (
                SELECT
                    customer_id,
                    age,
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

        print("Importing customers into PostgreSQL...")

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

if __name__ == "__main__":
    load_data()
