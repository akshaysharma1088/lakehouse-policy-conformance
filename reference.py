"""Reference results written directly from the Iceberg REST read-restrictions text.

Every value is rendered in a canonical text form so that engines can be compared byte for byte:
strings as they are, integers in decimal, binary as lowercase hex, dates as YYYY-MM-DD, timestamps
as 'YYYY-MM-DD HH:MM:SS.ffffff', and timestamps with a zone as microseconds since the epoch (UTC).
NULL is None.
"""
import datetime as dt
import hashlib

KEEP = set("(),.-@")
EPOCH = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)


def mask_alphanum(s):
    if s is None:
        return None
    return "".join("n" if "0" <= c <= "9" else c if c in KEEP else "x" for c in s)


def show_first_4(s):
    if s is None:
        return None
    return s if len(s) <= 4 else s[:4] + mask_alphanum(s[4:])


def show_last_4(s):
    if s is None:
        return None
    return s if len(s) <= 4 else mask_alphanum(s[:-4]) + s[-4:]


def sha_string(s):
    return None if s is None else hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha_int(n):
    if n is None:
        return None
    digest = hashlib.sha256(n.to_bytes(4, "little", signed=True)).digest()
    return str(int.from_bytes(digest[:4], "little", signed=True))


def sha_long(n):
    if n is None:
        return None
    digest = hashlib.sha256(n.to_bytes(8, "little", signed=True)).digest()
    return str(int.from_bytes(digest[:8], "little", signed=True))


def sha_binary(b):
    return None if b is None else hashlib.sha256(b).hexdigest()


def fmt_date(d):
    return None if d is None else d.isoformat()


def fmt_ts(t):
    return None if t is None else t.strftime("%Y-%m-%d %H:%M:%S.%f")


def micros(t):
    if t is None:
        return None
    delta = t - EPOCH
    return str((delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds)


def trunc(value, unit):
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        if value.tzinfo is not None:
            value = value.astimezone(dt.timezone.utc)   # the text says truncation is performed in UTC
        return value.replace(month=1 if unit == "year" else value.month, day=1, hour=0, minute=0, second=0,
                             microsecond=0)
    return value.replace(month=1 if unit == "year" else value.month, day=1)


def expected(rows):
    """Map case name -> list of canonical values, one per row ordered by id."""
    out = {
        "mask-alphanum(string)": [mask_alphanum(r["s"]) for r in rows],
        "show-first-4(string)": [show_first_4(r["s"]) for r in rows],
        "show-last-4(string)": [show_last_4(r["s"]) for r in rows],
        "replace-with-null(string)": [None for _ in rows],
        "mask-to-fixed-value(string)": ["XXXXXXXX" for _ in rows],
        "mask-to-fixed-value(int)": ["0" for _ in rows],
        "mask-to-fixed-value(date)": ["1970-01-01" for _ in rows],
        "mask-to-fixed-value(timestamptz)": ["0" for _ in rows],
        "truncate-to-year(date)": [fmt_date(trunc(r["d"], "year")) for r in rows],
        "truncate-to-month(date)": [fmt_date(trunc(r["d"], "month")) for r in rows],
        "truncate-to-year(timestamp)": [fmt_ts(trunc(r["ts"], "year")) for r in rows],
        "truncate-to-month(timestamp)": [fmt_ts(trunc(r["ts"], "month")) for r in rows],
        "truncate-to-year(timestamptz)": [micros(trunc(r["tstz"], "year")) for r in rows],
        "truncate-to-month(timestamptz)": [micros(trunc(r["tstz"], "month")) for r in rows],
        "sha-256-global(string)": [sha_string(r["s"]) for r in rows],
        "sha-256-global(int)": [sha_int(r["n"]) for r in rows],
        "sha-256-global(long)": [sha_long(r["l"]) for r in rows],
        "sha-256-global(binary)": [sha_binary(r["b"]) for r in rows],
    }
    return out
