# data-pipeline

学习用的**大奖章架构(Medallion)**数据管道:PySpark 负责 bronze/silver,dbt 负责 gold,最终数据落到本地 PostgreSQL。

## 架构

大奖章架构把数据按质量逐层提炼:原始 → 清洗 → 建模。本项目用两套工具分工——PySpark 做前两层的重计算与清洗,dbt 在 PG 内做最后一层的 SQL 建模,两者通过 PostgreSQL 的表衔接。

```
┌──────────────┐     ┌──────────────────────────┐     ┌────────────────────┐
│   数据源      │     │         PySpark           │     │   dbt-postgres      │
│ data/raw/*.csv│───▶│  bronze  →  silver        │───▶│  staging  →  gold   │
└──────────────┘     └──────────────────────────┘     └────────────────────┘
                            │            │                    │
                       Parquet 文件   JDBC 写入            SQL 建模
                            ▼            ▼                    ▼
                     data/bronze/   PG: silver schema    PG: gold schema
```

### 分层职责

| 层 | 工具 | 存储 | 职责 |
|----|------|------|------|
| **bronze** | PySpark | Parquet (`data/bronze/`) | 原始数据原样摄入,保留全部字段,不做清洗 |
| **silver** | PySpark | PostgreSQL `silver` schema (JDBC) | 类型规范、去重、丢弃空键,产出干净的明细表 |
| **gold** | dbt-postgres | PostgreSQL `gold` schema | 聚合、指标建模,面向分析/BI 的事实表 |

### 组件说明

- **PySpark**:承担 bronze/silver 的分布式读取与清洗。bronze 落本地 Parquet;silver 清洗后经 JDBC 驱动写入 PostgreSQL。
- **PostgreSQL**:silver 与 gold 的统一存储,是 PySpark 与 dbt 的交接点。
- **dbt-core + dbt-postgres**:直接在 PG 内运行,把 silver 表声明为 `source`,经 staging 视图建出 gold 事实表,并附带数据测试。

## 数据流

```
① 数据源
   data/raw/orders.csv
   (order_id, customer_id, order_date, amount —— 含重复行与空键)
        │
        │  bronze/ingest_orders.py  · spark.read.csv → write.parquet
        ▼
② bronze(原样)
   data/bronze/orders/  (Parquet,全部字段为字符串)
        │
        │  silver/clean_orders.py  · clean_orders(): 类型转换 + 去重 + 过滤空 order_id
        │                          · write_to_pg() 经 JDBC 写入
        ▼
③ silver(清洗明细)
   PG: silver.orders  (order_id:int, customer_id:int, order_date:date, amount:double)
        │
        │  dbt run  · {{ source('silver','orders') }}
        ▼
④ staging(标准化视图)
   PG: stg_orders  (view,重命名/挑选列)
        │
        │  dbt run  · {{ ref('stg_orders') }}  按天聚合
        ▼
⑤ gold(事实表)
   PG: gold.fct_daily_sales  (order_date, order_count, total_amount, avg_amount)
        │
        └─ dbt test  · order_date 唯一非空、total_amount 非空
```

衔接关键点:silver 层 PySpark 用 `write_to_pg(df, "silver", "orders")` 把结果写进 PG;dbt 在 `dbt/models/staging/_sources.yml` 里将 `silver.orders` 声明为 source,后续模型全程用 `source()` / `ref()` 引用,两侧只通过 PG 表耦合,不共享 Spark 引擎。

## 目录结构

```
conf/settings.py          # PG 连接、路径、schema 常量(读 .env)
src/pipeline/
  common/                 # spark_session / jdbc / io 公共封装
  bronze/ingest_orders.py # csv -> bronze Parquet
  silver/clean_orders.py  # bronze -> 清洗 -> PG silver
dbt/                      # dbt-postgres 项目(gold)
  models/staging/         # _sources.yml 声明 silver 表, stg_orders.sql
  models/gold/            # fct_daily_sales.sql + 数据测试
data/                     # raw / bronze(gitignore)
jars/                     # PostgreSQL JDBC 驱动(gitignore)
tests/                    # PySpark 转换单测
scripts/run_pipeline.sh   # 一键串联全链路
```

## 准备环境

1. 安装依赖:
   ```bash
   pip install -r requirements.txt
   ```
2. 下载 PostgreSQL JDBC 驱动放到 `jars/`(默认名 `postgresql-42.7.3.jar`):
   ```bash
   curl -L -o jars/postgresql-42.7.3.jar \
     https://jdbc.postgresql.org/download/postgresql-42.7.3.jar
   ```
3. 准备本地 PostgreSQL,创建库与 schema:
   ```sql
   CREATE DATABASE medallion;
   \c medallion
   CREATE SCHEMA silver;
   CREATE SCHEMA gold;
   ```
4. 复制并填写连接参数:
   ```bash
   cp .env.example .env
   ```

## 运行

```bash
export PYTHONPATH="$PWD/src:$PWD"

python -m pipeline.bronze.ingest_orders   # bronze
python -m pipeline.silver.clean_orders    # silver -> PG

cd dbt
dbt debug                                 # 验证 PG 连接
dbt run                                   # 生成 gold
dbt test                                  # 数据测试
```

或一键运行:

```bash
./scripts/run_pipeline.sh
```

## 测试

```bash
pytest tests/
```

> 注:dbt 从 `dbt/` 目录内运行时会自动读取本目录下的 `profiles.yml`。
