import pandas as pd
from google.cloud import bigquery
import dbconnection as db
from pathlib import Path
import os

engine = db.mysql_connection()

pins = [
    {'name': 'trec-mds',          'table': 'trec_frontliner'},
    {'name': 'trec-product',      'table': 'trec_product'},
    {'name': 'trec-outlet',       'table': 'trec_outlet'},
    {'name': 'trec-visit',        'table': 'trec_visit'},
    {'name': 'trec-sampling',     'table': 'trec_sampling'},
    {'name': 'trec-program',      'table': 'trec_program'},
    {'name': 'trec-productivity', 'table': 'trec_productivity'},
]

json_path = Path("C:/Users/924001957/PyCharmMiscProject/bq-automation-service-dev.json")
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(json_path.resolve())

BQ_PROJECT = 'ot-general-dev'
BQ_DATASET = 'poc_mds'


def _validate_bq_config():
    if '.' in BQ_DATASET:
        raise ValueError(
            f"BQ_DATASET must be a plain dataset name, not a dotted path. "
            f"Got '{BQ_DATASET}'. Remove the project prefix and keep only the dataset name."
        )


# ── FIX: convert any timedelta column → string "HH:MM:SS" ──────────────────
def _preprocess_chunk(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = df.columns.str.lower()
    for col in df.columns:
        if pd.api.types.is_timedelta64_dtype(df[col]):
            df[col] = df[col].apply(lambda x: str(x) if pd.notna(x) else None)
    return df
# ───────────────────────────────────────────────────────────────────────────


def load_tables_to_bigquery(sql_engine, tables_list):

    _validate_bq_config()
    bq_client = bigquery.Client(project=BQ_PROJECT)

    with sql_engine.connect() as connection:
        for pin in tables_list:
            table       = pin['table']
            bq_table_id = f"{BQ_PROJECT}.{BQ_DATASET}.{table}"
            print(f"Processing {table} → {bq_table_id} ...")

            query      = f"SELECT *,timestamp () created_at, timestamp  () updated_at FROM {table}"
            chunk_size = 50_000
            has_data   = False
            schema     = None

            try:
                for chunk in pd.read_sql_query(query, connection, chunksize=chunk_size):
                    has_data = True
                    chunk = _preprocess_chunk(chunk)   # ← apply fix here

                    if schema is None:
                        job_config = bigquery.LoadJobConfig(
                            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
                            autodetect=True,
                        )
                        job = bq_client.load_table_from_dataframe(
                            chunk, bq_table_id, job_config=job_config
                        )
                        job.result()
                        schema = bq_client.get_table(bq_table_id).schema
                    else:
                        job_config = bigquery.LoadJobConfig(
                            write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
                            schema=schema,
                        )
                        job = bq_client.load_table_from_dataframe(
                            chunk, bq_table_id, job_config=job_config
                        )
                        job.result()

                if has_data:
                    print(f"  ✓ Sukses insert → {bq_table_id}")
                else:
                    print(f"  – Table {table} is empty. Skipping.")

            except Exception as e:
                print(f"  ✗ Error processing table {table}: {e}")


# Run
try:
    load_tables_to_bigquery(engine, pins)
finally:
    engine.dispose()
    print("Database engine connection pool closed.")