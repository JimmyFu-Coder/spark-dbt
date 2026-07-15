"""Parquet read/write helpers for the bronze layer."""
from pyspark.sql import DataFrame, SparkSession

from conf import settings


def write_bronze(df: DataFrame, name: str, mode: str = "overwrite") -> str:
    path = str(settings.BRONZE_DIR / name)
    df.write.mode(mode).parquet(path)
    return path


def read_bronze(spark: SparkSession, name: str) -> DataFrame:
    return spark.read.parquet(str(settings.BRONZE_DIR / name))
