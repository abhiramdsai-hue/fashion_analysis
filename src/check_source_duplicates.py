
import duckdb

con = duckdb.connect()

print("Checking original Parquet transaction files...")

con.execute("""
    CREATE TEMP TABLE duplicate_groups AS
    SELECT
        t_dat,
        customer_id,
        article_id,
        price,
        sales_channel_id,
        COUNT(*) AS occurrences
    FROM read_parquet('data/transactions/*.parquet')
    GROUP BY
        t_dat,
        customer_id,
        article_id,
        price,
        sales_channel_id
    HAVING COUNT(*) > 1
""")

result = con.execute("""
    SELECT
        COUNT(*) AS duplicate_groups,
        SUM(occurrences - 1) AS duplicate_records,
        MAX(occurrences) AS highest_occurrences
    FROM duplicate_groups
""").fetchone()

print("\nOriginal dataset duplicate analysis:")
print("Duplicate groups:", result[0])
print("Repeated records:", result[1])
print("Highest occurrences:", result[2])

print("\nTop 10 repeated combinations:")

rows = con.execute("""
    SELECT *
    FROM duplicate_groups
    ORDER BY occurrences DESC
    LIMIT 10
""").fetchall()

for row in rows:
    print(row)

con.close()
