"""Create one small Apache Iceberg table of edge values with PyIceberg (SQLite catalog, local files)."""
import datetime as dt
import decimal
import json
import shutil
import sys
from pathlib import Path

import pyarrow as pa
from pyiceberg.catalog.sql import SqlCatalog

UTC = dt.timezone.utc

STRINGS = [
    "iceberg16112018@apache.org",       # example in the specification
    "4111-1111-1111-4444",              # example in the specification
    "abcd",                             # exactly four code points
    "abc",
    "",
    "Jos\u00e9 \u00d1and\u00fa 123",    # precomposed accents
    "Jose\u0301 42",                    # e followed by a combining acute accent
    "\U0001F600\U0001F600\U0001F600\U0001F600\U0001F600" + "12",   # supplementary-plane code points
    "\U0001F468\u200D\U0001F469\u200D\U0001F467 family 7",          # zero-width-joiner sequence
    "\u0663\u0664\u0665 arabic 678",    # Arabic-Indic digits, which are not U+0030..U+0039
    "line1\nline2 9",
    "tab\there(1),x.n-@",
    "\uff21\uff22\uff11\uff12 fullwidth",
    "\u65e5\u672c\u8a9e\u30c6\u30ad\u30b9\u30c82024\u5e74",
    None,
    "ends with accent Zoe\u0308",       # last four code points split a combining pair
]
INTS = [0, 1, -1, 2147483647, -2147483648, 42, None, 16112018]
LONGS = [0, 1, -1, 9223372036854775807, -9223372036854775808, 42, None, 4111111111114444]
BINARIES = [b"", b"\x00\xff", b"iceberg", None]
DATES = [dt.date(2024, 7, 15), dt.date(1970, 1, 1), dt.date(2024, 12, 31), dt.date(1969, 12, 31),
         dt.date(2000, 2, 29), None]
TIMESTAMPS = [dt.datetime(2024, 7, 15, 13, 45, 10, 123456), dt.datetime(2024, 1, 1, 0, 0, 0),
              dt.datetime(2023, 12, 31, 23, 59, 59, 999999), None]
TIMESTAMPTZS = [dt.datetime(2024, 1, 1, 3, 30, 0, tzinfo=UTC),      # still 2023 in America/Chicago
                dt.datetime(2024, 7, 1, 2, 0, 0, tzinfo=UTC),       # still June in America/Chicago
                dt.datetime(2024, 7, 15, 12, 0, 0, tzinfo=UTC),
                dt.datetime(2023, 12, 31, 23, 59, 59, 999999, tzinfo=UTC),
                None]
DECIMALS = [decimal.Decimal("12.34"), decimal.Decimal("-0.01"), None]
DOUBLES = [1.5, -0.0, None]
REGIONS = ["US", "EU"]

N = len(STRINGS)


def cyc(values, i):
    return values[i % len(values)]


def rows():
    return [{"id": i, "region": cyc(REGIONS, i), "s": STRINGS[i], "n": cyc(INTS, i), "l": cyc(LONGS, i),
             "b": cyc(BINARIES, i), "d": cyc(DATES, i), "ts": cyc(TIMESTAMPS, i), "tstz": cyc(TIMESTAMPTZS, i),
             "dec": cyc(DECIMALS, i), "dbl": cyc(DOUBLES, i)} for i in range(N)]


SCHEMA = pa.schema([
    ("id", pa.int64()), ("region", pa.string()), ("s", pa.string()), ("n", pa.int32()), ("l", pa.int64()),
    ("b", pa.binary()), ("d", pa.date32()), ("ts", pa.timestamp("us")), ("tstz", pa.timestamp("us", tz="UTC")),
    ("dec", pa.decimal128(10, 2)), ("dbl", pa.float64()),
])


def main(out_dir: str) -> None:
    out = Path(out_dir).resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    catalog = SqlCatalog("local", uri=f"sqlite:///{out}/catalog.db", warehouse=f"file://{out}/warehouse")
    catalog.create_namespace("demo")
    table = catalog.create_table("demo.edge_values", schema=SCHEMA)
    table.append(pa.Table.from_pylist(rows(), schema=SCHEMA))
    files = [task.file.file_path.replace("file://", "") for task in table.scan().plan_files()]
    (out / "data_files.json").write_text(json.dumps(files, indent=2))
    print(f"wrote {N} rows to an Iceberg table with {len(files)} data file(s)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "work")
