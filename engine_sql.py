"""The masking actions written in each engine's own SQL, from the specification text.

`DIRECT` is the first, most direct translation using each engine's standard string, date and hash
functions. `CORRECTED` holds replacements for the cases where the direct translation did not match
the reference, so both the divergence and its fix are on record.

Each expression returns canonical text (see reference.py) and is evaluated as
SELECT id, <expr> AS v FROM t ORDER BY id.
"""


def _swap(expr: str, nbytes: int) -> str:
    """Reverse the byte order of a hex string expression of nbytes bytes."""
    parts = [f"substr({expr}, {2 * i + 1}, 2)" for i in reversed(range(nbytes))]
    return "concat(" + ", ".join(parts) + ")"


# ---------------------------------------------------------------- DuckDB
def _d_mask(x: str) -> str:
    return f"regexp_replace(regexp_replace({x}, '[^0-9(),.@-]', 'x', 'g'), '[0-9]', 'n', 'g')"


_D_INT_HEX = "lpad(hex(CAST(n AS BIGINT) & 4294967295), 8, '0')"
_D_INT_DIGEST = f"sha256(unhex({_swap(_D_INT_HEX, 4)}))"
_D_INT_BE = _swap(f"substr({_D_INT_DIGEST}, 1, 8)", 4)
_D_LONG_HEX = "lpad(hex(l), 16, '0')"
_D_LONG_DIGEST = f"sha256(unhex({_swap(_D_LONG_HEX, 8)}))"
_D_LONG_BE = _swap(f"substr({_D_LONG_DIGEST}, 1, 16)", 8)

DUCKDB_DIRECT = {
    "mask-alphanum(string)": _d_mask("s"),
    "show-first-4(string)": f"CASE WHEN length(s) <= 4 THEN s ELSE concat(left(s, 4), {_d_mask('substr(s, 5)')}) END",
    "show-last-4(string)": f"CASE WHEN length(s) <= 4 THEN s ELSE concat({_d_mask('left(s, length(s) - 4)')}, right(s, 4)) END",
    "replace-with-null(string)": "CAST(NULL AS VARCHAR)",
    "mask-to-fixed-value(string)": "'XXXXXXXX'",
    "mask-to-fixed-value(int)": "CAST(CAST(0 AS INTEGER) AS VARCHAR)",
    "mask-to-fixed-value(date)": "CAST(DATE '1970-01-01' AS VARCHAR)",
    "mask-to-fixed-value(timestamptz)": "CAST(epoch_us(TIMESTAMPTZ '1970-01-01 00:00:00+00') AS VARCHAR)",
    "truncate-to-year(date)": "CAST(CAST(date_trunc('year', d) AS DATE) AS VARCHAR)",
    "truncate-to-month(date)": "CAST(CAST(date_trunc('month', d) AS DATE) AS VARCHAR)",
    "truncate-to-year(timestamp)": "strftime(date_trunc('year', ts), '%Y-%m-%d %H:%M:%S.%f')",
    "truncate-to-month(timestamp)": "strftime(date_trunc('month', ts), '%Y-%m-%d %H:%M:%S.%f')",
    "truncate-to-year(timestamptz)": "CAST(epoch_us(date_trunc('year', tstz)) AS VARCHAR)",
    "truncate-to-month(timestamptz)": "CAST(epoch_us(date_trunc('month', tstz)) AS VARCHAR)",
    "sha-256-global(string)": "sha256(s)",
    "sha-256-global(int)": (
        f"CASE WHEN n IS NULL THEN NULL ELSE CAST(CASE WHEN CAST(concat('0x', {_D_INT_BE}) AS BIGINT) >= 2147483648 "
        f"THEN CAST(concat('0x', {_D_INT_BE}) AS BIGINT) - 4294967296 "
        f"ELSE CAST(concat('0x', {_D_INT_BE}) AS BIGINT) END AS VARCHAR) END"),
    "sha-256-global(long)": (
        f"CASE WHEN l IS NULL THEN NULL ELSE CAST(CASE WHEN CAST(CAST(concat('0x', {_D_LONG_BE}) AS UBIGINT) AS HUGEINT) "
        f">= 9223372036854775808 THEN CAST(CAST(concat('0x', {_D_LONG_BE}) AS UBIGINT) AS HUGEINT) - 18446744073709551616 "
        f"ELSE CAST(CAST(concat('0x', {_D_LONG_BE}) AS UBIGINT) AS HUGEINT) END AS VARCHAR) END"),
    "sha-256-global(binary)": "sha256(b)",
}

