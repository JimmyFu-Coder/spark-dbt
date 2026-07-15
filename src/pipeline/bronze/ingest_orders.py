"""Bronze: ingest raw orders CSV into a Parquet table (as-is, no cleaning)."""
from pipeline.common.io import write_bronze
from pipeline.common.spark_session import get_spark
from conf import settings


def run() -> None:
    spark = get_spark("bronze-ingest-orders")
    src = str(settings.RAW_DIR / "orders.csv")

    df = spark.read.option("header", True).csv(src)

    path = write_bronze(df, "orders")
    print(f"[bronze] wrote {df.count()} rows to {path}")
    spark.stop()


if __name__ == "__main__":
    run()
