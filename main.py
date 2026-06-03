from dotenv import load_dotenv
load_dotenv()

import sys
import requests
import json
import os
import pandas as pd
from datetime import datetime
import pathlib
from pathlib import Path

json_path = Path(
    "C:/Users/924001957/PyCharmMiscProject/bq-automation-service-dev.json"
)
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(json_path.resolve())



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


def extract(url: str, key: str, secret: str,namefile : str, method: str = 'GET', body: dict = None) -> dict:
    gcp_name = 'gs://data_analytics_mai_dev/mds_ab1/'f'{namefile}'

    print(f'  Calling [{method}] {url}')
    headers = {
        'Authorization': f'Bearer {key}',
       'Content-Type': 'application/json',
        'Accept': 'application/json',
        'X-OTDC-API-KEY': key,
        'X-OTDC-SECRET-KEY': secret,
    }
    response = requests.request(method, url, headers=headers, json=body, timeout=30)
    response.raise_for_status()
    data =  response.json()
    df = pd.DataFrame(data if isinstance(data, list) else [data])
    df.to_parquet(gcp_name, index=False, engine="pyarrow")
    return ('Uploaded to Bucket')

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
            data = extract(url, api_key, api_secret,name, method=method, body=body)
            print(data)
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


