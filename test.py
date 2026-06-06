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

endpoint_outlet = os.getenv('TEMA_END_STORE')
endpoint_brand = os.getenv('TEMA_END_BRAND')
endpoint_product = os.getenv('TEMA_END_PRODUCT')
endpoint_itinerary = os.getenv('TEMA_END_ITINERARY')
endpoint_competitor_product = os.getenv('TEMA_END_COMP_PRODUCT')
endpoint_competitor= os.getenv('TEMA_END_COMP')
endpoint_employee_team = os.getenv('TEMA_END_EMP_TEAM')
endpoint_employee = os.getenv('TEMA_END_EMP')
endpoint_dso = os.getenv('TEMA_END_DSO')
endpoint_rso = os.getenv('TEMA_END_RSO')
endpoint_health = os.getenv('TEMA_END_HEALTH')

BQ_PROJECT = os.getenv('GCP_PROJECT_ID')
BQ_DATASET = os.getenv('BQ_DATASET')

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
    {'name': 'tema-health', 'path': endpoint_health, 'method': 'GET'},
]

def extract() -> dict:
    dataframes = {}
    errors = []
    for api in API_CONFIGS:
        for endpoint in ENDPOINTS:
            full_url = f"{api['base_url']}/{endpoint['path']}"
            method   = endpoint['method']
            label    = (api['name'], endpoint['name'])

            print(f"\nCalling [{method}] {full_url} for {api['name']}")

            headers = {
                # 'Authorization':  f"Bearer {api['key']}",
                'Accept':         'application/json',
                'x-api-key': api['key'],
                'content-type': 'application/json',
            }

            try:
                response = requests.request(method, full_url, headers=headers)
                response.raise_for_status()
                data = response.json()

                df = pd.DataFrame(data if isinstance(data, list) else [data])
                dataframes[label] = df

                print(f"  ✓ {label}: {len(df)} rows")

            except requests.exceptions.RequestException as e:
                msg = f"API Error for {api['name']} - {endpoint['name']}: {e}"
                print(f"  ✗ {msg}")
                errors.append(msg)
            except Exception as e:
                msg = f"General Error for {api['name']} - {endpoint['name']}: {e}"
                print(f"  ✗ {msg}")
                errors.append(msg)

    return {'data': dataframes, 'errors': errors}


def load_to_bigquery(client: bigquery.Client, df: pd.DataFrame, table_id: str) -> str:
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # or WRITE_APPEND
        autodetect=True,
    )
    job = client.load_table_from_dataframe(df, table_id, job_config=job_config)
    job.result()
    return f'Loaded {job.output_rows} rows → {table_id}'


if __name__ == "__main__":
    bq_client = bigquery.Client(project=BQ_PROJECT)
    result = extract()

