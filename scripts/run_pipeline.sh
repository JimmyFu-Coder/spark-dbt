#!/usr/bin/env bash
# Run the full medallion pipeline: bronze -> silver -> gold (dbt).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export PYTHONPATH="$ROOT/src:$ROOT:${PYTHONPATH:-}"

echo "==> bronze: ingest orders"
python -m pipeline.bronze.ingest_orders

echo "==> silver: clean orders -> PostgreSQL"
python -m pipeline.silver.clean_orders

echo "==> gold: dbt run + test"
cd dbt
dbt run
dbt test
