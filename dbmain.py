import os
import urllib.parse
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from sqlalchemy import create_engine
import dbconnection as db
import pathlib
from pathlib import Path

json_path = Path(
    "C:/Users/924001957/PyCharmMiscProject/bq-automation-service-dev.json"
)
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(json_path.resolve())

engine = db.mysql_connection()

pins = [
    {'name': 'trec-mds', 'table': 'trec_frontliner'},
    {'name': 'trec-product', 'table': 'trec_product'},
    {'name': 'trec-outlet', 'table': 'trec_outlet'},
    {'name': 'trec-visit', 'table': 'trec_visit'},
    {'name': 'trec-sampling', 'table': 'trec_sampling'},
    {'name': 'trec-program', 'table': 'trec_program'},
    {'name': 'trec-productivity', 'table': 'trec_productivity'},
]

BUCKET_PATH = 'gs://data_analytics_mai_dev/mds_ab1'


def export_tables_to_parquet(sql_engine, tables_list):

    with sql_engine.connect() as connection:
        for pin in tables_list:
            name = pin['name']
            table = pin['table']

            print(f"Processing {table}...")

            query = f"SELECT * FROM {table}"
            output_path = f"{BUCKET_PATH}/{name}.parquet"

            chunk_size = 50000
            writer = None
            has_data = False

            try:
                chunks = pd.read_sql_query(query, connection, chunksize=chunk_size)

                for chunk in chunks:
                    has_data = True

                    # Convert Pandas DataFrame chunk to PyArrow Table
                    table_chunk = pa.Table.from_pandas(chunk, preserve_index=False)

                    # Initialize the ParquetWriter on the first chunk
                    if writer is None:
                        writer = pq.ParquetWriter(output_path, table_chunk.schema, compression='snappy')

                    # Append chunk to GCS target file
                    writer.write_table(table_chunk)

                # Close writer to flush remaining data to GCS
                if writer:
                    writer.close()

                if has_data:
                    print(f"Sukses catch -> {output_path}")
                else:
                    print(f"Table {table} is empty. Skipping.")

            except Exception as e:
                # Ensure the writer safely closes if things break midway
                if writer:
                    writer.close()
                print(f"Error processing table {table}: {str(e)}")


# Run the function
try:
    export_tables_to_parquet(engine, pins)
finally:
    engine.dispose()
    print("Database engine connection pool closed.")