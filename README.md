# Projeto Integrado de Big Data — Habitação em Portugal

**Parte I — Fundamentos, arquitetura, ingestão e armazenamento | 2026/2027**

## 1. Objetivo

Integrar dados sobre rendas, alojamento local e necessidades habitacionais em Portugal, disponibilizando-os para consulta por concelho e região NUTS III. A solução demonstra ingestão batch, armazenamento de objetos compatível com S3, Parquet, Apache Iceberg, NoSQL e consultas SQL.

Trata-se de um protótipo académico com dados agregados e um volume reduzido. A arquitetura separa as zonas de dados e permite evoluir para volumes superiores, mas não demonstra escalabilidade distribuída em produção.

## 2. Fontes de dados e licenciamento

| Fonte | Ficheiro original | Caracterização |
| --- | --- | --- |
| INE — indicador 0012571 | `data/raw/Dados_JSON.json` | Valor mediano das rendas de novos contratos de arrendamento, €/m², NUTS 2024. JSON com dados provisórios do 1.º trimestre de 2025; extração de 06/12/2026. 8 274 bytes no conjunto original. |
| Sonar Âncora — Indicadores e modelo por local | `data/raw/Indicadores_e_modelo_por_local.csv` | CSV com 341 locais e 108 atributos, incluindo 308 concelhos. Indicadores de diferentes períodos de referência, incluindo Censos 2021 e estimativas de necessidades habitacionais. 246 155 bytes no conjunto original. |

As páginas dos dois conjuntos no portal dados.gov.pt indicam a licença [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), consultadas em 13/12/2026. Atribuição às fontes e indicação das transformações efetuadas pelo grupo:

