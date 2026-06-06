from dotenv import load_dotenv
load_dotenv()

import sys
import requests
import os
import pandas as pd
from datetime import datetime
from pathlib import Path
from google.cloud import bigquery

# --- GCP credentials ---
json_path = Path("C:/Users/924001957/PyCharmMiscProject/bq-automation-service-dev.json")
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(json_path.resolve())

# --- Env vars ---
api_url    = os.getenv('API_URL')
api_key    = os.getenv('API_KEY')
api_secret = os.getenv('SECRET_KEY')

endpoint_attendables = 'https://elevena.lyroapp.com/data_consolidation/api/dc_attendables'
endpoint_outlet      = 'https://elevena.lyroapp.com/data_consolidation/api/dc_outlets'
endpoint_product     = 'https://elevena.lyroapp.com/data_consolidation/api/dc_products'
endpoint_visit       = 'https://elevena.lyroapp.com/data_consolidation/api/dc_visits'
endpoint_so          = 'https://elevena.lyroapp.com/data_consolidation/api/dc_sales'
endpoint_sampling    = 'https://elevena.lyroapp.com/data_consolidation/api/dc_samplings'
endpoint_program     = 'https://elevena.lyroapp.com/data_consolidation/api/dc_programs'

YEAR  = datetime.now().year
MONTH = datetime.now().month
DEFAULT_PARAM = {'year': YEAR, 'month': MONTH}

# --- BigQuery config ---
BQ_PROJECT = os.getenv('BQ_PROJECT', 'ot-general-dev')
BQ_DATASET = os.getenv('BQ_DATASET', 'ot-general-dev.poc_mds')

# Table mapping: endpoint name → BigQuery table name
BQ_TABLE_MAP = {
    'elevena-attendables': 'elevena_attendables',
    'elevena-outlet':      'elevena_outlet',
    'elevena-visit':       'elevena_visit',
    'elevena-products':    'elevena_products',
    'elevena-sellout':     'elevena_sellout',
    'elevena-sampling':    'elevena_sampling',
    'elevena-program':     'elevena_program',
}


ENDPOINTS = [
    {'name': 'elevena-attendables', 'url': endpoint_attendables, 'method': 'GET'},
    {'name': 'elevena-outlet',      'url': endpoint_outlet,      'method': 'GET'},
    {'name': 'elevena-visit',       'url': endpoint_visit,       'method': 'GET', 'PARAM': DEFAULT_PARAM},
    {'name': 'elevena-products',    'url': endpoint_product,     'method': 'GET'},
    {'name': 'elevena-sellout',     'url': endpoint_so,          'method': 'GET', 'PARAM': DEFAULT_PARAM},
    {'name': 'elevena-sampling',    'url': endpoint_sampling,    'method': 'GET', 'PARAM': DEFAULT_PARAM},
    {'name': 'elevena-program',     'url': endpoint_program,     'method': 'GET', 'PARAM': DEFAULT_PARAM},
]


def extract(url: str, key: str, secret: str, method: str = 'GET', params: dict = None) -> pd.DataFrame:
    print(f'  Calling [{method}] {url}')

    headers = {
        #'Authorization':     f'Bearer {key}',
        'Content-Type':      'application/json',
        'Accept':            'application/json',
        'X-OTDC-API-KEY':    key,
        'X-OTDC-SECRET-KEY': secret,
    }
    try:

        if method.upper() == 'GET':
            response = requests.request(method, url, headers=headers, params=params, timeout=30)
        else:
            response = requests.request(method, url, headers=headers, json=params, timeout=30)

        response.raise_for_status()
        data = response.json()
        responseData = data['data']
        df = pd.DataFrame(responseData if isinstance(responseData, list) else [responseData])
        #df.insert(1, 'source', 'elevena') #2nd column to source vendor

        # columnss = ['errors', 'server_time', 'links','meta','message','code']
        #
        # df.drop(columnss, inplace=True, axis=1)
        print(f'  Rows fetched: {len(df)}')
        print(df.columns)
        return df

    except requests.exceptions.HTTPError as e:
        print(e)


def load_to_bigquery(client: bigquery.Client, df: pd.DataFrame, table_id: str) -> str:
    df.columns = df.columns.str.lower()
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # or WRITE_APPEND
        autodetect=True,
    )

    job = client.load_table_from_dataframe(df, table_id, job_config=job_config)
    job.result()  # wait for job to finish

    return f'Loaded {job.output_rows} rows → {table_id}'


if __name__ == '__main__':
    if not api_url or not api_key:
        print('API_URL and API_KEY environment variables must be set')
        sys.exit(1)

    missing = [ep['name'] for ep in ENDPOINTS if not ep['url']]
    if missing:
        print(f'Missing endpoint URLs for: {missing}')
        sys.exit(1)

    # Init BigQuery client once
    bq_client = bigquery.Client(project=BQ_PROJECT)

    success, failed = [], []

    for endpoint in ENDPOINTS:
        name   = endpoint['name']
        url    = endpoint['url']
        method = endpoint.get('method', 'GET')
        params = endpoint.get('PARAM', None)
        table  = f"{BQ_DATASET}.{BQ_TABLE_MAP[name]}"

        print(f'\n[{name}] → {table}')
        try:
            df     = extract(url, api_key, api_secret, method=method, params=params)
            result = load_to_bigquery(bq_client, df, table)
            print(f' success {result}')
            success.append(name)
        except requests.exceptions.HTTPError as e:
            print(f'  failed  HTTP {e.response.status_code}: {e.response.text}')
            failed.append(name)
        except Exception as e:
            print(f'  failed Error: {e}')
            failed.append(name)

    print(f'\n--- Summary ---')
    print(f'  success ({len(success)}): {success}')
    print(f'  failed  ({len(failed)}): {failed}')