DUCKDB_CORRECTED = {
    # concat() skips NULL arguments in DuckDB, so a NULL input came back as ''. Guard NULL explicitly.
    "show-first-4(string)": f"CASE WHEN s IS NULL THEN NULL WHEN length(s) <= 4 THEN s ELSE concat(left(s, 4), {_d_mask('substr(s, 5)')}) END",
    "show-last-4(string)": f"CASE WHEN s IS NULL THEN NULL WHEN length(s) <= 4 THEN s ELSE concat({_d_mask('left(s, length(s) - 4)')}, right(s, 4)) END",
    # date_trunc on a zoned timestamp uses the session time zone. Truncate the UTC wall clock instead.
    "truncate-to-year(timestamptz)": "CAST(epoch_us(date_trunc('year', tstz AT TIME ZONE 'UTC') AT TIME ZONE 'UTC') AS VARCHAR)",
    "truncate-to-month(timestamptz)": "CAST(epoch_us(date_trunc('month', tstz AT TIME ZONE 'UTC') AT TIME ZONE 'UTC') AS VARCHAR)",
}


# ---------------------------------------------------------------- Spark SQL
def _s_mask(x: str) -> str:
    return f"regexp_replace(regexp_replace({x}, '[^0-9(),.@-]', 'x'), '[0-9]', 'n')"


_S_INT_HEX = "lpad(hex(CAST(n AS BIGINT) & 4294967295L), 8, '0')"
_S_INT_DIGEST = f"sha2(unhex({_swap(_S_INT_HEX, 4)}), 256)"
_S_INT_BE = _swap(f"substr({_S_INT_DIGEST}, 1, 8)", 4)
_S_LONG_HEX = "lpad(hex(l), 16, '0')"
_S_LONG_DIGEST = f"sha2(unhex({_swap(_S_LONG_HEX, 8)}), 256)"
_S_LONG_BE = _swap(f"substr({_S_LONG_DIGEST}, 1, 16)", 8)

SPARK_DIRECT = {
    "mask-alphanum(string)": _s_mask("s"),
    "show-first-4(string)": f"CASE WHEN length(s) <= 4 THEN s ELSE concat(substring(s, 1, 4), {_s_mask('substring(s, 5)')}) END",
    "show-last-4(string)": f"CASE WHEN length(s) <= 4 THEN s ELSE concat({_s_mask('substring(s, 1, length(s) - 4)')}, right(s, 4)) END",
    "replace-with-null(string)": "CAST(NULL AS STRING)",
    "mask-to-fixed-value(string)": "'XXXXXXXX'",
    "mask-to-fixed-value(int)": "CAST(CAST(0 AS INT) AS STRING)",
    "mask-to-fixed-value(date)": "CAST(DATE '1970-01-01' AS STRING)",
    "mask-to-fixed-value(timestamptz)": "CAST(unix_micros(TIMESTAMP '1970-01-01 00:00:00+00:00') AS STRING)",
    "truncate-to-year(date)": "CAST(trunc(d, 'YEAR') AS STRING)",
    "truncate-to-month(date)": "CAST(trunc(d, 'MONTH') AS STRING)",
    "truncate-to-year(timestamp)": "date_format(date_trunc('YEAR', ts), 'yyyy-MM-dd HH:mm:ss.SSSSSS')",
    "truncate-to-month(timestamp)": "date_format(date_trunc('MONTH', ts), 'yyyy-MM-dd HH:mm:ss.SSSSSS')",
    "truncate-to-year(timestamptz)": "CAST(unix_micros(date_trunc('YEAR', tstz)) AS STRING)",
    "truncate-to-month(timestamptz)": "CAST(unix_micros(date_trunc('MONTH', tstz)) AS STRING)",
    "sha-256-global(string)": "sha2(s, 256)",
    "sha-256-global(int)": (
        f"CASE WHEN n IS NULL THEN NULL ELSE CAST(CASE WHEN CAST(conv({_S_INT_BE}, 16, 10) AS BIGINT) >= 2147483648 "
        f"THEN CAST(conv({_S_INT_BE}, 16, 10) AS BIGINT) - 4294967296 "
        f"ELSE CAST(conv({_S_INT_BE}, 16, 10) AS BIGINT) END AS STRING) END"),
    "sha-256-global(long)": (
        f"CASE WHEN l IS NULL THEN NULL ELSE CAST(CAST(CASE WHEN CAST(conv({_S_LONG_BE}, 16, 10) AS DECIMAL(20,0)) "
        f">= 9223372036854775808 THEN CAST(conv({_S_LONG_BE}, 16, 10) AS DECIMAL(20,0)) - 18446744073709551616 "
        f"ELSE CAST(conv({_S_LONG_BE}, 16, 10) AS DECIMAL(20,0)) END AS BIGINT) AS STRING) END"),
    "sha-256-global(binary)": "sha2(b, 256)",
}

def _s_trunc_utc(unit: str) -> str:
    day = "date_from_unix_date(CAST(floor(unix_micros(tstz) / 86400000000) AS INT))"
    return f"CAST(unix_date(trunc({day}, '{unit}')) * 86400000000L AS STRING)"


SPARK_CORRECTED = {
    # date_trunc on a timestamp uses the session time zone. Work on the UTC calendar day instead.
    "truncate-to-year(timestamptz)": _s_trunc_utc("YEAR"),
    "truncate-to-month(timestamptz)": _s_trunc_utc("MONTH"),
}
