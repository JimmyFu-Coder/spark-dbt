"""JDBC helpers for reading/writing PostgreSQL from PySpark."""
from pyspark.sql import DataFrame

from conf import settings

_PROPERTIES = {
    "user": settings.PG_USER,
    "password": settings.PG_PASSWORD,
    "driver": "org.postgresql.Driver",
}


def write_to_pg(df: DataFrame, schema: str, table: str, mode: str = "overwrite") -> None:
    df.write.jdbc(
        url=settings.PG_JDBC_URL,
        table=f"{schema}.{table}",
        mode=mode,
        properties=_PROPERTIES,
    )
