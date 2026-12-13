import json
from pathlib import Path
import pandas as pd

# 1. Caminhos (ajusta se tiveres renomeado os ficheiros)
base_dir = Path(__file__).resolve().parent.parent
json_path = base_dir / "data" / "raw" / "Dados_JSON.json"
csv_path = base_dir / "data" / "raw" / "Indicadores_e_modelo_por_local.csv"
out_dir = base_dir / "data" / "curated"
out_dir.mkdir(parents=True, exist_ok=True)

# 2. Ler JSON do INE (rendas por NUTS / período)
with open(json_path, "r", encoding="utf-8") as f:
    raw_json = json.load(f)[0]

linhas_rendas = []
for periodo, registos in raw_json.get("Dados", {}).items():
    for r in registos:
        linhas_rendas.append({
            "periodo": periodo,
            "geocod": r.get("geocod"),
            "regiao_ine": r.get("geodsg"),
            "renda_m2_eur": pd.to_numeric(r.get("valor"), errors="coerce"),
            "estado_dado": r.get("sinal_conv_desc"),
        })

df_rendas = pd.DataFrame(linhas_rendas)
# Evita duplicados caso o mesmo geodsg apareça mais do que uma vez no período
df_rendas = (
    df_rendas.dropna(subset=["regiao_ine"])
    .sort_values(["periodo", "regiao_ine", "renda_m2_eur"], ascending=[True, True, False])
    .drop_duplicates(subset=["periodo", "regiao_ine"], keep="first")
)

# 3. Ler CSV do Sonar Âncora e filtrar só concelhos + colunas escolhidas
df_sonar = pd.read_csv(csv_path, dtype={"dico": str})
df_concelhos = df_sonar[df_sonar["nivel"] == "concelho"].copy()

colunas_escolhidas = [
    "dico",
    "concelho",
    "nuts3",
    "populacao_censos2021",
    "agregados_censos2021",
    "alojamentos_censos2021",
    "densidade_hab_km2",
    "preco_mediano_m2",
    "alojamento_local_pct",
    "total",
    "carenciados",
    "classe_media",
]
df_concelhos = df_concelhos[colunas_escolhidas].rename(columns={"total": "necessidade_total"})

# 4. Cruzar por região NUTS III (nuts3 == regiao_ine)
df_final = df_concelhos.merge(
    df_rendas[["periodo", "regiao_ine", "renda_m2_eur", "estado_dado"]],
    left_on="nuts3",
    right_on="regiao_ine",
    how="left",
).drop(columns=["regiao_ine"])

# 5. Guardar CSV limpo e Parquet (se tiveres pyarrow/fastparquet instalado)
df_final.to_csv(out_dir / "habitacao_curated.csv", index=False, encoding="utf-8")
try:
    df_final.to_parquet(out_dir / "habitacao_curated.parquet", index=False)
    print("Guardado CSV e Parquet com sucesso!")
except Exception as e:
    print("CSV guardado! (Parquet falhou porque falta pyarrow/fastparquet):", e)

print("Linhas finais:", len(df_final), "| Colunas finais:", len(df_final.columns))
print(df_final[["concelho", "nuts3", "alojamento_local_pct", "necessidade_total", "renda_m2_eur"]].head(5).to_string())