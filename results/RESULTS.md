# Results

DuckDB v2.0.1, Spark 3.5.3, 16 synthetic rows. Every case is listed, including the ones that match.

## Masking actions, direct SQL

| Session time zone | Case | DuckDB vs reference | Spark vs reference | Engines agree |
| --- | --- | --- | --- | --- |
| UTC | mask-alphanum(string) | match | match | yes |
| UTC | show-first-4(string) | 1 of 16 rows differ | match | no |
| UTC | show-last-4(string) | 1 of 16 rows differ | match | no |
| UTC | replace-with-null(string) | match | match | yes |
| UTC | mask-to-fixed-value(string) | match | match | yes |
| UTC | mask-to-fixed-value(int) | match | match | yes |
| UTC | mask-to-fixed-value(date) | match | match | yes |
| UTC | mask-to-fixed-value(timestamptz) | match | match | yes |
| UTC | truncate-to-year(date) | match | match | yes |
| UTC | truncate-to-month(date) | match | match | yes |
| UTC | truncate-to-year(timestamp) | match | match | yes |
| UTC | truncate-to-month(timestamp) | match | match | yes |
| UTC | truncate-to-year(timestamptz) | match | match | yes |
| UTC | truncate-to-month(timestamptz) | match | match | yes |
| UTC | sha-256-global(string) | match | match | yes |
| UTC | sha-256-global(int) | match | match | yes |
| UTC | sha-256-global(long) | match | match | yes |
| UTC | sha-256-global(binary) | match | match | yes |
| America/Chicago | mask-alphanum(string) | match | match | yes |
| America/Chicago | show-first-4(string) | 1 of 16 rows differ | match | no |
| America/Chicago | show-last-4(string) | 1 of 16 rows differ | match | no |
| America/Chicago | replace-with-null(string) | match | match | yes |
| America/Chicago | mask-to-fixed-value(string) | match | match | yes |
| America/Chicago | mask-to-fixed-value(int) | match | match | yes |
| America/Chicago | mask-to-fixed-value(date) | match | match | yes |
| America/Chicago | mask-to-fixed-value(timestamptz) | match | match | yes |
| America/Chicago | truncate-to-year(date) | match | match | yes |
| America/Chicago | truncate-to-month(date) | match | match | yes |
| America/Chicago | truncate-to-year(timestamp) | match | match | yes |
| America/Chicago | truncate-to-month(timestamp) | match | match | yes |
| America/Chicago | truncate-to-year(timestamptz) | 13 of 16 rows differ | 13 of 16 rows differ | yes |
| America/Chicago | truncate-to-month(timestamptz) | 13 of 16 rows differ | 13 of 16 rows differ | yes |
| America/Chicago | sha-256-global(string) | match | match | yes |
| America/Chicago | sha-256-global(int) | match | match | yes |
| America/Chicago | sha-256-global(long) | match | match | yes |
| America/Chicago | sha-256-global(binary) | match | match | yes |

## Masking actions, corrected SQL

| Session time zone | Case | DuckDB vs reference | Spark vs reference | Engines agree |
| --- | --- | --- | --- | --- |
| UTC | mask-alphanum(string) | match | match | yes |
| UTC | show-first-4(string) | match | match | yes |
| UTC | show-last-4(string) | match | match | yes |
| UTC | replace-with-null(string) | match | match | yes |
| UTC | mask-to-fixed-value(string) | match | match | yes |
| UTC | mask-to-fixed-value(int) | match | match | yes |
| UTC | mask-to-fixed-value(date) | match | match | yes |
| UTC | mask-to-fixed-value(timestamptz) | match | match | yes |
| UTC | truncate-to-year(date) | match | match | yes |
| UTC | truncate-to-month(date) | match | match | yes |
| UTC | truncate-to-year(timestamp) | match | match | yes |
| UTC | truncate-to-month(timestamp) | match | match | yes |
| UTC | truncate-to-year(timestamptz) | match | match | yes |
| UTC | truncate-to-month(timestamptz) | match | match | yes |
| UTC | sha-256-global(string) | match | match | yes |
| UTC | sha-256-global(int) | match | match | yes |
| UTC | sha-256-global(long) | match | match | yes |
| UTC | sha-256-global(binary) | match | match | yes |
| America/Chicago | mask-alphanum(string) | match | match | yes |
| America/Chicago | show-first-4(string) | match | match | yes |
| America/Chicago | show-last-4(string) | match | match | yes |
| America/Chicago | replace-with-null(string) | match | match | yes |
| America/Chicago | mask-to-fixed-value(string) | match | match | yes |
| America/Chicago | mask-to-fixed-value(int) | match | match | yes |
| America/Chicago | mask-to-fixed-value(date) | match | match | yes |
| America/Chicago | mask-to-fixed-value(timestamptz) | match | match | yes |
| America/Chicago | truncate-to-year(date) | match | match | yes |
| America/Chicago | truncate-to-month(date) | match | match | yes |
| America/Chicago | truncate-to-year(timestamp) | match | match | yes |
| America/Chicago | truncate-to-month(timestamp) | match | match | yes |
| America/Chicago | truncate-to-year(timestamptz) | match | match | yes |
| America/Chicago | truncate-to-month(timestamptz) | match | match | yes |
| America/Chicago | sha-256-global(string) | match | match | yes |
| America/Chicago | sha-256-global(int) | match | match | yes |
| America/Chicago | sha-256-global(long) | match | match | yes |
| America/Chicago | sha-256-global(binary) | match | match | yes |

## Composition cases

| Query | DuckDB | Spark |
| --- | --- | --- |
| predicate on masked column, mask before predicate | 0 | 0 |
| predicate on masked column, predicate before mask | 1 | 1 |
| first id when ordering by masked column | 4 | 14 |
| ids with masked value NULL | 1 | 1 |
