"""Silver: clean & dedupe bronze orders, then write to PostgreSQL via JDBC."""
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from pipeline.common.io import read_bronze
from pipeline.common.jdbc import write_to_pg
from pipeline.common.spark_session import get_spark
from conf import settings


def clean_orders(df: DataFrame) -> DataFrame:
    """Cast types, drop null keys, dedupe by order_id. Pure transform (testable)."""
    return (
        df.select(
            F.col("order_id").cast("int").alias("order_id"),
            F.col("customer_id").cast("int").alias("customer_id"),
            F.to_date("order_date").alias("order_date"),
            F.col("amount").cast("double").alias("amount"),
        )
        .filter(F.col("order_id").isNotNull())
        .dropDuplicates(["order_id"])
    )


def run() -> None:
    spark = get_spark("silver-clean-orders")
    bronze = read_bronze(spark, "orders")
    silver = clean_orders(bronze)

    write_to_pg(silver, settings.SILVER_SCHEMA, "orders")
    print(f"[silver] wrote {silver.count()} rows to {settings.SILVER_SCHEMA}.orders")
    spark.stop()


if __name__ == "__main__":
    run()
