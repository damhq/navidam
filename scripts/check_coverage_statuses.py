"""Validate the status values used by the coverage generator."""
import csv
import os
import subprocess
import sys
from pathlib import Path

from documentation_status import TSV, index_methods, parse_tsv

ROOT = Path(__file__).resolve().parent.parent
PANELS = Path("_data/DetectionAttribution methods - Good practices _ Examples Panels.tsv")


def validate(root=ROOT):
    errors = []
    _, _, rows = parse_tsv((root / TSV).read_text(encoding="utf-8"))
    index_methods(rows)
    for row in rows:
        name = (row.get("Method") or "").strip()
        if not name:
            continue
        for column, allowed in (
            ("Doc status", {"", "No", "To do", "Planned", "To review", "Online", "Reviewed"}),
            ("Assessment status", {"", "To review", "Complete"}),
        ):
            value = (row.get(column) or "").strip()
            if value not in allowed:
                errors.append(f"{name}: unknown {column} {value!r}")
    with (root / PANELS).open(encoding="utf-8", newline="") as file:
        panel_rows = list(csv.reader(file, delimiter="\t"))[2:]
    for row in panel_rows:
        row += [""] * max(0, 10 - len(row))
        for name, value, allowed, kind in (
            (row[0].strip(), row[2].strip(), {"Reviewed", "To review", "To do", "Planned"}, "good-practice"),
            (row[7].strip(), row[9].strip(), {"Online", "Planned"}, "example"),
        ):
            if name and value not in allowed:
                errors.append(f"{name}: unknown {kind} status {value!r}")
    return errors


if __name__ == "__main__":
    errors = validate()
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    print("Coverage status values are valid.")
    base = os.environ.get("PR_BASE_SHA")
    if base:
        changed = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=AMR", base, "HEAD", "--", "contents/methods"],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout.splitlines()
        if any(name.endswith(".md") for name in changed):
            print("::notice::Method pages changed. Documentation updates receive a status follow-up PR after merge if needed.")
