# Spark UI summary

- Application: `local-1797500786246`  |  UI: http://192.0.2.2:4040
- Jobs: 6  |  Stages: 12

## Jobs

| Job | Description | Status | Stages | Tasks |
|---|---|---|---|---|
| 0 | parquet at DirectMethodHandleAccessor.java:103 | SUCCEEDED | 1 | 1 |
| 1 | count at DirectMethodHandleAccessor.java:103 | SUCCEEDED | 2 | 2 |
| 2 | toPandas at /home/claude/CLE_Phase4_Spark_Core/src/spark_bas | SUCCEEDED | 2 | 5 |
| 3 | toPandas at /home/claude/CLE_Phase4_Spark_Core/src/spark_bas | SUCCEEDED | 3 | 9 |
| 4 | count at DirectMethodHandleAccessor.java:103 | SUCCEEDED | 2 | 2 |
| 5 | count at DirectMethodHandleAccessor.java:103 | SUCCEEDED | 2 | 2 |

## Stages (shuffle read / write)

| Stage | Name | Tasks | Input (KB) | Shuffle read (KB) | Shuffle write (KB) |
|---|---|---|---|---|---|
| 0 | parquet | 1 | 0.0 | 0.0 | 0.0 |
| 1 | count | 1 | 16.2 | 0.0 | 0.1 |
| 2 | count | 1 | 0.0 | 0.1 | 0.0 |
| 3 | toPandas | 1 | 16.2 | 0.0 | 0.4 |
| 4 | toPandas | 4 | 0.0 | 0.4 | 0.0 |
| 5 | toPandas | 1 | 0.0 | 0.0 | 0.0 |
| 6 | toPandas | 4 | 0.0 | 0.4 | 0.6 |
| 7 | toPandas | 4 | 0.0 | 0.6 | 0.0 |
| 8 | count | 1 | 16.2 | 0.0 | 0.1 |
| 9 | count | 1 | 0.0 | 0.1 | 0.0 |
| 10 | count | 1 | 22.2 | 0.0 | 0.1 |
| 11 | count | 1 | 0.0 | 0.1 | 0.0 |

A stage that writes shuffle data hands it to the next stage, which reads it as shuffle read. The two Exchange nodes in explain_plan.txt are the groupBy (hashpartitioning) and orderBy (rangepartitioning) shuffles.
