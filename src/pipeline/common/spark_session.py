"""SparkSession factory configured with the PostgreSQL JDBC driver."""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
for _p in (_ROOT, _ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from pyspark.sql import SparkSession

from conf import settings


def get_spark(app_name: str = "data-pipeline") -> SparkSession:
    jar_path = _ROOT / settings.PG_JDBC_JAR
    return (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.jars", str(jar_path))
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )
