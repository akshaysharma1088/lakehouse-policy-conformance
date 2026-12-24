# lakehouse-policy-conformance

A small, reproducible check of how the masking actions in the Apache Iceberg REST catalog
read-restrictions extension behave when they are written in two engines' own SQL.

The Iceberg REST specification defines a mandatory row filter and nine masking actions
(`mask-alphanum`, `show-first-4`, `show-last-4`, `replace-with-null`, `mask-to-fixed-value`,
`truncate-to-year`, `truncate-to-month`, `sha-256-global`, `sha-256-query-local`). This repository
asks a narrow question: if the same action is implemented in DuckDB and in Spark SQL from the
specification text, do the two engines return the same values as a reference written from that text?

## What is here

| File | Purpose |
| --- | --- |
| `make_table.py` | Writes one Iceberg table of 16 synthetic edge-value rows with PyIceberg |
| `reference.py` | Expected output for each action, written from the specification text |
| `engine_sql.py` | Each action in DuckDB SQL and Spark SQL: a direct translation, and corrections where the direct one differed |
| `run_suite.py` | Runs every case on both engines under two session time zones and compares with the reference, checking row ids, row counts, value types and values |
| `test_compare.py` | Checks that the comparator reports missing, extra and repeated rows |
| `composition.py` | Two cases where a mask meets a user predicate or an `ORDER BY` |
| `summarize.py` | Writes `results/RESULTS.md` from the raw results |
| `results/` | Output of the run reported below, including the full expected and actual values for every case |

## Run it

Requires Python 3.10 or later and Java 17 or 21 (for Spark).

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
./run.sh
```

The run takes about a minute and rewrites `results/`.

## What the first run found

Run on 2026-12-24 with DuckDB 2.0.1, Spark 3.5.3 and PyIceberg 0.12.0, against the specification
at Apache Iceberg `main` commit `810f7d3`. All 36 engine and time zone combinations are listed in
[results/RESULTS.md](results/RESULTS.md).

- With the direct translation, 16 of 18 cases matched the reference on DuckDB and 18 of 18 on Spark
  under a UTC session. Under an America/Chicago session, 14 of 18 matched on DuckDB and 16 of 18 on Spark.
- `show-first-4` and `show-last-4` on a NULL input returned an empty string on DuckDB and NULL on
  Spark. The cause is `concat`, which skips NULL arguments in DuckDB and returns NULL in Spark. The
  specification says NULL is preserved.
- `truncate-to-year` and `truncate-to-month` on a timestamp with time zone followed the session time
  zone in both engines, because `date_trunc` does. The specification says truncation is performed in UTC.
- `sha-256-global` matched the reference on string, int, long and binary in both engines.
- Strings with combining characters, emoji and non-ASCII digits were masked identically.
- With the corrected SQL, all 18 cases matched on both engines under both time zones.

Composition cases, with `show-last-4` on the column:

- A user predicate comparing the masked column with a guessed raw value matches 0 rows when the mask
  is applied before the predicate, and 1 row when the predicate is evaluated on stored values.
- Ordering by the masked column returns a different first row on the two engines, because their
  default NULL ordering differs. This is ordinary dialect behavior.

## Limits

- The masking actions here are SQL written by the author from the specification. No engine's native
  read-restrictions enforcement is tested.
- Both engines read the Parquet data file of the Iceberg table directly, not through an Iceberg
  catalog connector, so answers computed from table metadata are not covered.
- Sixteen rows show that a difference can occur. They do not measure how often it occurs.
- `sha-256-query-local` is not implemented.
- The data is synthetic.

## License

MIT. See [LICENSE](LICENSE).
