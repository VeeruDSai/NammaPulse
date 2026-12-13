from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType
import os

spark = SparkSession.builder.appName("NammaPulse Traffic Analytics").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

schema = StructType([
    StructField("record_id", StringType(), True),
    StructField("corridor_id", StringType(), True),
    StructField("corridor_name", StringType(), True),
    StructField("lat", DoubleType(), True),
    StructField("lon", DoubleType(), True),
    StructField("ts", StringType(), True),
    StructField("speed", DoubleType(), True),
    StructField("volume", IntegerType(), True),
    StructField("temp_c", DoubleType(), True),
    StructField("rain_mm", DoubleType(), True),
])

df = spark.read.csv("clean/traffic_clean/part-*", schema=schema)

enriched = df.withColumn(
    "congestion_index",
    F.round(F.greatest(F.lit(0.0), F.least(F.lit(100.0), ((50.0 - F.col("speed")) / 50.0) * 100.0)), 1)
).withColumn(
    "severity",
    F.when(F.col("congestion_index") <= 35, "Smooth")
     .when(F.col("congestion_index") <= 60, "Moderate")
     .when(F.col("congestion_index") <= 80, "Heavy")
     .otherwise("Gridlock")
).withColumn("hour_of_day", F.hour(F.to_timestamp("ts")))

os.makedirs("published", exist_ok=True)

corridor_stats = enriched.groupBy("corridor_id", "corridor_name", "lat", "lon").agg(
    F.round(F.avg("speed"), 2).alias("avg_speed_kmph"),
    F.min("speed").alias("min_speed_kmph"),
    F.max("speed").alias("max_speed_kmph"),
    F.round(F.avg("congestion_index"), 1).alias("avg_congestion_idx"),
    F.sum(F.when(F.col("severity") == "Gridlock", 1).otherwise(0)).alias("gridlock_alerts"),
    F.count("*").alias("total_readings")
).orderBy(F.desc("avg_congestion_idx"))

print("=== 1. CORRIDOR CONGESTION & SPEED RANKINGS ===")
corridor_stats.show(truncate=False)
corridor_stats.toPandas().to_csv("published/corridor_stats.csv", index=False)

severity_dist = enriched.groupBy("corridor_name", "severity").count().orderBy("corridor_name", F.desc("count"))
print("=== 2. CONGESTION SEVERITY DISTRIBUTION ===")
severity_dist.show(20, truncate=False)
severity_dist.toPandas().to_csv("published/severity_dist.csv", index=False)

hourly_profile = enriched.groupBy("hour_of_day").agg(
    F.round(F.avg("speed"), 2).alias("avg_speed_kmph"),
    F.round(F.avg("congestion_index"), 1).alias("avg_congestion_idx"),
    F.sum("volume").alias("total_volume")
).orderBy("hour_of_day")
hourly_profile.toPandas().to_csv("published/hourly_profile.csv", index=False)

weather_corr = enriched.groupBy("corridor_name").agg(
    F.round(F.corr("speed", "rain_mm"), 4).alias("corr_speed_rain"),
    F.round(F.corr("speed", "temp_c"), 4).alias("corr_speed_temp"),
    F.count("*").alias("sample_count")
)
print("=== 3. WEATHER VS SPEED PEARSON CORRELATION ===")
weather_corr.show(truncate=False)
weather_corr.toPandas().to_csv("published/weather_corr.csv", index=False)

spark.stop()
