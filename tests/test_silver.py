import pytest
from pyspark.sql import SparkSession

from pipeline.silver.clean_orders import clean_orders


@pytest.fixture(scope="module")
def spark():
    s = SparkSession.builder.appName("tests").master("local[1]").getOrCreate()
    yield s
    s.stop()


def test_clean_orders_dedupes_and_drops_null_keys(spark):
    raw = spark.createDataFrame(
        [
            ("1", "101", "2026-01-01", "120.50"),
            ("2", "102", "2026-01-01", "89.00"),
            ("2", "102", "2026-01-01", "89.00"),   # duplicate order_id
            (None, "103", "2026-01-02", "10.00"),  # null key -> dropped
        ],
        ["order_id", "customer_id", "order_date", "amount"],
    )

    result = clean_orders(raw)

    assert result.count() == 2
    assert {r.order_id for r in result.collect()} == {1, 2}
    assert dict(result.dtypes)["amount"] == "double"
