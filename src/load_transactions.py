
import os
import csv
import io
import duckdb
import psycopg2
import pyarrow.parquet as pq

from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BATCH_SIZE = 100_000

def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT")
    )


def create_import_log(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS etl_import_log (
            file_name TEXT PRIMARY KEY,
            rows_imported BIGINT NOT NULL,
            imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


def batch_to_csv(batch):
    output = io.StringIO()
    writer = csv.writer(output)

    columns = [
        batch.column(i).to_pylist()
        for i in range(batch.num_columns)
    ]

    for row in zip(*columns):
        values = []

        for value in row:
            if value is None:
                values.append(None)
            elif hasattr(value, "isoformat"):
                values.append(value.isoformat())
            else:
                values.append(str(value))

        writer.writerow(values)

    output.seek(0)
    return output


def load_transactions():
    conn = get_connection()
    cursor = conn.cursor()
    total_imported = 0

    files = sorted(
        Path("data/transactions").glob("*.parquet")
    )

    try:
        create_import_log(cursor)
        conn.commit()

        for file_number, file_path in enumerate(files, start=1):

            cursor.execute(
                "SELECT 1 FROM etl_import_log WHERE file_name = %s",
                (file_path.name,)
            )

            if cursor.fetchone():
                print(f"Skipping completed file: {file_path.name}")
                continue

            print(f"\nStarting file {file_number}/{len(files)}: {file_path.name}")

            parquet_file = pq.ParquetFile(file_path)
            file_rows = 0

            try:
                for batch in parquet_file.iter_batches(
                    batch_size=BATCH_SIZE,
                    columns=[
                        "t_dat",
                        "customer_id",
                        "article_id",
                        "price",
                        "sales_channel_id"
                    ]
                ):

                    csv_data = batch_to_csv(batch)

                    cursor.copy_expert("""
                        COPY transactions (
                            transaction_date,
                            customer_id,
                            article_id,
                            price,
                            sales_channel_id
                        )
                        FROM STDIN
                        WITH (FORMAT CSV, NULL '')
                    """, csv_data)

                    batch_rows = batch.num_rows
                    file_rows += batch_rows

                    print(
                        f"File {file_number}: "
                        f"{file_rows:,} rows imported "
                        f"(current batch: {batch_rows:,})",
                        flush=True
                    )

                cursor.execute("""
                    INSERT INTO etl_import_log
                    (file_name, rows_imported)
                    VALUES (%s, %s)
                """, (file_path.name, file_rows))

                conn.commit()

                total_imported += file_rows

                print(
                    f"Completed {file_path.name}: "
                    f"{file_rows:,} rows",
                    flush=True
                )

            except Exception:
                conn.rollback()
                raise

        print("\nTransaction import completed!")
        print(f"Rows imported in this run: {total_imported:,}")

    except Exception as error:
        conn.rollback()
        print("\nImport failed:", error)
        print("Previously completed files remain committed.")

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    load_transactions()
