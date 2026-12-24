"""Copy the raw results and write a Markdown summary. Usage: python summarize.py work results"""
import json
import sys
from pathlib import Path


def status(diff):
    if isinstance(diff, str):
        return "error"
    return "match" if not diff else f"{len({d['id'] for d in diff})} of 16 rows differ"


def main(work: str, out: str) -> None:
    work_dir, out_dir = Path(work), Path(out)
    out_dir.mkdir(exist_ok=True)
    results = json.loads((work_dir / "results.json").read_text())
    composition = json.loads((work_dir / "composition.json").read_text())
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    (out_dir / "composition.json").write_text(json.dumps(composition, indent=2))
    lines = ["# Results", "",
             f"DuckDB {results['engines']['duckdb']}, Spark {results['engines']['spark']}, "
             f"{results['rows']} synthetic rows. Every case is listed, including the ones that match.", ""]
    for variant in ("direct", "corrected"):
        runs = [r for r in results["runs"] if r["variant"] == variant]
        if not runs:
            continue
        lines += [f"## Masking actions, {variant} SQL", "",
                  "| Session time zone | Case | DuckDB vs reference | Spark vs reference | Engines agree |",
                  "| --- | --- | --- | --- | --- |"]
        for r in runs:
            lines.append(f"| {r['zone']} | {r['case']} | {status(r['duckdb_vs_reference'])} | "
                         f"{status(r['spark_vs_reference'])} | {'yes' if r['engines_agree'] else 'no'} |")
        lines.append("")
    lines += ["## Composition cases", "", "| Query | DuckDB | Spark |", "| --- | --- | --- |"]
    for name, value in composition["duckdb"].items():
        lines.append(f"| {name} | {value} | {composition['spark'][name]} |")
    (out_dir / "RESULTS.md").write_text("\n".join(lines) + "\n")
    print(f"wrote {out_dir / 'RESULTS.md'}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
