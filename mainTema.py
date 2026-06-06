from dotenv import load_dotenv
import os
import requests
import pandas as pd
from pathlib import Path
from google.cloud import bigquery
load_dotenv()

json_path = Path("C:/Users/924001957/PyCharmMiscProject/bq-automation-service-dev.json")
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(json_path.resolve())

api_url_umum    = os.getenv('TEMA_UMUM_API_URL')
api_url_hrk     = os.getenv('TEMA_HRK_API_URL')
api_key_umum    = os.getenv('TEMA_API_KEY_UMUM')
api_key_hrk     = os.getenv('TEMA_API_KEY_HRK')

endpoint_outlet = 'store'
endpoint_brand = 'brand'
endpoint_product = 'product'
endpoint_itinerary = 'itinerary'
endpoint_competitor_product = 'competitor-product'
endpoint_competitor= 'competitor'
endpoint_employee_team = 'employee-team'
endpoint_employee = 'employee'
endpoint_dso = 'dso'
endpoint_rso = 'rso'

BQ_PROJECT = os.getenv('BQ_PROJECT', 'ot-general-dev')
BQ_DATASET = os.getenv('BQ_DATASET', 'ot-general-dev.poc_mds')

API_CONFIGS = [
    {'name': 'tema-umum',   'base_url': api_url_umum, 'key': api_key_umum},
    {'name': 'tema-horeka', 'base_url': api_url_hrk,  'key': api_key_hrk},
]

ENDPOINTS = [
    {'name': 'tema-store', 'path': endpoint_outlet, 'method': 'GET'},
    {'name': 'tema-brand', 'path': endpoint_brand, 'method': 'GET'},
    {'name': 'tema-product', 'path': endpoint_product, 'method': 'GET'},
    {'name': 'tema-itinerary', 'path': endpoint_itinerary, 'method': 'GET'},
    {'name': 'tema-competitor-product', 'path': endpoint_competitor_product, 'method': 'GET'},
    {'name': 'tema-competitor', 'path': endpoint_competitor, 'method': 'GET'},
    {'name': 'tema-employee-team', 'path': endpoint_employee_team, 'method': 'GET'},
    {'name': 'tema-employee', 'path': endpoint_employee, 'method': 'GET'},
    {'name': 'tema-dso', 'path': endpoint_dso, 'method': 'GET'},
    {'name': 'tema-rso', 'path': endpoint_rso, 'method': 'GET'},
]

BQ_TABLE_MAP = {
    "tema-dso":"tema_dso",
    "tema-rso":           "tema_rso",
    "tema-employee":      "tema_employee",
    "tema-employee-team": "tema_employee_team",
    "tema-product":       "tema_product",
    "tema-brand":         "tema_brand",
    "tema-store":         "tema_store",
    "tema-itinerary":     "tema_itinerary",
    "tema-competitor-product": "tema_competitor_product",
    "tema-competitor":"tema_competitor"
}

def extract(url: str, key: str, method: str = 'GET') -> dict:
    dataframes = {}
    errors = []
    full_url = f"{api['base_url']}/{endpoint['path']}"
    method = endpoint['method']
    label = (api['name'], endpoint['name'])

    print(f"\nCalling [{method}] {full_url} for {api['name']}")

    headers = {
        'Accept': 'application/json',
        'x-api-key': api['key'],
        'content-type': 'application/json',
    }

    try:
        response = requests.request(method, full_url, headers=headers)
        response.raise_for_status()
        responseData = response.json()
        responseData = responseData['data']['data']
        df = pd.DataFrame(responseData)

        #df.columns = df.columns.str.lower()
        dataframes[label] = df

        print(f"  ✓ {label}: {len(df)} rows")
        return df

    except requests.exceptions.RequestException as e:
        msg = f"API Error for {api['name']} - {endpoint['name']}: {e}"
        print(f"  ✗ {msg}")
        errors.append(msg)
    except Exception as e:
        msg = f"General Error for {api['name']} - {endpoint['name']}: {e}"
        print(f"  ✗ {msg}")
        errors.append(msg)

def load_to_bigquery(client: bigquery.Client, df: pd.DataFrame, table_id: str) -> str:
    df.columns = df.columns.str.lower()
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # or WRITE_APPEND
        autodetect=True,
    )
    job = client.load_table_from_dataframe(df, table_id, job_config=job_config)
    job.result()
    return f'Loaded {job.output_rows} rows → {table_id}'


if __name__ == "__main__":
    bq_client = bigquery.Client(project=BQ_PROJECT)
    success, failed = [], []
    for api in API_CONFIGS:
        for endpoint in ENDPOINTS:
            name = endpoint['name']
            full_url = f"{api['base_url']}/{endpoint['path']}"
            method = endpoint['method']
            label = (api['name'], endpoint['name'])
            table = f"{BQ_DATASET}.{BQ_TABLE_MAP[name]}"

            print(f'\n[{name}] → {table}')

            try:
                df = extract(api, endpoint, method)

                result = load_to_bigquery(bq_client, df, table)
                print(f' success {result}')
                success.append(name)
            except requests.exceptions.HTTPError as e:
                print(f'  failed  HTTP {e.response.status_code}: {e.response.text}')
                failed.append(name)
            except Exception as e:
                print(f'  failed Error: {e}')
                failed.append(name)