- [INE — valor mediano das rendas de novos contratos de arrendamento](https://dados.gov.pt/pt/datasets/valor-mediano-das-rendas-por-m2-de-novos-contratos-de-arrendamento-de-alojamentos-familiares-eur-4).
- [Âncora — Sonar Âncora: indicadores de habitação e necessidade por concelho](https://dados.gov.pt/pt/datasets/sonar-ancora-indicadores-de-habitacao-e-necessidade-por-concelho). As fontes subjacentes de cada atributo estão identificadas no dicionário original.

O grupo selecionou, renomeou e integrou atributos, gerou ficheiros CSV/Parquet e resultados agregados. A licença das fontes não constitui uma licença automática do código desenvolvido pelo grupo.

A execução utiliza os ficheiros locais incluídos no projeto; não consulta as APIs nem atualiza automaticamente as fontes. A periodicidade do indicador do INE é trimestral. Os períodos dos indicadores Sonar Âncora variam por atributo; consultar o dicionário original.

## 3. Arquitetura e tecnologias

```mermaid
flowchart TD
    A[JSON INE] --> P[Python / Pandas: preparação local]
    B[CSV Sonar Âncora] --> P
    A --> I[Ingestão batch]
    B --> I
    P --> C[CSV e Parquet locais]
    C --> I
    I --> R[(S3 raw)]
    I --> U[(S3 curated)]
    I --> M[(MongoDB)]
    U --> D[DuckDB / SQL]
    D --> N[(S3 analytics)]
    C --> T[PyIceberg]
    T --> W[(S3 iceberg / warehouse)]
    T --> S[(Catálogo SQLite local)]
    M --> Q[Consultas, atualização e auditoria]
```

Os buckets S3 são disponibilizados pelo SeaweedFS. MongoDB e SeaweedFS são serviços Docker distintos; os scripts, DuckDB e o catálogo SQLite são executados/utilizados no computador anfitrião.

| Componente | Função |
| --- | --- |
| Python / Pandas | Preparação e integração das fontes |
| PyArrow | Escrita e leitura de Parquet |
| Boto3 | Comunicação com o armazenamento S3 |
| SeaweedFS | Object Storage: raw, curated, analytics e iceberg |
| DuckDB | Consultas SQL sobre Parquet via S3 |
| PyIceberg + SQLite | Tabela Iceberg, com dados e metadados em S3 e catálogo local |
| MongoDB 7 / PyMongo | Documentos por concelho e registo de auditoria |
| Docker Compose | Configuração e arranque dos dois serviços |
| Git | Controlo de versões |

## 4. Estrutura do projeto

```text
Projeto_Big_Data/
├── data/
│   ├── raw/                        # Ficheiros das fontes
│   ├── curated/                    # CSV e Parquet preparados
│   └── iceberg/                    # Catálogo SQLite gerado na execução
├── docker/
│   └── docker-compose.yml
├── docs/
│   ├── Dicionario_de_dados.csv       # 108 atributos da fonte Sonar Âncora
│   ├── Dicionario_dados_integrados.csv # 15 atributos da zona curated
│   ├── Link_Fonte1.txt
│   ├── Link_Fonte2.txt
│   └── Metainfo_JSON.json           # Metadados originais INE
├── scripts/
│   ├── passo1_preparar_dados.py
│   ├── passo2_ingerir_e_carregar.py
│   ├── passo3_analise_s3_duckdb.py
│   ├── passo4_tabela_iceberg.py
│   └── passo5_mongodb_escrita_consulta.py
├── .gitignore
├── requirements.txt
└── README.md
```

Os dois dicionários são documentação para leitura humana. O original explica os atributos da fonte Sonar Âncora; o integrado documenta os atributos selecionados e transformados, incluindo os provenientes do INE. Nenhum é consumido pelos scripts. O diretório `data/iceberg/` é criado pelo quarto script se não existir; não é necessário distribuir o catálogo gerado.

## 5. Instalação e configuração (Windows / PowerShell)

Ambiente em que os componentes foram testados em 13/12/2026: Windows x64, WSL 2, Docker Desktop 4.102.0, Docker Engine 29.10.1, Docker Compose 5.8.1 e Python 3.14.8 (64 bits). O Git é necessário para clonar e atualizar o repositório. O Visual Studio Code é recomendado como ambiente de desenvolvimento.

Instalar Python e Docker Desktop com backend WSL 2. Abrir Docker Desktop e confirmar que o motor está em execução. É necessário acesso à Internet para descarregar imagens Docker, bibliotecas e a extensão `httpfs` do DuckDB na primeira execução. As portas 9000, 8888 e 27017 devem estar livres.


### 5.1. Clonar o repositório

Para obter uma cópia local do projeto, executar:

```powershell
git clone https://github.com/GoncaloNevesCorreia/bigdata-habitacao-portugal.git
cd bigdata-habitacao-portugal
```

O repositório é privado, pelo que é necessário possuir permissões de acesso no GitHub.

Caso o repositório já tenha sido clonado anteriormente, atualizar a cópia local através do comando:

```powershell
git pull
```

### 5.2. Configurar o ambiente Python

Executar os seguintes comandos a partir da raiz do projeto:

```powershell
python --version
wsl -l -v
docker version
docker compose version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

O ficheiro `requirements.txt` contém as versões do ambiente testado, incluindo dependências indiretas. Não é necessário instalar Spark, Hadoop ou Java.

### 5.3. Iniciar os serviços Docker

```powershell
docker compose -f .\docker\docker-compose.yml up -d
docker compose -f .\docker\docker-compose.yml ps
```

| Serviço | Endereço local |
| --- | --- |
| SeaweedFS S3 | `http://localhost:9000` |
| SeaweedFS Filer | `http://localhost:8888` |
| MongoDB | `localhost:27017` |

Confirmar que os contentores `bigdata_seaweedfs` e `bigdata_mongodb` estão em execução antes de iniciar os scripts.

## 6. Execução dos scripts

Executar pela ordem indicada, a partir da raiz do projeto. Interromper a sequência se ocorrer um erro.

```powershell
.\.venv\Scripts\python.exe .\scripts\passo1_preparar_dados.py
.\.venv\Scripts\python.exe .\scripts\passo2_ingerir_e_carregar.py
.\.venv\Scripts\python.exe .\scripts\passo3_analise_s3_duckdb.py
.\.venv\Scripts\python.exe .\scripts\passo4_tabela_iceberg.py
.\.venv\Scripts\python.exe .\scripts\passo5_mongodb_escrita_consulta.py
```

| Passo | Operação | Resultado observado |
| --- | --- | --- |
| 1 | Filtragem por concelho, seleção de 12 atributos do CSV, renomeação de `total` e junção à esquerda com três atributos do INE (`nuts3` = `regiao_ine`) | 308 registos, 15 atributos; CSV e Parquet locais |
| 2 | Ingestão dos ficheiros nas zonas raw e curated, carregamento MongoDB e consulta de teste | 4 ficheiros enviados; 308 documentos em `habitacao_pt.concelhos` |
| 3 | Consultas SQL diretamente sobre S3, persistência dos resultados em Parquet e leitura de validação | 26 regiões e 10 concelhos nos dois resultados analytics |
| 4 | Criação da tabela `habitacao.concelhos_iceberg` e consulta via PyIceberg | 308 registos; 8 com `necessidade_total > 10000` |
| 5 | Atualização demonstrativa de Lisboa, inserção de evento em `auditoria_pipeline` e consultas MongoDB | 308 concelhos, atualização e auditoria confirmadas; 8 concelhos do Algarve com AL >= 10% |

## 7. Organização dos dados em S3

| Bucket | Conteúdo |
| --- | --- |
| `raw` | `Dados_JSON.json`, `Indicadores_e_modelo_por_local.csv` |
| `curated` | `habitacao_curated.csv`, `habitacao_curated.parquet` |
| `analytics` | `resumo_nuts3.parquet`, `top10_necessidade_habitacional.parquet` |
| `iceberg` | `warehouse/` — dados e metadados da tabela Iceberg |

O catálogo SQLite `data/iceberg/catalog.db` contém as referências à tabela e é gerado localmente; os ficheiros de dados e de metadados Iceberg residem no SeaweedFS.

## 8. Resultados e limitações

- O CSV preparado ocupa 40 019 bytes e o Parquet 29 819 bytes no teste realizado: redução de aproximadamente 25,49%.
- Grande Lisboa: soma estimada das necessidades de 141 966,2 e renda regional de referência de 13,16 €/m².
- Algarve: média aritmética dos valores municipais de alojamento local de 10,48%, não ponderada pelo número de alojamentos.
- Valores em falta no conjunto curated: `preco_mediano_m2` (3), `alojamento_local_pct` (30), `carenciados` (59) e `classe_media` (59). Ausência de valor não equivale a zero.
- A renda é regional e repete-se nos concelhos da mesma região. A necessidade habitacional é uma estimativa do modelo Âncora, não uma contagem oficial. Os indicadores têm períodos de referência distintos e não permitem demonstrar causalidade.
- A junção usa nomes de regiões, não códigos normalizados; alterações nas fontes ou múltiplos trimestres exigem reavaliação da lógica de integração para evitar multiplicação de registos.
- A organização por buckets não equivale a particionamento físico da tabela. Não foram configuradas partições Iceberg explícitas, sharding ou replica set MongoDB. O protótipo corre num único computador e não valida tolerância a falhas ou consistência distribuída entre serviços.
- O modelo documental MongoDB é adequado ao padrão de consulta por concelho e região, bem como à atualização de atributos individuais; a auditoria é mantida numa coleção separada.
- A solução utiliza credenciais de demonstração no código e no Compose, HTTP sem TLS e portas publicadas no anfitrião. Utilizar apenas num ambiente de desenvolvimento controlado; não expor a serviços públicos. Para produção, externalizar credenciais, restringir interfaces, aplicar autenticação adequada e TLS.
- As imagens Docker utilizam etiquetas móveis (`latest` e `7`), pelo que as versões futuras poderão diferir. Fixar versões/digests será uma melhoria de reprodutibilidade.

## 9. Reexecução e resolução de problemas

Os scripts 2, 3 e 4 tratam a resposta `BucketAlreadyOwnedByYou`, permitindo utilizar buckets já existentes. O passo 2 substitui os documentos da coleção `concelhos` pelos dados preparados, removendo alterações anteriores; o passo 5 acrescenta um novo evento de auditoria a cada execução. O passo 4 recria a tabela Iceberg, pelo que não deve ser utilizado para preservar o histórico de uma tabela existente.

- **Compose não encontra o ficheiro:** confirmar que `Test-Path .\docker\docker-compose.yml` devolve `True`. Verificar se o ZIP não foi extraído com duas pastas do mesmo nome.
- **Docker não responde:** abrir Docker Desktop e confirmar `docker version` (secção Server).
- **Falha na extensão httpfs:** confirmar acesso à Internet e a disponibilidade da extensão para a versão do DuckDB instalada.
- **Metadados Iceberg inexistentes:** se foi reutilizado um catálogo antigo incompatível com o armazenamento S3 atual, salvaguardar o ficheiro `catalog.db` com outro nome e executar o passo 4 novamente, apenas num ambiente de desenvolvimento em que se pretende recriar a tabela. Não distribuir o catálogo antigo nem eliminar metadados de tabelas válidas.

Para parar os serviços sem apagar os volumes de dados:

```powershell
docker compose -f .\docker\docker-compose.yml down
```

Evitar `down -v` se se pretende conservar o armazenamento. A eliminação dos volumes S3 torna inválidas as referências existentes no catálogo SQLite.

## 10. Evidências de funcionamento

Foram observadas execuções bem-sucedidas dos cinco scripts, a releitura dos dois ficheiros analytics e a reexecução dos passos 2 e 5. A validação integral a partir de um ambiente novo ainda não foi realizada. As capturas e/ou logs da execução devem acompanhar a documentação da entrega.
