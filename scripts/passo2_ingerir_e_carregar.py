from pathlib import Path
import boto3
from botocore.client import Config
import pandas as pd
from pymongo import MongoClient

# 1. Caminhos
base_dir = Path(__file__).resolve().parent.parent
raw_dir = base_dir / "data" / "raw"
curated_dir = base_dir / "data" / "curated"

# 2. Ligar ao SeaweedFS (S3 em localhost:9000)
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="any",
    aws_secret_access_key="any",
    config=Config(signature_version="s3v4"),
    region_name="us-east-1",
)

buckets = ["raw", "curated"]

for bucket in buckets:
    try:
        s3.create_bucket(Bucket=bucket)
        print(f"Bucket criado: {bucket}")
    except s3.exceptions.BucketAlreadyOwnedByYou:
        print(f"Bucket '{bucket}' ja existe. A continuar...")

# Enviar ficheiros de data/raw -> bucket 'raw'
for ficheiro in raw_dir.iterdir():
    if ficheiro.is_file():
        s3.upload_file(str(ficheiro), "raw", ficheiro.name)
        print(f"Enviado para raw/{ficheiro.name}")

# Enviar ficheiros de data/curated -> bucket 'curated'
for ficheiro in curated_dir.iterdir():
    if ficheiro.is_file():
        s3.upload_file(str(ficheiro), "curated", ficheiro.name)
        print(f"Enviado para curated/{ficheiro.name}")

# 3. Ligar ao MongoDB e carregar os 308 concelhos
mongo_client = MongoClient(
    "mongodb://mongoadmin:mongoadmin123@localhost:27017/")
colecao = mongo_client["habitacao_pt"]["concelhos"]

df = pd.read_csv(curated_dir / "habitacao_curated.csv", dtype={"dico": str})
documentos = df.to_dict(orient="records")

# evita duplicados se correres o script mais do que uma vez
colecao.delete_many({})
resultado = colecao.insert_many(documentos)
print(
    f"Inseridos {len(resultado.inserted_ids)} documentos no MongoDB (habitacao_pt.concelhos).")

# 4. Consulta de teste no MongoDB
top5 = list(
    colecao.find(
        {"renda_m2_eur": {"$ne": None}},
        {"_id": 0, "concelho": 1, "nuts3": 1, "renda_m2_eur": 1,
            "alojamento_local_pct": 1, "necessidade_total": 1},
    )
    .sort("renda_m2_eur", -1)
    .limit(5)
)
print("\nConsulta teste no MongoDB (top 5 por renda_m2_eur):")
for doc in top5:
    print(" ", doc)
