
import duckdb

con = duckdb.connect(database=":memory:")

print("\n===== ARTICLES =====")

articles = con.execute("""
    SELECT COUNT(*)
    FROM read_parquet('data/articles/*.parquet')
""").fetchone()[0]

print("Total articles:", articles)

print("\n===== CUSTOMERS =====")

customers = con.execute("""
    SELECT COUNT(*)
    FROM read_parquet('data/customers/*.parquet')
""").fetchone()[0]

print("Total customers:", customers)

print("\n===== TRANSACTIONS =====")

result = con.execute("""
    SELECT
        COUNT(*) AS total_transactions,
        MIN(t_dat) AS first_transaction,
        MAX(t_dat) AS last_transaction,
        MIN(price) AS minimum_price,
        MAX(price) AS maximum_price,
        ROUND(AVG(price), 4) AS average_price
    FROM read_parquet('data/transactions/*.parquet')
""").fetchone()

print("Total transactions:", result[0])
print("First transaction:", result[1])
print("Last transaction:", result[2])
print("Minimum price:", result[3])
print("Maximum price:", result[4])
print("Average price:", result[5])

con.close()
