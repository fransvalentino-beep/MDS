
from dotenv import load_dotenv
load_dotenv()

import sys
import requests
import json
import os
import pandas as pd
from datetime import datetime

api_url    = os.getenv('API_URL')
api_key    = os.getenv('API_KEY')
api_secret = os.getenv('SECRET_KEY')

endpoint_attendables = os.getenv('END_ATTENDABLES')
endpoint_outlet      = os.getenv('END_OUTLETS')
endpoint_product     = os.getenv('END_PRODUCTS')
endpoint_visit       = os.getenv('END_VISIT')
endpoint_so          = os.getenv('END_SO')
endpoint_sampling    = os.getenv('END_SAMPLINGS')
endpoint_program     = os.getenv('END_PROGRAM')

YEAR  = datetime.now().year
MONTH = datetime.now().month

DEFAULT_PARAM = {'year': YEAR, 'month': MONTH}

ENDPOINTS = [
    {'name': 'elevena-attendables', 'url': endpoint_attendables, 'method': 'GET' },
    {'name': 'elevena-outlet',      'url': endpoint_outlet,      'method': 'GET' },
    {'name': 'elevena-visit',       'url': endpoint_visit,       'method': 'GET', 'PARAM': DEFAULT_PARAM},
    {'name': 'elevena-products',    'url': endpoint_product,     'method': 'GET' },
    {'name': 'elevena-sellout',     'url': endpoint_so,          'method': 'GET', 'PARAM': DEFAULT_PARAM},
    {'name': 'elevena-sampling',    'url': endpoint_sampling,    'method': 'GET', 'PARAM': DEFAULT_PARAM},
    {'name': 'elevena-program',     'url': endpoint_program,     'method': 'GET', 'PARAM': DEFAULT_PARAM},
]

OUTPUT_DIR = 'data'


def extract(url: str, key: str, secret: str, method: str = 'GET', body: dict = None) -> dict:
    print(f'  Calling [{method}] {url}')
    headers = {
        'Authorization':     f'Bearer {key}',
        'Content-Type':      'application/json',
        'Accept':            'application/json',
        'X-OTDC-API-KEY':    key,
        'X-OTDC-SECRET-KEY': secret,
    }
    response = requests.request(method, url, headers=headers, json=body, timeout=30)
    response.raise_for_status()
    print('  Success!')
    return response.json()


def save(data: dict | list, name: str) -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    json_path    = os.path.join(OUTPUT_DIR, f'{name}.json')
    parquet_path = os.path.join(OUTPUT_DIR, f'{name}.parquet')

    with open(json_path, 'w') as f:
        json.dump(data, f, indent=2)

    df = pd.DataFrame(data if isinstance(data, list) else [data])
    df.to_parquet(parquet_path, index=False)
    print(f'  Parquet → {parquet_path}')


if __name__ == '__main__':
    if not api_url or not api_key:
        print('API_URL and API_KEY environment variables must be set')
        sys.exit(1)

    missing = [ep['name'] for ep in ENDPOINTS if not ep['url']]
    if missing:
        print(f'Missing endpoint URLs for: {missing}')
        sys.exit(1)

    success, failed = [], []

    for endpoint in ENDPOINTS:
        name   = endpoint['name']
        url    = endpoint['url']
        method = endpoint.get('method', 'GET')
        body   = endpoint.get('PARAM', None)
        print(f'\n[{name}]')
        try:
            data = extract(url, api_key, api_secret, method=method, body=body)
            save(data, name)
            success.append(name)
        except requests.exceptions.HTTPError as e:
            print(f'  HTTP error: {e.response.status_code} - {e.response.text}')
            failed.append(name)
        except Exception as e:
            print(f'  Error: {e}')
            failed.append(name)

    print(f'\n--- Summary ---')
    print(f'  Success : {success}')
    print(f'  Failed  : {failed}')



    ####
    import dbconnection as db
    import pandas as pd
    import os

    # 1. Establish the connection
    conn, cur = db.mysql_connection()

    pins = [
        {'name': 'trec-mds', 'table': 'trec_frontliner'},
        # {'name': 'trec-product', 'table': 'trec_product'},
        # {'name': 'trec-outlet', 'table': 'trec_outlet'},
        # {'name': 'trec-visit', 'table': 'trec_visit'},
        # {'name': 'trec-sampling', 'table': 'trec_sampling'},
        # {'name': 'trec-program', 'table': 'trec_program'},
        # {'name': 'trec-productivity', 'table': 'trec_productivity'},
    ]

    BUCKET_PATH = 'gs://data_analytics_mai_dev/mds_ab1'


    def export_tables_to_parquet(connection, tables_list):
        """
        Exports full MySQL tables to Parquet format on GCS using Pandas
        with chunking to keep memory usage low.
        """
        for pin in tables_list:
            name = pin['name']
            table = pin['table']

            print(f"Processing {table}...")

            query = f"SELECT * FROM {table}"
            output_path = f"{BUCKET_PATH}/{name}.parquet"

            # Define chunk size (e.g., 50,000 rows at a time) to prevent memory overload
            chunk_size = 50000
            is_first_chunk = True
            has_data = False

            try:
                # Stream the data without loading the entire table into RAM at once
                chunks = pd.read_sql_query(query, connection, chunksize=chunk_size)

                for chunk in chunks:
                    has_data = True

                    if is_first_chunk:
                        # Write the first chunk (creates/overwrites the file)
                        chunk.to_parquet(output_path, index=False, engine="pyarrow", append=False)
                        is_first_chunk = False
                    else:
                        # Append subsequent chunks to the same Parquet file
                        chunk.to_parquet(output_path, index=False, engine="pyarrow", append=True)

                if has_data:
                    print(f"Sukses catch -> {output_path}")
                else:
                    print(f"Table {table} is empty. Skipping.")

            except Exception as e:
                print(f"Error processing table {table}: {str(e)}")


    # Run the function
    try:
        # Pass the connection object instead of the cursor for Pandas read_sql
        export_tables_to_parquet(conn, pins)
    finally:
        # Safely close both cursor and connection
        cur.close()
        conn.close()
        print("Database connection safely closed.")