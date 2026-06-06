import os
from pathlib import Path
import pandas as pd
from google.cloud import bigquery
from google.cloud import bigquery_storage


json_path = Path("C:/Users/924001957/PyCharmMiscProject/bq-automation-service-dev.json")
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(json_path.resolve())

bq_client = bigquery.Client(project="ot-general-dev")
bqs_client = bigquery_storage.BigQueryReadClient()

query1 = "SELECT 'Elevena' AS source,root_category as root_category, sub_category as sub_category, brand as brand, sku_name as name, unit as unit  FROM `ot-general-dev.poc_mds.elevena_products`"
query2 = "SELECT 'Tema' AS source,  FROM `ot-general-dev.poc_mds.tema_product`"
query3 = "SELECT 'Trec' AS source, FROM `ot-general-dev.poc_mds.trec_product`"

df1 = bq_client.query(query1).result().to_dataframe(bqstorage_client=bqs_client)
df2 = bq_client.query(query2).result().to_dataframe(bqstorage_client=bqs_client)
df3 = bq_client.query(query3).result().to_dataframe(bqstorage_client=bqs_client)


df_combined = pd.concat([df1, df2, df3], ignore_index=True)

job_config = bigquery.LoadJobConfig(
    write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # replace table
)

job = bq_client.load_table_from_dataframe(
    df_combined,
    destination="ot-general-dev.poc_mds.mds_outlet",
    job_config=job_config,
)

# df_combined.to_sql('db_table2', engine, if_exists='append')
job.result()
print(f"Done — {job.output_rows} rows inserted into poc_mds.mds_outlet")