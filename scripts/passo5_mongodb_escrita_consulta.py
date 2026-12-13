from datetime import datetime, timezone
from pymongo import MongoClient

# 1. Ligar ao MongoDB
client = MongoClient("mongodb://mongoadmin:mongoadmin123@localhost:27017/")
db = client["habitacao_pt"]
colecao_concelhos = db["concelhos"]
colecao_logs = db["auditoria_pipeline"]

total_docs = colecao_concelhos.count_documents({})
print(f"Total de concelhos na coleção 'concelhos': {total_docs}")

# 2. Operação de escrita 1: atualizar/marcar um campo derivado num documento (ex.: Lisboa)
res_update = colecao_concelhos.update_one(
    {"concelho": "Lisboa"},
    {"$set": {"flag_pressao_habitacional": "alta", "atualizado_em": datetime.now(timezone.utc).isoformat()}},
)
print(f"Documentos atualizados ('Lisboa'): {res_update.modified_count}")

# 3. Operação de escrita 2: registar um evento de validação na coleção 'auditoria_pipeline'
res_insert = colecao_logs.insert_one(
    {
        "etapa": "validacao_nosql_parte1",
        "data_hora_utc": datetime.now(timezone.utc).isoformat(),
        "total_concelhos": total_docs,
        "estado": "ok",
    }
)
print(f"Documento de auditoria inserido com _id: {res_insert.inserted_id}")

# 4. Operação de consulta 1: filtrar concelhos do Algarve com alojamento local >= 10%
print("\n--- Concelhos do Algarve com alojamento_local_pct >= 10 ---")
algarve_al = list(
    colecao_concelhos.find(
        {"nuts3": "Algarve", "alojamento_local_pct": {"$gte": 10}},
        {"_id": 0, "concelho": 1, "alojamento_local_pct": 1, "renda_m2_eur": 1, "necessidade_total": 1},
    ).sort("alojamento_local_pct", -1)
)
for doc in algarve_al:
    print(" ", doc)

# 5. Operação de consulta 2: verificar o documento atualizado de Lisboa
print("\n--- Consulta do documento 'Lisboa' após atualização ---")
lisboa_doc = colecao_concelhos.find_one(
    {"concelho": "Lisboa"},
    {"_id": 0, "concelho": 1, "nuts3": 1, "necessidade_total": 1, "flag_pressao_habitacional": 1},
)
print(" ", lisboa_doc)