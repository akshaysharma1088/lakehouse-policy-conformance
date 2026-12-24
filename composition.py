"""Composition cases: queries where a masking action meets a user predicate or an ORDER BY.

These are semantic counterexamples. Each engine runs two readings of the same policy and query, and
the script records what a user would observe under each.
Policy used throughout: show-last-4 on column s, no row filter. Session time zone UTC.
"""
import json
import sys
from pathlib import Path

import duckdb

import engine_sql

GUESS = "4111-1111-1111-4444"   # a raw value the user guesses; the user may only see nnnn-nnnn-nnnn-4444


def cases(mask_expr: str):
    return {
        # Reading A: the mask is applied first and the user's predicate sees masked values.
        "predicate on masked column, mask before predicate":
            f"SELECT count(*) FROM (SELECT {mask_expr} AS s FROM t) WHERE s = '{GUESS}'",
        # Reading B: the predicate is evaluated on stored values and only the output is masked.
        "predicate on masked column, predicate before mask":
            f"SELECT count(*) FROM t WHERE s = '{GUESS}'",
        # Default NULL ordering: which row comes first when ordering by the masked column?
        "first id when ordering by masked column":
            f"SELECT id FROM (SELECT id, {mask_expr} AS s FROM t) ORDER BY s, id LIMIT 1",
        "ids with masked value NULL":
            f"SELECT count(*) FROM (SELECT {mask_expr} AS s FROM t) WHERE s IS NULL",
    }


def main(work: str) -> None:
    work_dir = Path(work).resolve()
    files = json.loads((work_dir / "data_files.json").read_text())
    out = {}
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet({files!r})")
    d_mask = engine_sql.DUCKDB_CORRECTED["show-last-4(string)"]
    out["duckdb"] = {k: con.execute(q).fetchone()[0] for k, q in cases(d_mask).items()}
    from pyspark.sql import SparkSession
    spark = (SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false")
             .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    spark.read.parquet(*files).createOrReplaceTempView("t")
    s_mask = engine_sql.SPARK_DIRECT["show-last-4(string)"]
    out["spark"] = {k: spark.sql(q).collect()[0][0] for k, q in cases(s_mask).items()}
    spark.stop()
    (work_dir / "composition.json").write_text(json.dumps(out, indent=2))
    for name in out["duckdb"]:
        print(f"{name:52} duckdb={out['duckdb'][name]!s:6} spark={out['spark'][name]!s:6}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "work")
