import argparse
import contextlib
import io
import json
import logging
import sys
import time
import urllib.request
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "source" / "cleaned_api_posts.parquet"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "spark"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("spark_basics")


def parse_arguments():
    p = argparse.ArgumentParser(description="Spark DataFrame basics on the Phase 3 Parquet file.")
    p.add_argument("-i", "--input", type=Path, default=DEFAULT_INPUT, help="Parquet file to load.")
    p.add_argument("-o", "--output", type=Path, default=OUTPUT_DIR, help="Output directory.")
    p.add_argument("--shuffle-partitions", type=int, default=4,
                   help="spark.sql.shuffle.partitions (default Spark value is 200).")
    p.add_argument("--keep-ui", action="store_true",
                   help="Wait for Enter before exiting so you can browse the Spark UI.")
    return p.parse_args()


def timed(label, func):
    start = time.perf_counter()
    result = func()
    ms = (time.perf_counter() - start) * 1000
    log.info("%-44s %8.1f ms", label, ms)
    return result, ms


def fetch_json(url):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read())


def spark_ui_summary(spark, out_path: Path):
    """Read jobs/stages/tasks/shuffle numbers from the Spark UI REST API."""
    base = spark.sparkContext.uiWebUrl
    if not base:
        log.warning("Spark UI is not available; skipping UI summary.")
        return
    app_id = spark.sparkContext.applicationId
    jobs = fetch_json(f"{base}/api/v1/applications/{app_id}/jobs")
    stages = fetch_json(f"{base}/api/v1/applications/{app_id}/stages")

    lines = ["# Spark UI summary", "",
             f"- Application: `{app_id}`  |  UI: {base}",
             f"- Jobs: {len(jobs)}  |  Stages: {len(stages)}", "",
             "## Jobs", "",
             "| Job | Description | Status | Stages | Tasks |", "|---|---|---|---|---|"]
    for j in sorted(jobs, key=lambda x: x["jobId"]):
        desc = (j.get("name") or "").replace("|", "/")[:60]
        lines.append(f"| {j['jobId']} | {desc} | {j['status']} | {len(j['stageIds'])} | {j['numTasks']} |")

    lines += ["", "## Stages (shuffle read / write)", "",
              "| Stage | Name | Tasks | Input (KB) | Shuffle read (KB) | Shuffle write (KB) |", "|---|---|---|---|---|---|"]
    for s in sorted(stages, key=lambda x: x["stageId"]):
        name = (s.get("name") or "").split(" at ")[0][:40]
        lines.append(f"| {s['stageId']} | {name} | {s['numTasks']} | {s['inputBytes'] / 1024:.1f} | "
                     f"{s['shuffleReadBytes'] / 1024:.1f} | {s['shuffleWriteBytes'] / 1024:.1f} |")
    lines += ["", "A stage that writes shuffle data hands it to the next stage, which reads it as shuffle read. "
              "The two Exchange nodes in explain_plan.txt are the groupBy (hashpartitioning) and "
              "orderBy (rangepartitioning) shuffles.", ""]
    out_path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Spark UI summary saved: %s", out_path)


def main() -> int:
    args = parse_arguments()
    spark = None
    try:
        if not args.input.exists():
            raise FileNotFoundError(f"Parquet file not found: {args.input}")
        args.output.mkdir(parents=True, exist_ok=True)

        spark = (SparkSession.builder.appName("CLE_Phase4_Spark_Basics")
                 .master("local[*]")
                 .config("spark.sql.shuffle.partitions", args.shuffle_partitions)
                 .config("spark.sql.adaptive.enabled", "false")  # keeps the stage/task numbers easy to read
                 .config("spark.ui.showConsoleProgress", "false")
                 .getOrCreate())
        spark.sparkContext.setLogLevel("ERROR")
        log.info("Spark %s started | UI: %s", spark.version, spark.sparkContext.uiWebUrl)

        # --- Load (reading the schema is cheap; no data is processed yet) ---
        df = spark.read.parquet(str(args.input))
        df.printSchema()

        # --- Transformations are lazy: building them takes almost no time ---
        enriched, t_lazy = timed("Define transformations (lazy)", lambda: (
            df.select("user_id", "post_id", "title", "body")
              .filter(F.col("post_id") > 0)
              .withColumn("title_length", F.length("title"))
              .withColumn("body_length", F.length("body"))))

        # --- Action: this is when Spark actually runs a job ---
        rows, t_count = timed("Action: count()", enriched.count)
        log.info("Rows: %d (transformations were lazy: %.1f ms to define vs %.1f ms to run)", rows, t_lazy, t_count)

        # --- groupBy => wide transformation => shuffle ---
        per_user = (enriched.groupBy("user_id")
                    .agg(F.count("*").alias("posts"),
                         F.round(F.avg("title_length"), 1).alias("avg_title_length"),
                         F.round(F.avg("body_length"), 1).alias("avg_body_length"))
                    .orderBy("user_id"))

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            per_user.explain(mode="formatted")
        plan = buf.getvalue()
        (args.output / "explain_plan.txt").write_text(plan, encoding="utf-8")
        log.info("Query plan saved (Exchange = shuffle)")

        result, _ = timed("Action: groupBy + collect", per_user.toPandas)
        result.to_csv(args.output / "posts_per_user.csv", index=False)
        print("\nPosts per user (groupBy result):")
        print(result.to_string(index=False))

        # --- Caching: second action reads from memory ---
        enriched.cache()
        _, t_first = timed("Action 1 after cache() (fills cache)", enriched.count)
        _, t_second = timed("Action 2 after cache() (from memory)", enriched.count)
        log.info("Storage level: %s", enriched.storageLevel)
        enriched.unpersist()

        spark_ui_summary(spark, args.output / "spark_ui_summary.md")

        if args.keep_ui:
            input(f"\nSpark UI is live at {spark.sparkContext.uiWebUrl} - press Enter to stop Spark... ")
        return 0

    except (OSError, ValueError) as error:
        log.error("Failed: %s", error)
        return 1
    finally:
        if spark is not None:
            spark.stop()


if __name__ == "__main__":
    sys.exit(main())
