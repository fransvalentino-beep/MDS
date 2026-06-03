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

gcp_name = 'gs://data_analytics_mai_dev/mds_ab1/'f'{namefile}'

api_url_umum = os.getenv('TEMA_UMUM_API_URL')
api_url_hrk = os.getenv('TEMA_HRK_API_URL')

api_key_umum = os.getenv('TEMA_UMUM_API_KEY')
api_key_hrk = os.getenv('TEMA_HRK_API_KEY')


endpoint_attendables = os.getenv('TEMA_END_ITINERARY')
endpoint_outlet      = os.getenv('TEMA_END_STORE')
# endpoint_product     = os.getenv('TEMA_END_PRODUCT')
# endpoint_visit       = os.getenv('END_VISIT')
# endpoint_so          = os.getenv('END_SO')
# endpoint_sampling    = os.getenv('END_SAMPLINGS')
#endpoint_program     = os.getenv('END_PROGRAM')

#ENDPOINT TEMA
TEMA_END_DSO=f'{TEMA_API_URL}/dso'
TEMA_END_RSO=f'{TEMA_API_URL}/rso'
TEMA_END_HEALTH=f'{TEMA_API_URL}/health'
TEMA_END_EMP=f'{TEMA_API_URL}/employee'
TEMA_END_EMP_TEAM=f'{TEMA_API_URL}/employee_team'
TEMA_END_COMP=f'{TEMA_API_URL}/competitor'
TEMA_END_COMP_PRODUCT=f'{TE MA_API_URL}/competitor_product'
TEMA_END_PRODUCT=f'{TEMA_API_URL}/product'
TEMA_END_BRAND=f'{TEMA_API_URL}/brand'
TEMA_END_STORE=f'{TEMA_API_URL}/store'
TEMA_END_ITINERARY=f'{TEMA_API_URL}/itinerary'

APIKEY = [
    {'name':'tema-umum', 'url':api_url_umum},
    {'name':'tema-horeka', 'url': api_url_hrk},

]

ENDPOINTS = [
    {'name': 'elevena-attendables', 'url': endpoint_attendables, 'method': 'GET' },
]


def extract() -> dict:
    name =
    for api in APIKEY:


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
