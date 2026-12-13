from pathlib import Path
import boto3
from botocore.client import Config
import pandas as pd
import pyarrow as pa
from pyiceberg.catalog.sql import SqlCatalog

# 1. Caminhos
base_dir = Path(__file__).resolve().parent.parent
parquet_path = base_dir / "data" / "curated" / "habitacao_curated.parquet"
iceberg_dir = base_dir / "data" / "iceberg"
iceberg_dir.mkdir(parents=True, exist_ok=True)

# 2. Garantir bucket 'iceberg' no SeaweedFS (S3 em localhost:9000)
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="any",
    aws_secret_access_key="any",
    config=Config(signature_version="s3v4"),
    region_name="us-east-1",
)
try:
    s3.create_bucket(Bucket="iceberg")
    print("Bucket 'iceberg' criado com sucesso.")
except s3.exceptions.BucketAlreadyOwnedByYou:
    print("Bucket 'iceberg' já existe. A continuar...")

# 3. Inicializar catálogo Iceberg (SQLite local + warehouse no SeaweedFS S3)
catalog = SqlCatalog(
    "local_catalog",
    **{
        "uri": f"sqlite:///{(iceberg_dir / 'catalog.db').resolve().as_posix()}",
        "warehouse": "s3://iceberg/warehouse",
        "s3.endpoint": "http://localhost:9000",
        "s3.access-key-id": "any",
        "s3.secret-access-key": "any",
        "s3.region": "us-east-1",
        "py-io-impl": "pyiceberg.io.pyarrow.PyArrowFileIO",
    },
)

namespace = "habitacao"
table_identifier = f"{namespace}.concelhos_iceberg"
catalog.create_namespace_if_not_exists(namespace)

# 4. Ler Parquet e converter para PyArrow Table
df = pd.read_parquet(parquet_path)
arrow_table = pa.Table.from_pandas(df, preserve_index=False)

# Criar ou recriar tabela Iceberg
if catalog.table_exists(table_identifier):
    catalog.drop_table(table_identifier)

table = catalog.create_table(
    identifier=table_identifier,
    schema=arrow_table.schema,
)

table.append(arrow_table)
print(
    f"Tabela Iceberg '{table_identifier}' criada e populada com {len(df)} registos.")

# 5. Consultar a tabela Iceberg
resultado_df = table.scan(
    selected_fields=("concelho", "nuts3", "renda_m2_eur",
                     "alojamento_local_pct", "necessidade_total"),
    row_filter="necessidade_total > 10000",
).to_pandas()

print("\nConcelhos com necessidade_total > 10000 (lidos via tabela Iceberg):")
print(resultado_df.sort_values("necessidade_total",
      ascending=False).to_string(index=False))
