from pyspark.sql import SparkSession


def get_spark(app_name: str = "CLE_Phase5_Olist", shuffle_partitions: int = 8) -> SparkSession:
    return (
        SparkSession.builder
        .appName(app_name)
        .config("spark.sql.shuffle.partitions", str(shuffle_partitions))
        .config("spark.sql.adaptive.enabled", "true")
        .getOrCreate()
    )
