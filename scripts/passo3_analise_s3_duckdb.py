import duckdb
import boto3
from botocore.client import Config

con = duckdb.connect()

# Configurar acesso S3 ao SeaweedFS
con.execute("""
    INSTALL httpfs;
    LOAD httpfs;
    SET s3_endpoint='localhost:9000';
    SET s3_url_style='path';
    SET s3_use_ssl=false;
    SET s3_access_key_id='any';
    SET s3_secret_access_key='any';
""")

# Criar view/tabela analítica em cima do Parquet no bucket 'curated'
con.execute("""
    CREATE OR REPLACE TEMP VIEW habitacao_s3 AS
    SELECT * FROM read_parquet('s3://curated/habitacao_curated.parquet');
""")

print("--- Resumo por região NUTS III (ordenado por necessidade habitacional) ---")
df_nuts3 = con.execute("""
    SELECT
        nuts3,
        COUNT(*) AS n_concelhos,
        SUM(populacao_censos2021) AS pop_2021,
        ROUND(AVG(renda_m2_eur), 2) AS renda_m2_media,
        ROUND(AVG(alojamento_local_pct), 2) AS al_pct_medio,
        ROUND(SUM(necessidade_total), 1) AS necessidade_total_soma
    FROM habitacao_s3
    WHERE nuts3 IS NOT NULL
    GROUP BY nuts3
    ORDER BY necessidade_total_soma DESC NULLS LAST
""").df()

print(df_nuts3.to_string(index=False))

print("\n--- Top 10 concelhos com maior necessidade habitacional ---")
df_top_nec = con.execute("""
    SELECT
        concelho,
        nuts3,
        ROUND(necessidade_total, 1) AS necessidade_total,
        ROUND(alojamento_local_pct, 2) AS al_pct,
        ROUND(renda_m2_eur, 2) AS renda_m2_eur
    FROM habitacao_s3
    WHERE necessidade_total IS NOT NULL
    ORDER BY necessidade_total DESC
    LIMIT 10
""").df()

print(df_top_nec.to_string(index=False))

# Persistir os resultados na zona analytics
print("\n--- Armazenamento na zona analytics ---")

s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="any",
    aws_secret_access_key="any",
    config=Config(signature_version="s3v4"),
    region_name="us-east-1",
)

# Criar o bucket analytics, caso ainda nao exista
try:
    s3.create_bucket(Bucket="analytics")
    print("Bucket 'analytics' criado com sucesso.")
except s3.exceptions.BucketAlreadyOwnedByYou:
    print("Bucket 'analytics' ja existe.")

# Resultados analiticos a armazenar
resultados = {
    "resumo_nuts3.parquet": df_nuts3,
    "top10_necessidade_habitacional.parquet": df_top_nec,
}

# Converter os DataFrames para Parquet e enviar para S3
for nome, dataframe in resultados.items():
    dados_parquet = dataframe.to_parquet(
        engine="pyarrow",
        index=False
    )

    s3.put_object(
        Bucket="analytics",
        Key=nome,
        Body=dados_parquet,
        ContentType="application/vnd.apache.parquet",
    )

    print(f"Enviado para analytics/{nome}")
    print(f"Registos armazenados: {len(dataframe)}")

# Validar a leitura dos resultados armazenados
print("\n--- Validacao da zona analytics ---")

for nome in resultados:
    total = con.execute(
        f"SELECT COUNT(*) FROM "
        f"read_parquet('s3://analytics/{nome}')"
    ).fetchone()[0]

    print(f"{nome}: {total} registos confirmados.")

con.close()

print("\nZona analytics criada e validada com sucesso!")
