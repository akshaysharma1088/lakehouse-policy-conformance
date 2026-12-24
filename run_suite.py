"""Run the masking-action conformance suite on DuckDB and Spark SQL and compare with the reference.

Both engines read the same Parquet data files of the Iceberg table written by make_table.py.
Usage: python run_suite.py [work_dir]
"""
import json
import sys
from pathlib import Path

import duckdb

import engine_sql
import make_table
import reference

ZONES = ["UTC", "America/Chicago"]


def run_duckdb(files, exprs, zone):
    con = duckdb.connect()
    con.execute(f"SET TimeZone = '{zone}'")
    con.execute(f"CREATE VIEW t AS SELECT * FROM read_parquet({files!r})")
    out = {}
    for name, expr in exprs.items():
        try:
            out[name] = [(r[0], r[1]) for r in con.execute(f"SELECT id, {expr} AS v FROM t ORDER BY id").fetchall()]
        except Exception as exc:  # recorded, not hidden
            out[name] = f"ERROR: {type(exc).__name__}: {str(exc)[:300]}"
    version = con.execute("SELECT version()").fetchone()[0]
    con.close()
    return out, version


def run_spark(spark, files, exprs, zone):
    spark.conf.set("spark.sql.session.timeZone", zone)
    spark.read.parquet(*files).createOrReplaceTempView("t")
    out = {}
    for name, expr in exprs.items():
        try:
            out[name] = [(r[0], r[1]) for r in spark.sql(f"SELECT id, {expr} AS v FROM t ORDER BY id").collect()]
        except Exception as exc:
            out[name] = f"ERROR: {type(exc).__name__}: {str(exc)[:300]}"
    return out


def compare(expected, got):
    """Compare one engine's rows with the reference.

    `expected` is a list of canonical values indexed by row id. `got` is a list of (id, value) pairs,
    or an error string. Returns a list of problems, empty when the engine matches. A missing row, an
    extra row, a repeated id, a value that is not canonical text or NULL, and a wrong value are each
    reported, so a short or long result can never pass.
    """
    if isinstance(got, str):
        return got
    problems = []
    seen = {}
    for row_id, value in got:
        if row_id in seen:
            problems.append({"id": row_id, "problem": "repeated id"})
        seen[row_id] = value
    for row_id, want in enumerate(expected):
        if row_id not in seen:
            problems.append({"id": row_id, "problem": "missing row", "expected": want})
            continue
        value = seen[row_id]
        if value is not None and not isinstance(value, str):
            problems.append({"id": row_id, "problem": f"type {type(value).__name__}, not text",
                             "expected": want, "got": repr(value)})
        elif value != want:
            problems.append({"id": row_id, "problem": "wrong value", "expected": want, "got": value})
    for row_id in seen:
        if not isinstance(row_id, int) or not 0 <= row_id < len(expected):
            problems.append({"id": row_id, "problem": "extra row", "got": seen[row_id]})
    return problems


def main(work: str) -> None:
    work_dir = Path(work).resolve()
    files = json.loads((work_dir / "data_files.json").read_text())
    rows = make_table.rows()
    expected = reference.expected(rows)

    from pyspark.sql import SparkSession
    spark = (SparkSession.builder.master("local[2]").appName("conformance")
             .config("spark.ui.enabled", "false").config("spark.driver.memory", "1g")
             .config("spark.sql.shuffle.partitions", "1").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")

    results = {"engines": {"spark": spark.version}, "rows": len(rows), "runs": []}
    for variant, d_extra, s_extra in (("direct", {}, {}),
                                      ("corrected", engine_sql.DUCKDB_CORRECTED, engine_sql.SPARK_CORRECTED)):
        if variant == "corrected" and not (d_extra or s_extra):
            continue
        d_exprs = {**engine_sql.DUCKDB_DIRECT, **d_extra}
        s_exprs = {**engine_sql.SPARK_DIRECT, **s_extra}
        for zone in ZONES:
            d_got, d_version = run_duckdb(files, d_exprs, zone)
            results["engines"]["duckdb"] = d_version
            s_got = run_spark(spark, files, s_exprs, zone)
            for name in expected:
                results["runs"].append({
                    "variant": variant, "zone": zone, "case": name,
                    "duckdb_vs_reference": compare(expected[name], d_got[name]),
                    "spark_vs_reference": compare(expected[name], s_got[name]),
                    "engines_agree": d_got[name] == s_got[name],
                    "expected": expected[name],
                    "duckdb": d_got[name],
                    "spark": s_got[name],
                })
    spark.stop()
    (work_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False, default=str))

    print(f"DuckDB {results['engines']['duckdb']}, Spark {results['engines']['spark']}, {len(rows)} rows")
    for run in results["runs"]:
        d, s = run["duckdb_vs_reference"], run["spark_vs_reference"]
        fmt = lambda x: "ERROR" if isinstance(x, str) else ("ok" if not x else f"{len(x)} differ")
        print(f"{run['variant']:9} {run['zone']:16} {run['case']:32} duckdb={fmt(d):10} spark={fmt(s):10} "
              f"agree={run['engines_agree']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "work")
